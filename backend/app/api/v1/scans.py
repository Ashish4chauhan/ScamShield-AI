import hashlib
import io

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import MAX_IMAGE_PIXELS, MAX_UPLOAD_BYTES
from app.core.limiter import limiter
from app.api.deps import get_current_user, require_allowed_origin
from app.database.session import get_db
from app.models.scan import Scan
from app.models.feedback import ScanFeedback
from app.models.user import User
from app.schemas.scans import FeedbackRequest, ScanDetailResponse, ScanHistoryItem, ScanResponse
from app.services.detection import analyze_message, analyze_url
from app.services.ocr import extract_text

router = APIRouter(prefix="/scans", tags=["scans"])


class MessageRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)


class URLRequest(BaseModel):
    url: str = Field(min_length=3, max_length=2048)


def _persist(db: Session, user: User, scan_type: str, raw_input: bytes, result: dict) -> dict:
    # Keep findings, not quoted source text, in durable scan history.
    stored_indicators = [
        {key: value for key, value in indicator.items() if key != "evidence"}
        for indicator in result["indicators"]
    ]
    scan = Scan(
        user_id=user.id,
        scan_type=scan_type,
        input_hash=hashlib.sha256(raw_input).hexdigest(),
        risk_score=result["risk_score"],
        risk_level=result["risk_level"],
        model_prediction=result["prediction"],
        model_confidence=result["confidence"],
        model_version=result["model_version"],
        indicators=stored_indicators,
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return {"id": scan.id, **result, "created_at": scan.created_at.isoformat()}


@router.post("/message", response_model=ScanResponse, dependencies=[Depends(require_allowed_origin)])
@limiter.limit("12/minute")
def scan_message(payload: MessageRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    result = analyze_message(payload.text)
    return _persist(db, user, "message", payload.text.encode("utf-8"), result)


@router.post("/url", response_model=ScanResponse, dependencies=[Depends(require_allowed_origin)])
@limiter.limit("12/minute")
def scan_url(payload: URLRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    result = analyze_url(payload.url)
    return _persist(db, user, "url", payload.url.encode("utf-8"), result)


@router.post("/screenshot", response_model=ScanResponse, dependencies=[Depends(require_allowed_origin)])
@limiter.limit("6/minute")
async def scan_screenshot(request: Request, file: UploadFile = File(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds the 5 MB upload limit.")
    try:
        image = Image.open(io.BytesIO(content))
        if image.format not in {"PNG", "JPEG", "WEBP"}:
            raise HTTPException(status_code=415, detail="Upload a PNG, JPG, or WebP image.")
        if image.width * image.height > MAX_IMAGE_PIXELS:
            raise HTTPException(status_code=413, detail="Image dimensions exceed the supported limit.")
        image.verify()
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(content))).convert("RGB")
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise HTTPException(status_code=413, detail="Image dimensions exceed the supported limit.") from exc
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(status_code=415, detail="The uploaded file is not a valid image.") from exc
    try:
        extracted, ocr_quality = extract_text(image)
    except (RuntimeError, OSError) as exc:
        raise HTTPException(status_code=503, detail="OCR is unavailable. Install Tesseract OCR to enable screenshot scans.") from exc
    if not extracted:
        raise HTTPException(status_code=422, detail="No readable text was found in this image.")
    result = analyze_message(extracted)
    result["extracted_text"] = extracted
    result["ocr_quality"] = ocr_quality
    return _persist(db, user, "screenshot", content, result)


@router.get("", response_model=list[ScanHistoryItem])
def list_scans(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    scan_type: str | None = Query(default=None, pattern="^(message|url|screenshot)$"),
    risk_level: str | None = Query(default=None, pattern="^(low|medium|high|critical)$"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    query = select(Scan).where(Scan.user_id == user.id)
    if scan_type:
        query = query.where(Scan.scan_type == scan_type)
    if risk_level:
        query = query.where(Scan.risk_level == risk_level)
    return db.scalars(query.order_by(Scan.created_at.desc()).offset(offset).limit(limit)).all()


@router.get("/{scan_id}", response_model=ScanDetailResponse)
def get_scan(scan_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scan = db.scalar(select(Scan).where(Scan.id == scan_id, Scan.user_id == user.id))
    if not scan:
        raise HTTPException(status_code=404, detail="Scan was not found.")
    return scan


@router.post("/{scan_id}/feedback", status_code=201, dependencies=[Depends(require_allowed_origin)])
def create_feedback(scan_id: str, payload: FeedbackRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scan = db.scalar(select(Scan).where(Scan.id == scan_id, Scan.user_id == user.id))
    if not scan:
        raise HTTPException(status_code=404, detail="Scan was not found.")
    existing = db.scalar(select(ScanFeedback.id).where(ScanFeedback.scan_id == scan.id, ScanFeedback.user_id == user.id))
    if existing:
        raise HTTPException(status_code=409, detail="Feedback was already submitted for this scan.")
    feedback = ScanFeedback(scan_id=scan.id, user_id=user.id, verdict=payload.verdict, comments=payload.comments)
    db.add(feedback)
    try:
        db.commit()
    except Exception as exc:
        db.rollback()
        constraint_name = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        error_text = str(exc.orig).casefold()
        duplicate = constraint_name == "uq_feedback_scan_user" or (
            "unique constraint failed" in error_text
            and "scan_feedback.scan_id" in error_text
            and "scan_feedback.user_id" in error_text
        )
        if duplicate:
            raise HTTPException(status_code=409, detail="Feedback was already submitted for this scan.") from exc
        raise
    return {"id": feedback.id, "scan_id": scan.id, "verdict": feedback.verdict, "created_at": feedback.created_at.isoformat()}


@router.delete("/{scan_id}", status_code=204, dependencies=[Depends(require_allowed_origin)])
def delete_scan(scan_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scan = db.scalar(select(Scan).where(Scan.id == scan_id, Scan.user_id == user.id))
    if not scan:
        raise HTTPException(status_code=404, detail="Scan was not found.")
    db.delete(scan)
    db.commit()
