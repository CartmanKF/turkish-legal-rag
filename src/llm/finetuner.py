import logging
import os
from pathlib import Path
from typing import List, Dict, Optional

import torch
from datasets import Dataset as HFDataset
from peft import (
    LoraConfig,
    TaskType,
    get_peft_model,
    prepare_model_for_kbit_training,
)
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    DataCollatorForSeq2Seq,
    TrainingArguments,
    Trainer,
)
from tqdm import tqdm

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "Sen Türk hukuku konusunda uzman bir asistansın. "
    "Verilen hukuki belgelere dayanarak soruları doğru, eksiksiz ve kaynak göstererek yanıtla. "
    "Yalnızca verilen bağlamdaki bilgileri kullan. Emin olmadığında bunu belirt."
)


def build_chat_prompt(tokenizer, question: str, context: str, answer: Optional[str] = None) -> str:
    user_content = f"Bağlam:\n{context}\n\nSoru: {question}"
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]
    if answer is not None:
        messages.append({"role": "assistant", "content": answer})

    if hasattr(tokenizer, 'apply_chat_template'):
        try:
            return tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=(answer is None)
            )
        except Exception:
            pass

    if answer is None:
        return f"<|im_start|>system\n{SYSTEM_PROMPT}<|im_end|>\n<|im_start|>user\n{user_content}<|im_end|>\n<|im_start|>assistant\n"
    return f"<|im_start|>system\n{SYSTEM_PROMPT}<|im_end|>\n<|im_start|>user\n{user_content}<|im_end|>\n<|im_start|>assistant\n{answer}<|im_end|>"


def tokenize_for_sft(
    tokenizer,
    question: str,
    context: str,
    answer: str,
    max_length: int
) -> Optional[Dict]:
    full_text = build_chat_prompt(tokenizer, question, context, answer)
    prompt_only = build_chat_prompt(tokenizer, question, context, answer=None)

    full_ids = tokenizer(full_text, truncation=True, max_length=max_length, add_special_tokens=False)['input_ids']
    prompt_ids = tokenizer(prompt_only, truncation=True, max_length=max_length, add_special_tokens=False)['input_ids']

    if len(full_ids) < 4:
        return None

    labels = [-100] * len(prompt_ids) + full_ids[len(prompt_ids):]
    labels = labels[:max_length]
    input_ids = full_ids[:max_length]
    attention_mask = [1] * len(input_ids)

    return {
        'input_ids': input_ids,
        'attention_mask': attention_mask,
        'labels': labels
    }


def prepare_sft_dataset(records: List[Dict], tokenizer, max_length: int) -> HFDataset:
    processed = []
    for rec in tqdm(records, desc="Tokenising SFT"):
        q = rec.get('question', '').strip()
        a = rec.get('answer', '').strip()
        c = rec.get('context', '').strip()
        if not q or not a:
            continue
        context_text = c if len(c.split()) > 20 else a[:300]
        sample = tokenize_for_sft(tokenizer, q, context_text, a, max_length)
        if sample:
            processed.append(sample)
    logger.info(f"SFT dataset: {len(processed)} samples")
    return HFDataset.from_list(processed)


class LLMFinetuner:
    def __init__(self, config: Dict):
        self.config = config
        self.llm_cfg = config['llm']
        self.output_dir = self.llm_cfg['output_dir']

        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type=self.llm_cfg['bnb_4bit_quant_type'],
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True
        )

        logger.info(f"Loading tokenizer: {self.llm_cfg['base_model']}")
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.llm_cfg['base_model'],
            trust_remote_code=True
        )
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        self.tokenizer.padding_side = 'right'

        logger.info(f"Loading model 4-bit: {self.llm_cfg['base_model']}")
        base_model = AutoModelForCausalLM.from_pretrained(
            self.llm_cfg['base_model'],
            quantization_config=bnb_config,
            device_map='auto',
            trust_remote_code=True,
            torch_dtype=torch.bfloat16
        )
        base_model = prepare_model_for_kbit_training(base_model)

        lora_config = LoraConfig(
            task_type=TaskType.CAUSAL_LM,
            r=int(self.llm_cfg['lora_r']),
            lora_alpha=int(self.llm_cfg['lora_alpha']),
            lora_dropout=float(self.llm_cfg['lora_dropout']),
            target_modules=self.llm_cfg['lora_target_modules'],
            bias='none',
            inference_mode=False
        )
        self.model = get_peft_model(base_model, lora_config)
        self.model.print_trainable_parameters()

    def train(self, train_records: List[Dict], val_records: Optional[List[Dict]] = None):
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)

        train_ds = prepare_sft_dataset(train_records, self.tokenizer, int(self.llm_cfg['max_seq_length']))
        eval_ds = None
        if val_records:
            eval_ds = prepare_sft_dataset(val_records[:200], self.tokenizer, int(self.llm_cfg['max_seq_length']))

        args = TrainingArguments(
            output_dir=self.output_dir,
            num_train_epochs=int(self.llm_cfg['num_epochs']),
            per_device_train_batch_size=int(self.llm_cfg['batch_size']),
            gradient_accumulation_steps=int(self.llm_cfg['gradient_accumulation_steps']),
            learning_rate=float(self.llm_cfg['learning_rate']),
            lr_scheduler_type=self.llm_cfg['lr_scheduler'],
            warmup_ratio=float(self.llm_cfg['warmup_ratio']),
            bf16=torch.cuda.is_bf16_supported(),
            fp16=not torch.cuda.is_bf16_supported(),
            logging_steps=10,
            save_strategy='epoch',
            eval_strategy='epoch' if eval_ds else 'no',
            report_to='none',
            dataloader_num_workers=0,
            optim='paged_adamw_8bit',
            gradient_checkpointing=True,
            gradient_checkpointing_kwargs={'use_reentrant': False},
            seed=int(self.config['project']['seed'])
        )

        collator = DataCollatorForSeq2Seq(
            self.tokenizer,
            model=self.model,
            padding=True,
            pad_to_multiple_of=8,
            label_pad_token_id=-100
        )

        trainer = Trainer(
            model=self.model,
            args=args,
            train_dataset=train_ds,
            eval_dataset=eval_ds,
            data_collator=collator
        )

        logger.info("Starting QLoRA fine-tuning")
        trainer.train()
        self.model.save_pretrained(self.output_dir)
        self.tokenizer.save_pretrained(self.output_dir)
        logger.info(f"LLM saved → {self.output_dir}")
