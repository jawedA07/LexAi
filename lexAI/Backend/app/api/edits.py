import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import OperatorEdit, Draft
from app.schemas import EditSubmitRequest, EditOut
from app.services.edit_learner import EditLearnerService

logger = logging.getLogger(__name__)
router = APIRouter()
learner = EditLearnerService()


@router.post("/submit", response_model=EditOut)
async def submit_edit(request: EditSubmitRequest, db: Session = Depends(get_db)):
    draft = db.query(Draft).filter(Draft.id == request.draft_id).first()
    if not draft:
        raise HTTPException(404, "Draft not found")

    edit = await learner.process_edit(
        draft=draft,
        edited_content=request.edited_content,
        editor_notes=request.editor_notes,
        db=db,
    )
    return edit


@router.get("/", response_model=List[EditOut])
def list_edits(db: Session = Depends(get_db)):
    return db.query(OperatorEdit).order_by(OperatorEdit.created_at.desc()).limit(50).all()


@router.get("/{edit_id}", response_model=EditOut)
def get_edit(edit_id: str, db: Session = Depends(get_db)):
    edit = db.query(OperatorEdit).filter(OperatorEdit.id == edit_id).first()
    if not edit:
        raise HTTPException(404, "Edit not found")
    return edit
