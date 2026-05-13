from pydantic import BaseModel, Field
from typing import Optional, List, Any, Dict
from datetime import datetime
from enum import Enum


class DraftType(str, Enum):
    case_summary = "case_summary"
    title_review = "title_review"
    notice_summary = "notice_summary"
    checklist = "checklist"
    memo = "memo"


class DocumentStatus(str, Enum):
    uploading = "uploading"
    processing = "processing"
    ready = "ready"
    error = "error"


class DocumentOut(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    status: DocumentStatus
    ocr_used: bool
    ocr_confidence: Optional[float]
    page_count: int
    chunk_count: int
    structured_data: Optional[Dict[str, Any]]
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DocumentDetail(DocumentOut):
    extracted_text: Optional[str]


class ChunkOut(BaseModel):
    id: str
    chunk_index: int
    chunk_text: str
    page_number: int
    start_char: int
    end_char: int

    class Config:
        from_attributes = True


class EvidenceChunk(BaseModel):
    chunk_id: str
    chunk_text: str
    page_number: int
    relevance_score: float
    document_id: str


class DraftGenerateRequest(BaseModel):
    document_id: str
    draft_type: DraftType


class DraftOut(BaseModel):
    id: str
    document_id: str
    draft_type: str
    current_content: str
    evidence_chunks: Optional[List[EvidenceChunk]]
    patterns_applied: Optional[List[str]]
    generation_metadata: Optional[Dict[str, Any]]
    edit_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class EditSubmitRequest(BaseModel):
    draft_id: str
    edited_content: str
    editor_notes: Optional[str] = None


class EditOut(BaseModel):
    id: str
    draft_id: str
    similarity_score: Optional[float]
    diff_summary: Optional[Dict[str, Any]]
    extracted_patterns: Optional[List[Dict[str, Any]]]
    editor_notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class PatternOut(BaseModel):
    id: str
    draft_type: str
    pattern_type: str
    description: str
    example_before: Optional[str]
    example_after: Optional[str]
    frequency: int
    impact_score: float

    class Config:
        from_attributes = True


class AnalyticsStats(BaseModel):
    total_documents: int
    total_drafts: int
    total_edits: int
    total_patterns: int
    avg_similarity_score: Optional[float]
    documents_by_type: Dict[str, int]
    drafts_by_type: Dict[str, int]


class ImprovementMetric(BaseModel):
    edit_number: int
    similarity_score: float
    patterns_extracted: int
    created_at: datetime
