import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Draft, Document
from app.schemas import DraftOut, DraftGenerateRequest
from app.services.draft_generator import DraftGeneratorService

logger = logging.getLogger(__name__)
router = APIRouter()
generator = DraftGeneratorService()


@router.post("/generate", response_model=DraftOut)
async def generate_draft(
    request: DraftGenerateRequest,
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == request.document_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")
    if doc.status != "ready":
        raise HTTPException(400, f"Document not ready (status: {doc.status})")

    draft = await generator.generate(doc, request.draft_type.value, db)
    return draft


@router.get("/", response_model=List[DraftOut])
def list_drafts(
    document_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Draft).order_by(Draft.created_at.desc())
    if document_id:
        q = q.filter(Draft.document_id == document_id)
    return q.all()


@router.get("/{draft_id}", response_model=DraftOut)
def get_draft(draft_id: str, db: Session = Depends(get_db)):
    draft = db.query(Draft).filter(Draft.id == draft_id).first()
    if not draft:
        raise HTTPException(404, "Draft not found")
    return draft


@router.post("/{draft_id}/regenerate", response_model=DraftOut)
async def regenerate_draft(draft_id: str, db: Session = Depends(get_db)):
    draft = db.query(Draft).filter(Draft.id == draft_id).first()
    if not draft:
        raise HTTPException(404, "Draft not found")
    doc = db.query(Document).filter(Document.id == draft.document_id).first()
    new_draft = await generator.generate(doc, draft.draft_type, db)
    return new_draft
