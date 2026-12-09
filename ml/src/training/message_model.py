import csv
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC


MODEL_VERSION = "uci-sms-spam-1.0"


def load_messages(path: Path) -> pd.DataFrame:
    rows = []
    with Path(path).open("r", encoding="utf-8-sig", errors="replace", newline="") as source:
        for row in csv.reader(source, delimiter="\t"):
            if len(row) < 2:
                continue
            label, text = row[0].strip().lower(), "\t".join(row[1:]).strip()
            if label in {"ham", "spam"} and text:
                rows.append((label, text))
    frame = pd.DataFrame(rows, columns=["label", "text"])
    return frame.drop_duplicates(subset="text", keep="first").reset_index(drop=True)


def _pipeline(classifier):
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=30000, sublinear_tf=True)),
        ("classifier", classifier),
    ])


def _metrics(y_true, y_pred) -> dict:
    matrix = confusion_matrix(y_true, y_pred, labels=["ham", "spam"])
    true_negative, false_positive, false_negative, true_positive = matrix.ravel()
    return {
        "sample_count": int(len(y_true)),
        "precision": round(float(precision_score(y_true, y_pred, pos_label="spam", zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, pos_label="spam", zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, pos_label="spam", zero_division=0)), 4),
        "false_positive_rate": round(float(false_positive / max(1, false_positive + true_negative)), 4),
        "confusion_matrix_labels": ["ham", "spam"],
        "confusion_matrix": matrix.tolist(),
    }


def train_message_model(dataset_path: Path, output_dir: Path) -> dict:
    data = load_messages(dataset_path)
    if len(data) < 100 or set(data["label"]) != {"ham", "spam"}:
        raise ValueError("Expected at least 100 unique ham/spam messages.")
    x_trainval, x_test, y_trainval, y_test = train_test_split(
        data["text"], data["label"], test_size=0.15, random_state=42, stratify=data["label"]
    )
    x_train, x_validation, y_train, y_validation = train_test_split(
        x_trainval, y_trainval, test_size=(0.15 / 0.85), random_state=42, stratify=y_trainval
    )
    candidates = {
        "LogisticRegression": _pipeline(LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
        "LinearSVC": _pipeline(LinearSVC(class_weight="balanced", random_state=42)),
    }
    validation_f1 = {}
    for name, model in candidates.items():
        model.fit(x_train, y_train)
        validation_f1[name] = round(float(f1_score(y_validation, model.predict(x_validation), pos_label="spam", zero_division=0)), 4)
    selected_name = max(validation_f1, key=validation_f1.get)
    selected = candidates[selected_name]
    if selected_name == "LinearSVC":
        selected = CalibratedClassifierCV(estimator=selected, method="sigmoid", cv=3)
    selected.fit(x_trainval, y_trainval)
    test = _metrics(y_test, selected.predict(x_test))
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": selected, "version": MODEL_VERSION, "labels": ["ham", "spam"], "dataset": "UCI SMS Spam Collection v.1"}, output_dir / "message-model.joblib")
    report = {
        "model_version": MODEL_VERSION,
        "dataset": "UCI SMS Spam Collection v.1",
        "dataset_records_after_exact_deduplication": len(data),
        "label_counts": {str(label): int(count) for label, count in data["label"].value_counts().items()},
        "split": {"train_fraction": 0.70, "validation_fraction": 0.15, "test_fraction": 0.15, "random_state": 42},
        "validation_f1": validation_f1,
        "selected_model": selected_name,
        "test": test,
        "caveat": "Binary English SMS spam baseline. It does not establish that a message is fraudulent, distinguish phishing from other spam, or generalize to every language or channel.",
    }
    (output_dir / "message-model-metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
