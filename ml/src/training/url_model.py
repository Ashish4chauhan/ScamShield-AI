import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold
from sklearn.pipeline import Pipeline

from ml.src.features.url_features import extract_url_features


MODEL_VERSION = "uci-phiusiil-1.0"


def load_url_data(path: Path) -> pd.DataFrame:
    compression = "zip" if Path(path).suffix.lower() == ".zip" else None
    frame = pd.read_csv(path, compression=compression, usecols=["URL", "Domain", "label"])
    frame = frame.drop_duplicates(subset="URL", keep="first").dropna(subset=["URL", "Domain", "label"]).reset_index(drop=True)
    frame["URL"] = frame["URL"].astype(str)
    frame["Domain"] = frame["Domain"].astype(str).str.lower().str.strip()
    frame["is_phishing"] = (1 - frame["label"].astype(int)).astype(int)
    frame["features"] = frame["URL"].map(extract_url_features)
    return frame


def split_domain_indices(labels, domains, random_state=42):
    indices = np.arange(len(labels))
    first = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=random_state)
    trainval, test = next(first.split(indices, labels, groups=domains))
    second = GroupShuffleSplit(n_splits=1, test_size=0.1875, random_state=random_state + 1)
    train_rel, val_rel = next(second.split(trainval, np.asarray(labels)[trainval], groups=np.asarray(domains)[trainval]))
    train = trainval[train_rel]
    validation = trainval[val_rel]
    if any(len(set(np.asarray(labels)[idx])) < 2 for idx in (train, validation, test)):
        raise ValueError("Domain split did not preserve both URL classes; change the split seed.")
    return train, validation, test


def _metrics(y_true, y_pred):
    matrix = confusion_matrix(y_true, y_pred, labels=[0, 1])
    true_negative, false_positive, false_negative, true_positive = matrix.ravel()
    return {
        "sample_count": int(len(y_true)),
        "precision": round(float(precision_score(y_true, y_pred, pos_label=1, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, pos_label=1, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, pos_label=1, zero_division=0)), 4),
        "false_positive_rate": round(float(false_positive / max(1, false_positive + true_negative)), 4),
        "confusion_matrix_labels": ["legitimate", "phishing"],
        "confusion_matrix": matrix.tolist(),
    }


def train_url_model(dataset_path: Path, output_dir: Path) -> dict:
    data = load_url_data(dataset_path)
    labels = data["is_phishing"].to_numpy()
    domains = data["Domain"].to_numpy()
    train, validation, test = split_domain_indices(labels, domains)
    feature_rows = data["features"].tolist()
    candidates = {
        "LogisticRegression": Pipeline([
            ("features", DictVectorizer()),
            ("classifier", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
        ]),
        "RandomForest": Pipeline([
            ("features", DictVectorizer()),
            ("classifier", RandomForestClassifier(n_estimators=80, max_depth=18, min_samples_leaf=2, class_weight="balanced_subsample", n_jobs=2, random_state=42)),
        ]),
    }
    validation_f1 = {}
    for name, model in candidates.items():
        model.fit([feature_rows[i] for i in train], labels[train])
        validation_f1[name] = round(float(f1_score(labels[validation], model.predict([feature_rows[i] for i in validation]), zero_division=0)), 4)
    selected_name = max(validation_f1, key=validation_f1.get)
    trainval = np.concatenate([train, validation])
    groups = domains[trainval]
    folds = list(StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=42).split(np.zeros(len(trainval)), labels[trainval], groups))
    calibrated = CalibratedClassifierCV(estimator=candidates[selected_name], method="sigmoid", cv=folds)
    calibrated.fit([feature_rows[i] for i in trainval], labels[trainval])
    test_prediction = calibrated.predict([feature_rows[i] for i in test])
    report = {
        "model_version": MODEL_VERSION,
        "dataset": "UCI PhiUSIIL Phishing URL Dataset",
        "dataset_records_after_exact_url_deduplication": len(data),
        "label_mapping": {"0": "phishing", "1": "legitimate"},
        "feature_policy": "20 lexical features derived from the URL string; no submitted URL is visited and no webpage-only dataset columns are used.",
        "split": {"train_fraction": round(len(train) / len(data), 4), "validation_fraction": round(len(validation) / len(data), 4), "test_fraction": round(len(test) / len(data), 4), "group": "exact dataset Domain", "random_state": 42},
        "validation_f1": validation_f1,
        "selected_model": selected_name,
        "test": _metrics(labels[test], test_prediction),
        "limitation": "Offline benchmark result; domain grouping reduces same-domain leakage, but data collection dates and current threat coverage are not guaranteed.",
    }
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": calibrated, "version": MODEL_VERSION, "labels": [0, 1], "dataset": report["dataset"]}, output_dir / "url-model.joblib")
    (output_dir / "url-model-metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
