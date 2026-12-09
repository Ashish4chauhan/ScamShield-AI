import os
from functools import lru_cache
from pathlib import Path

import joblib

from src.features.url_features import extract_url_features


DEFAULT_MODEL = Path(__file__).resolve().parents[2] / "artifacts" / "url-model.joblib"


@lru_cache(maxsize=2)
def _load_model(path: str):
    bundle = joblib.load(path)
    return bundle["model"], bundle["version"]


def predict_url(value: str, model_path: Path | None = None) -> dict:
    resolved = Path(model_path or os.getenv("SCAMSHIELD_URL_MODEL", DEFAULT_MODEL)).resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"URL model not found: {resolved}")
    model, version = _load_model(str(resolved))
    probabilities = model.predict_proba([extract_url_features(value)])[0]
    classes = list(model.classes_)
    phishing_probability = float(probabilities[classes.index(1)])
    return {
        "prediction": "phishing" if phishing_probability >= 0.5 else "legitimate",
        "phishing_probability": round(phishing_probability, 6),
        "confidence": round(max(phishing_probability, 1 - phishing_probability), 6),
        "model_version": version,
    }
