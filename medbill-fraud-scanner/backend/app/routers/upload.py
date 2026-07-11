"""POST /api/upload — accepts a PDF/image bill, runs OCR, stores the
extracted text in the in-memory document store, returns a document_id."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.models.schemas import UploadResponse
from app.services.ocr_service import extract_text
from app.store import document_store

router = APIRouter(prefix="/api", tags=["upload"])

ALLOWED_CONTENT_TYPES = {"application/pdf", "image/png", "image/jpeg", "image/jpg"}
MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB


@router.post("/upload", response_model=UploadResponse)
def upload_document(file: UploadFile = File(...)) -> UploadResponse:
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{file.content_type}'. Upload a PDF, PNG, or JPG.",
        )

    file_bytes = file.file.read()
    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=400, detail="File too large (max 15MB).")
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        raw_text, page_count = extract_text(file_bytes, file.content_type, file.filename or "")
    except Exception as exc:  # OCR failures shouldn't 500 silently
        raise HTTPException(status_code=422, detail=f"Could not read document: {exc}") from exc

    if not raw_text.strip():
        raise HTTPException(
            status_code=422,
            detail="No text could be extracted from this document. Try a clearer scan or a text-based PDF.",
        )

    document_id = str(uuid.uuid4())
    document_store.save_document(document_id, raw_text=raw_text, filename=file.filename or "upload")

    return UploadResponse(
        document_id=document_id,
        filename=file.filename or "upload",
        raw_text_preview=raw_text[:500],
        page_count=page_count,
    )
