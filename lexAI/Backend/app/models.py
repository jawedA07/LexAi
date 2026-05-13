import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Text, Integer, Float, Enum, JSON,
    ForeignKey, DateTime, Boolean
)
from sqlalchemy.orm import relationship
from app.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class Document(Base):
    __tablename__ = "documents"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_size = Column(Integer, default=0)
    status = Column(
        Enum("uploading", "processing", "ready", "error"),
        default="uploading",
    )
    extracted_text = Column(Text(length=4294967295), nullable=True)
    structured_data = Column(JSON, nullable=True)
    ocr_used = Column(Boolean, default=False)
    ocr_confidence = Column(Float, nullable=True)
    page_count = Column(Integer, default=1)
    chunk_count = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")
    drafts = relationship("Draft", back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    chunk_text = Column(Text, nullable=False)
    page_number = Column(Integer, default=1)
    start_char = Column(Integer, default=0)
    end_char = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="chunks")


class Draft(Base):
    __tablename__ = "drafts"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=False)
    draft_type = Column(
        Enum("case_summary", "title_review", "notice_summary", "checklist", "memo"),
        nullable=False,
    )
    original_content = Column(Text(length=4294967295), nullable=True)
    current_content = Column(Text(length=4294967295), nullable=True)
    evidence_chunks = Column(JSON, nullable=True)
    generation_metadata = Column(JSON, nullable=True)
    patterns_applied = Column(JSON, nullable=True)
    edit_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    document = relationship("Document", back_populates="drafts")
    edits = relationship("OperatorEdit", back_populates="draft", cascade="all, delete-orphan")


class OperatorEdit(Base):
    __tablename__ = "operator_edits"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    draft_id = Column(String(36), ForeignKey("drafts.id"), nullable=False)
    original_content = Column(Text(length=4294967295), nullable=False)
    edited_content = Column(Text(length=4294967295), nullable=False)
    diff_summary = Column(JSON, nullable=True)
    extracted_patterns = Column(JSON, nullable=True)
    editor_notes = Column(Text, nullable=True)
    similarity_score = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    draft = relationship("Draft", back_populates="edits")


class LearnedPattern(Base):
    __tablename__ = "learned_patterns"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    draft_type = Column(String(100), nullable=False)
    pattern_type = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    example_before = Column(Text, nullable=True)
    example_after = Column(Text, nullable=True)
    frequency = Column(Integer, default=1)
    impact_score = Column(Float, default=0.5)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
