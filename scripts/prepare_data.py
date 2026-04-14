import argparse
import logging
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import yaml

from src.data.dataset_loader import TurkishLegalDatasetLoader
from src.data.qa_benchmark import build_benchmark

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)


def parse_args():
    parser = argparse.ArgumentParser(description="Prepare Turkish legal dataset")
    parser.add_argument('--config', type=str, default='config/config.yaml')
    parser.add_argument('--kaggle_path', type=str, default=None,
                        help='Path to extracted Kaggle dataset directory')
    parser.add_argument('--benchmark_size', type=int, default=200)
    return parser.parse_args()


def main():
    args = parse_args()
    with open(args.config) as f:
        config = yaml.safe_load(f)

    loader = TurkishLegalDatasetLoader(config)
    stats = loader.run()

    logger.info(
        f"Dataset prepared: {stats['total']} total, "
        f"{stats['train']} train, {stats['val']} val, "
        f"{stats['corpus']} corpus documents"
    )

    val_records = loader.load_jsonl(config['data']['val_file'])
    corpus = loader.load_jsonl(config['data']['corpus_file'])

    benchmark = build_benchmark(
        eval_records=val_records,
        corpus=corpus,
        output_path=config['data']['benchmark_file'],
        target_size=args.benchmark_size
    )
    logger.info(f"Benchmark: {len(benchmark)} questions (from validation set)")


if __name__ == '__main__':
    main()
