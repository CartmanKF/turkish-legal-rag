import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import yaml

from src.data.dataset_loader import TurkishLegalDatasetLoader
from src.data.hard_negative_miner import HardNegativeMiner, prepare_embedding_training_data
from src.embedding.embedding_trainer import EmbeddingTrainer

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)


def parse_args():
    parser = argparse.ArgumentParser(description="Fine-tune embedding model with hard negatives")
    parser.add_argument('--config', type=str, default='config/config.yaml')
    parser.add_argument('--loss', type=str, default='mnr', choices=['mnr', 'triplet'])
    parser.add_argument('--skip_mining', action='store_true',
                        help='Skip hard negative mining (use simple positive-only pairs)')
    parser.add_argument('--max_samples', type=int, default=5000,
                        help='Max training samples (default 5000 for speed)')
    return parser.parse_args()


def main():
    args = parse_args()
    with open(args.config) as f:
        config = yaml.safe_load(f)

    loader = TurkishLegalDatasetLoader(config)
    train_records = loader.load_jsonl(config['data']['train_file'])
    val_records = loader.load_jsonl(config['data']['val_file'])
    corpus = loader.load_jsonl(config['data']['corpus_file'])

    logger.info(f"Train: {len(train_records)}, Val: {len(val_records)}, Corpus: {len(corpus)}")

    import random as _random
    _random.seed(42)
    sampled = train_records
    if len(sampled) > args.max_samples:
        sampled = _random.sample(sampled, args.max_samples)
        logger.info(f"Sampled {len(sampled)} records from {len(train_records)}")

    if args.skip_mining:
        triplets = []
        for rec in sampled:
            q = rec.get('question', '')
            a = rec.get('answer', '')
            c = rec.get('context', '')
            pos = c if len(c.split()) > 20 else a
            if q and pos:
                triplets.append({'query': q, 'positive': pos, 'negatives': []})
        logger.info(f"Using {len(triplets)} pairs without hard negatives")
    else:
        import torch
        device = config['project']['device'] if torch.cuda.is_available() else 'cpu'
        miner = HardNegativeMiner(
            model_name=config['embedding']['base_model'],
            device=device,
            batch_size=config['embedding']['batch_size'],
            n_negatives=config['embedding']['hard_negatives_per_positive'],
            top_k=config['embedding']['mining_top_k']
        )
        triplets = prepare_embedding_training_data(sampled, corpus, miner)

    if not triplets:
        logger.error("No training triplets built. Exiting.")
        return

    import gc
    import torch
    if not args.skip_mining:
        del miner
        gc.collect()
        torch.cuda.empty_cache()

    logger.info(f"Training with {len(triplets)} triplets")
    trainer = EmbeddingTrainer(config)
    trainer.train(triplets, val_records=val_records, loss_type=args.loss)
    logger.info("Embedding training complete")


if __name__ == '__main__':
    main()
