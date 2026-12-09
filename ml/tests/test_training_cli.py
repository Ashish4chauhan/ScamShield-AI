import subprocess
import sys
from pathlib import Path

from ml.scripts.train_message_model import build_parser


def test_training_script_help_runs_outside_repository_directory():
    script = Path(__file__).parents[1] / "scripts" / "train_message_model.py"
    result = subprocess.run([sys.executable, str(script), "--help"], cwd=Path(__file__).parent, capture_output=True, text=True)

    assert result.returncode == 0
    assert "--dataset" in result.stdout


def test_training_defaults_point_to_bundled_dataset_and_artifacts():
    args = build_parser().parse_args([])

    assert args.dataset.is_file()
    assert args.output == Path(__file__).parents[1] / "artifacts"
