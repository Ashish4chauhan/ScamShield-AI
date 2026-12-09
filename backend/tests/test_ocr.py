from PIL import Image

from app.services.ocr import extract_text


def test_ocr_preprocesses_images_and_estimates_quality_from_engine_confidence(monkeypatch):
    def fake_image_to_data(image, **_kwargs):
        assert image.mode == "L"
        return {"text": ["Your", "account", "is", "locked", "send", "your", "OTP"], "conf": ["92", "88", "90", "95", "87", "91", "94"]}

    monkeypatch.setattr("app.services.ocr.pytesseract.image_to_data", fake_image_to_data)
    text, quality = extract_text(Image.new("RGB", (1200, 500), "white"))

    assert text == "Your account is locked send your OTP"
    assert quality == "high"


def test_ocr_reports_low_quality_for_low_confidence_output(monkeypatch):
    monkeypatch.setattr("app.services.ocr.pytesseract.image_to_data", lambda *_args, **_kwargs: {"text": ["x"], "conf": ["12"]})
    text, quality = extract_text(Image.new("RGB", (100, 100), "white"))

    assert text == "x"
    assert quality == "low"
