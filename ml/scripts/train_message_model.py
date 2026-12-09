import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.src.training.message_model import train_message_model


def build_parser():
    ml_root = PROJECT_ROOT / "ml"
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=ml_root / "datasets" / "uci_sms_spam" / "SMSSpamCollection")
    parser.add_argument("--output", type=Path, default=ml_root / "artifacts")
    return parser


def main():
    args = build_parser().parse_args()
    print(json.dumps(train_message_model(args.dataset, args.output), indent=2))


if __name__ == "__main__":
    main()
