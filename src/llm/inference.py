import logging
import re
from typing import List, Dict, Optional, Tuple

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

from .finetuner import build_chat_prompt, SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class LLMInference:
    def __init__(
        self,
        model_path: str,
        base_model: Optional[str] = None,
        load_in_4bit: bool = True,
        device: str = 'cuda',
        max_new_tokens: int = 256,
        temperature: float = 0.1,
        top_p: float = 0.9,
        repetition_penalty: float = 1.1
    ):
        self.max_new_tokens = max_new_tokens
        self.temperature = temperature
        self.top_p = top_p
        self.repetition_penalty = repetition_penalty
        self.device = device if torch.cuda.is_available() else 'cpu'

        bnb_config = BitsAndBytesConfig(
            load_in_4bit=load_in_4bit,
            bnb_4bit_quant_type='nf4',
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True
        ) if load_in_4bit else None

        self.tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        if base_model and base_model != model_path:
            logger.info(f"Loading base {base_model} + LoRA adapter from {model_path}")
            base = AutoModelForCausalLM.from_pretrained(
                base_model,
                quantization_config=bnb_config,
                device_map='auto',
                trust_remote_code=True,
                torch_dtype=torch.bfloat16
            )
            self.model = PeftModel.from_pretrained(base, model_path)
        else:
            self.model = AutoModelForCausalLM.from_pretrained(
                model_path,
                quantization_config=bnb_config,
                device_map='auto',
                trust_remote_code=True,
                torch_dtype=torch.bfloat16
            )

        self.model.eval()
        logger.info("LLM loaded for inference")

    @torch.inference_mode()
    def generate(self, question: str, context: str) -> str:
        prompt = build_chat_prompt(self.tokenizer, question, context, answer=None)
        inputs = self.tokenizer(
            prompt,
            return_tensors='pt',
            truncation=True,
            max_length=1400
        ).to(self.model.device)

        out_ids = self.model.generate(
            **inputs,
            max_new_tokens=self.max_new_tokens,
            temperature=self.temperature if self.temperature > 0 else None,
            top_p=self.top_p if self.temperature > 0 else None,
            do_sample=self.temperature > 0,
            repetition_penalty=self.repetition_penalty,
            pad_token_id=self.tokenizer.pad_token_id,
            eos_token_id=self.tokenizer.eos_token_id
        )

        new_tokens = out_ids[0, inputs['input_ids'].shape[1]:]
        return self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()

    def generate_batch(self, items: List[Dict]) -> List[str]:
        return [self.generate(item['question'], item.get('context', '')) for item in items]

    @torch.inference_mode()
    def generate_with_citations(
        self,
        question: str,
        retrieved_docs: List[Dict],
        max_docs: int = 5
    ) -> Tuple[str, List[str]]:
        docs = retrieved_docs[:max_docs]
        context_parts = [f"[{i}] {doc['text']}" for i, doc in enumerate(docs, 1)]
        context = '\n\n'.join(context_parts)

        citation_note = "Yanıtında hangi belgeleri kullandığını [1], [2] şeklinde belirt."
        user_content = f"{citation_note}\n\nBağlam:\n{context}\n\nSoru: {question}"
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content}
        ]

        if hasattr(self.tokenizer, 'apply_chat_template'):
            try:
                prompt = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            except Exception:
                prompt = build_chat_prompt(self.tokenizer, question, context, answer=None)
        else:
            prompt = build_chat_prompt(self.tokenizer, question, context, answer=None)

        inputs = self.tokenizer(
            prompt,
            return_tensors='pt',
            truncation=True,
            max_length=1600
        ).to(self.model.device)

        out_ids = self.model.generate(
            **inputs,
            max_new_tokens=self.max_new_tokens,
            temperature=self.temperature if self.temperature > 0 else None,
            top_p=self.top_p if self.temperature > 0 else None,
            do_sample=self.temperature > 0,
            repetition_penalty=self.repetition_penalty,
            pad_token_id=self.tokenizer.pad_token_id,
            eos_token_id=self.tokenizer.eos_token_id
        )

        new_tokens = out_ids[0, inputs['input_ids'].shape[1]:]
        answer = self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()

        cited_nums = set(re.findall(r'\[(\d+)\]', answer))
        cited_doc_ids = []
        for n in cited_nums:
            idx = int(n) - 1
            if 0 <= idx < len(docs):
                cited_doc_ids.append(docs[idx].get('doc_id', f'doc_{idx}'))

        return answer, cited_doc_ids
