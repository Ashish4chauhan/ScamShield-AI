from pathlib import Path

from ml.src.training.message_model import load_messages, train_message_model


DATASET = Path(__file__).parents[1] / "datasets" / "uci_sms_spam" / "SMSSpamCollection"


def test_loader_normalizes_labels_and_removes_duplicate_text():
    messages = load_messages(DATASET)

    assert set(messages["label"]) == {"ham", "spam"}
    assert len(messages) == messages["text"].nunique()
    assert len(messages) == 5158


def test_training_compares_models_and_keeps_a_held_out_test_set(tmp_path):
    report = train_message_model(DATASET, tmp_path)

    assert {"LogisticRegression", "LinearSVC"} == set(report["validation_f1"])
    assert report["test"]["sample_count"] > 0
    assert report["test"]["false_positive_rate"] >= 0
    assert (tmp_path / "message-model.joblib").exists()


def test_saved_model_predicts_a_known_corpus_spam_message(tmp_path):
    from ml.src.inference.message_model import predict_message

    train_message_model(DATASET, tmp_path)
    message = "FreeMsg: Txt: CALL to No: 86888 & claim your reward of 3 hours talk time to use from your phone now!"
    result = predict_message(message, tmp_path / "message-model.joblib")

    assert result["prediction"] == "spam"
    assert 0 <= result["spam_probability"] <= 1
