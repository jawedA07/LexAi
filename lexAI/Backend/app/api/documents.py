import os
import uuid
import logging
from typing import List
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Document, DocumentChunk
from app.schemas import DocumentOut, DocumentDetail, ChunkOut
from app.services.document_processor import DocumentProcessor
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()
processor = DocumentProcessor()

ALLOWED_TYPES = {
    "application/pdf": "pdf",
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
    "text/plain": "txt",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
}


async def process_document_bg(doc_id: str):
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if not doc:
            return
        doc.status = "processing"
        db.commit()

        result = await processor.process(doc.filename, doc.file_type)

        doc.extracted_text = result["text"]
        doc.structured_data = result["structured_data"]
        doc.ocr_used = result["ocr_used"]
        doc.ocr_confidence = result.get("ocr_confidence")
        doc.page_count = result.get("page_count", 1)
        doc.chunk_count = len(result["chunks"])
        doc.status = "ready"
        db.commit()

        # Store chunks in MySQL
        for i, chunk in enumerate(result["chunks"]):
            db_chunk = DocumentChunk(
                id=str(uuid.uuid4()),
                document_id=doc_id,
                chunk_index=i,
                chunk_text=chunk["text"],
                page_number=chunk.get("page_number", 1),
                start_char=chunk.get("start_char", 0),
                end_char=chunk.get("end_char", 0),
            )
            db.add(db_chunk)
        db.commit()

        # Store embeddings in ChromaDB
        from app.services.embeddings import EmbeddingService
        emb = EmbeddingService()
        emb.store_chunks(doc_id, result["chunks"])
        logger.info(f"Document {doc_id} processed: {len(result['chunks'])} chunks")

    except Exception as e:
        logger.error(f"Processing failed for {doc_id}: {e}", exc_info=True)
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if doc:
            doc.status = "error"
            doc.error_message = str(e)
            db.commit()
    finally:
        db.close()


@router.post("/upload", response_model=DocumentOut)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    content_type = file.content_type or ""
    file_ext = ALLOWED_TYPES.get(content_type)
    if not file_ext:
        # Try by extension
        ext = (file.filename or "").rsplit(".", 1)[-1].lower()
        if ext in ["pdf", "png", "jpg", "jpeg", "txt", "docx"]:
            file_ext = ext
        else:
            raise HTTPException(400, f"Unsupported file type: {content_type}")

    doc_id = str(uuid.uuid4())
    saved_name = f"{doc_id}.{file_ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, saved_name)

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    content = await file.read()
    file_size = len(content)

    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if file_size > max_bytes:
        raise HTTPException(400, f"File too large. Max {settings.MAX_FILE_SIZE_MB}MB")

    with open(file_path, "wb") as f:
        f.write(content)

    doc = Document(
        id=doc_id,
        filename=saved_name,
        original_filename=file.filename or saved_name,
        file_type=file_ext,
        file_size=file_size,
        status="uploading",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    background_tasks.add_task(process_document_bg, doc_id)
    return doc


@router.get("/", response_model=List[DocumentOut])
def list_documents(db: Session = Depends(get_db)):
    return db.query(Document).order_by(Document.created_at.desc()).all()


@router.get("/{doc_id}", response_model=DocumentDetail)
def get_document(doc_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")
    return doc


@router.get("/{doc_id}/chunks", response_model=List[ChunkOut])
def get_chunks(doc_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")
    return db.query(DocumentChunk).filter(DocumentChunk.document_id == doc_id).order_by(DocumentChunk.chunk_index).all()


@router.delete("/{doc_id}")
def delete_document(doc_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")
    # Remove file
    file_path = os.path.join(settings.UPLOAD_DIR, doc.filename)
    if os.path.exists(file_path):
        os.remove(file_path)
    # Remove ChromaDB collection
    try:
        from app.services.embeddings import EmbeddingService
        EmbeddingService().delete_collection(doc_id)
    except Exception:
        pass
    db.delete(doc)
    db.commit()
    return {"message": "Document deleted"}
