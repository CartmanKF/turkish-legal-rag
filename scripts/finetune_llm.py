import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import yaml

from src.data.dataset_loader import TurkishLegalDatasetLoader
from src.llm.finetuner import LLMFinetuner

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)


def parse_args():
    parser = argparse.ArgumentParser(description="Fine-tune LLM with QLoRA for Turkish legal QA")
    parser.add_argument('--config', type=str, default='config/config.yaml')
    parser.add_argument('--max_samples', type=int, default=None,
                        help='Limit number of training samples (useful for quick tests)')
    return parser.parse_args()


def main():
    args = parse_args()
    with open(args.config) as f:
        config = yaml.safe_load(f)

    loader = TurkishLegalDatasetLoader(config)
    train_records = loader.load_jsonl(config['data']['train_file'])
    val_records = loader.load_jsonl(config['data']['val_file'])

    if args.max_samples:
        train_records = train_records[:args.max_samples]

    logger.info(f"Training on {len(train_records)} samples, validating on {len(val_records)}")

    finetuner = LLMFinetuner(config)
    finetuner.train(train_records, val_records=val_records)
    logger.info("LLM fine-tuning complete")


if __name__ == '__main__':
    main()
