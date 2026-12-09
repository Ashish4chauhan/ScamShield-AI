import os
from functools import lru_cache
from pathlib import Path

import joblib


DEFAULT_MODEL = Path(__file__).resolve().parents[2] / "artifacts" / "message-model.joblib"


@lru_cache(maxsize=2)
def _load_model(path: str):
    bundle = joblib.load(path)
    return bundle["model"], bundle["version"]


def predict_message(text: str, model_path: Path | None = None) -> dict:
    resolved = Path(model_path or os.getenv("SCAMSHIELD_MESSAGE_MODEL", DEFAULT_MODEL)).resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"Message model not found: {resolved}")
    model, version = _load_model(str(resolved))
    probabilities = model.predict_proba([text])[0]
    classes = list(model.classes_)
    spam_probability = float(probabilities[classes.index("spam")])
    label = "spam" if spam_probability >= 0.5 else "ham"
    return {
        "prediction": label,
        "spam_probability": round(spam_probability, 6),
        "confidence": round(max(spam_probability, 1 - spam_probability), 6),
        "model_version": version,
    }
