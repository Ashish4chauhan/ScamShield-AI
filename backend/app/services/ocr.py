import os
import shutil
from pathlib import Path

import cv2
import numpy as np
import pytesseract
from PIL import Image
from pytesseract import Output


_tesseract_cmd = os.getenv("TESSERACT_CMD")
if _tesseract_cmd:
    pytesseract.pytesseract.tesseract_cmd = _tesseract_cmd
elif not shutil.which("tesseract"):
    _windows_tesseract = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
    if _windows_tesseract.is_file():
        pytesseract.pytesseract.tesseract_cmd = str(_windows_tesseract)


def extract_text(image: Image.Image) -> tuple[str, str]:
    grayscale = cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2GRAY)
    if grayscale.shape[1] < 1000:
        scale = min(2.0, 1000 / grayscale.shape[1])
        grayscale = cv2.resize(grayscale, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    processed = cv2.adaptiveThreshold(grayscale, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11)
    data = pytesseract.image_to_data(Image.fromarray(processed), output_type=Output.DICT, timeout=15)
    words = [word.strip() for word in data.get("text", []) if word.strip()]
    confidence_values = []
    for value in data.get("conf", []):
        try:
            confidence = float(value)
            if confidence >= 0:
                confidence_values.append(confidence)
        except (TypeError, ValueError):
            continue
    extracted = " ".join(words).strip()
    mean_confidence = sum(confidence_values) / len(confidence_values) if confidence_values else 0
    quality = "low" if len(extracted) < 8 or mean_confidence < 35 else "medium" if len(extracted) < 30 or mean_confidence < 70 else "high"
    return extracted, quality
