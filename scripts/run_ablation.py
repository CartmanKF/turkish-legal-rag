import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import yaml

from experiments.ablation_study import AblationStudy

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)


def parse_args():
    parser = argparse.ArgumentParser(description="Run ablation study across all RAG configurations")
    parser.add_argument('--config', type=str, default='config/config.yaml')
    parser.add_argument('--output_dir', type=str, default='outputs/results')
    parser.add_argument('--configs', nargs='+', default=None,
                        help='Specific config names to run (default: all)')
    parser.add_argument('--save_predictions', action='store_true')
    parser.add_argument('--max_questions', type=int, default=None,
                        help='Limit benchmark size for faster evaluation')
    return parser.parse_args()


def main():
    args = parse_args()
    with open(args.config) as f:
        config = yaml.safe_load(f)

    study = AblationStudy(config, output_dir=args.output_dir)
    study.run(
        config_names=args.configs,
        save_predictions=args.save_predictions,
        max_questions=args.max_questions
    )


if __name__ == '__main__':
    main()
