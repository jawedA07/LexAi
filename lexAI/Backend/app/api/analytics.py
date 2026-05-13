from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List

from app.database import get_db
from app.models import Document, Draft, OperatorEdit, LearnedPattern
from app.schemas import AnalyticsStats, ImprovementMetric, PatternOut

router = APIRouter()


@router.get("/stats", response_model=AnalyticsStats)
def get_stats(db: Session = Depends(get_db)):
    total_docs = db.query(func.count(Document.id)).scalar()
    total_drafts = db.query(func.count(Draft.id)).scalar()
    total_edits = db.query(func.count(OperatorEdit.id)).scalar()
    total_patterns = db.query(func.count(LearnedPattern.id)).scalar()
    avg_sim = db.query(func.avg(OperatorEdit.similarity_score)).scalar()

    # Documents by file type
    docs_by_type = {}
    for row in db.query(Document.file_type, func.count(Document.id)).group_by(Document.file_type).all():
        docs_by_type[row[0]] = row[1]

    # Drafts by type
    drafts_by_type = {}
    for row in db.query(Draft.draft_type, func.count(Draft.id)).group_by(Draft.draft_type).all():
        drafts_by_type[row[0]] = row[1]

    return AnalyticsStats(
        total_documents=total_docs or 0,
        total_drafts=total_drafts or 0,
        total_edits=total_edits or 0,
        total_patterns=total_patterns or 0,
        avg_similarity_score=round(avg_sim, 3) if avg_sim else None,
        documents_by_type=docs_by_type,
        drafts_by_type=drafts_by_type,
    )


@router.get("/patterns", response_model=List[PatternOut])
def get_patterns(db: Session = Depends(get_db)):
    return (
        db.query(LearnedPattern)
        .order_by(LearnedPattern.frequency.desc(), LearnedPattern.impact_score.desc())
        .limit(30)
        .all()
    )


@router.get("/improvement", response_model=List[ImprovementMetric])
def get_improvement(db: Session = Depends(get_db)):
    edits = (
        db.query(OperatorEdit)
        .filter(OperatorEdit.similarity_score.isnot(None))
        .order_by(OperatorEdit.created_at.asc())
        .all()
    )
    return [
        ImprovementMetric(
            edit_number=i + 1,
            similarity_score=e.similarity_score,
            patterns_extracted=len(e.extracted_patterns or []),
            created_at=e.created_at,
        )
        for i, e in enumerate(edits)
    ]
