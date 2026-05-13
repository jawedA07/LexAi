import uuid
import logging
import json
from datetime import datetime
from typing import List, Dict, Any
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Document, DocumentChunk, Draft, LearnedPattern
from app.schemas import EvidenceChunk

logger = logging.getLogger(__name__)

DRAFT_PROMPTS = {
    "case_summary": (
        "You are a senior legal analyst at Pearson Specter Litt. "
        "Write a concise, factual Case Fact Summary based ONLY on the provided document evidence. "
        "Structure: 1) Parties & Background, 2) Key Facts, 3) Legal Issues, 4) Critical Dates & Amounts, 5) Open Questions. "
        "Cite sources as [Page X] after each factual statement. Do not speculate beyond the evidence."
    ),
    "title_review": (
        "You are a title review attorney at Pearson Specter Litt. "
        "Produce a Title Review Summary based ONLY on the provided document evidence. "
        "Structure: 1) Property Description, 2) Chain of Title, 3) Encumbrances & Liens, 4) Exceptions, 5) Recommendations. "
        "Cite sources as [Page X]. Flag any gaps or inconsistencies explicitly."
    ),
    "notice_summary": (
        "You are a legal analyst at Pearson Specter Litt. "
        "Write a Notice Summary based ONLY on the provided document evidence. "
        "Structure: 1) Notice Type & Parties, 2) Notice Date & Deadline, 3) Required Actions, 4) Consequences of Non-Compliance, 5) Analyst Notes. "
        "Cite sources as [Page X]. Be precise about dates and deadlines."
    ),
    "checklist": (
        "You are a legal analyst at Pearson Specter Litt. "
        "Create a Document Review Checklist based ONLY on the provided document evidence. "
        "For each item indicate: ✅ Present / ⚠️ Partial / ❌ Missing / ❓ Unclear. "
        "Include: Party identifications, Signatures, Dates, Key terms, Compliance clauses, Attachments referenced. "
        "Cite sources as [Page X]. End with a brief Risk Assessment."
    ),
    "memo": (
        "You are a senior associate at Pearson Specter Litt drafting an internal memo. "
        "Write a First-Pass Internal Memo based ONLY on the provided document evidence. "
        "Format: TO / FROM / DATE / RE / SUMMARY / KEY FINDINGS / RECOMMENDED NEXT STEPS. "
        "Cite sources as [Page X]. Keep language professional and action-oriented."
    ),
}

DRAFT_QUERIES = {
    "case_summary": "parties facts legal issues dates amounts claims jurisdiction",
    "title_review": "property title chain encumbrances liens easements exceptions",
    "notice_summary": "notice deadline required action compliance penalty parties",
    "checklist": "signature date clause attachment party obligation",
    "memo": "summary findings issues recommendations next steps",
}


class DraftGeneratorService:
    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            self._client = Groq(api_key=settings.GROQ_API_KEY)
        return self._client

    async def generate(self, doc: Document, draft_type: str, db: Session) -> Draft:
        from app.services.retrieval import RetrievalService
        from app.models import DocumentChunk

        retrieval = RetrievalService()

        # Get all chunks from DB
        db_chunks = (
            db.query(DocumentChunk)
            .filter(DocumentChunk.document_id == doc.id)
            .order_by(DocumentChunk.chunk_index)
            .all()
        )
        all_chunks = [
            {
                "text": c.chunk_text,
                "page_number": c.page_number,
                "start_char": c.start_char,
                "end_char": c.end_char,
            }
            for c in db_chunks
        ]

        query = DRAFT_QUERIES.get(draft_type, "key facts and information")
        retrieved = retrieval.retrieve(doc.id, all_chunks, query, top_k=7)

        # Build context
        evidence_text = self._build_evidence_text(retrieved)

        # Get applicable patterns
        patterns = self._get_patterns(draft_type, db)
        pattern_text = self._format_patterns(patterns)

        # Build prompt
        system = DRAFT_PROMPTS.get(draft_type, DRAFT_PROMPTS["memo"])
        user_prompt = self._build_user_prompt(
            doc, draft_type, evidence_text, pattern_text
        )

        # Call Groq when available, otherwise fall back to a deterministic draft
        if settings.GROQ_API_KEY:
            try:
                client = self._get_client()
                logger.info(f"Calling Groq for {draft_type} on doc {doc.id}")

                response = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.2,
                    max_tokens=2500,
                )
                content = response.choices[0].message.content
            except Exception as e:
                logger.warning(f"Groq generation failed, using fallback draft: {e}")
                content = self._fallback_content(doc, draft_type, retrieved, patterns)
        else:
            content = self._fallback_content(doc, draft_type, retrieved, patterns)

        # Build evidence chunks for DB
        evidence_chunks = [
            EvidenceChunk(
                chunk_id=c.get("chunk_id", ""),
                chunk_text=c["chunk_text"],
                page_number=c.get("page_number", 1),
                relevance_score=c.get("relevance_score", 0.0),
                document_id=doc.id,
            ).model_dump()
            for c in retrieved
        ]

        # Save draft
        draft = Draft(
            id=str(uuid.uuid4()),
            document_id=doc.id,
            draft_type=draft_type,
            original_content=content,
            current_content=content,
            evidence_chunks=evidence_chunks,
            patterns_applied=[p.description for p in patterns],
            generation_metadata={
                "model": "claude-sonnet-4-20250514",
                "chunks_used": len(retrieved),
                "patterns_used": len(patterns),
                "generated_at": datetime.utcnow().isoformat(),
            },
        )
        db.add(draft)
        db.commit()
        db.refresh(draft)
        logger.info(f"Draft {draft.id} created")
        return draft

    def _build_evidence_text(self, chunks: List[Dict]) -> str:
        lines = []
        for chunk in chunks:
            pg = chunk.get("page_number", 1)
            score = chunk.get("relevance_score", 0)
            lines.append(
                f"--- [Page {pg} | Relevance: {score:.2f}] ---\n{chunk['chunk_text']}"
            )
        return "\n\n".join(lines)

    def _get_patterns(self, draft_type: str, db: Session) -> List[LearnedPattern]:
        return (
            db.query(LearnedPattern)
            .filter(LearnedPattern.draft_type == draft_type)
            .order_by(
                LearnedPattern.frequency.desc(),
                LearnedPattern.impact_score.desc(),
            )
            .limit(5)
            .all()
        )

    def _format_patterns(self, patterns: List[LearnedPattern]) -> str:
        if not patterns:
            return ""
        lines = ["\n\n## Style Guidelines (learned from operator edits):"]
        for p in patterns:
            lines.append(f"- [{p.pattern_type.upper()}] {p.description}")
            if p.example_before and p.example_after:
                lines.append(f"  Before: {p.example_before[:100]}")
                lines.append(f"  After: {p.example_after[:100]}")
        return "\n".join(lines)

    def _fallback_content(
        self, doc: Document, draft_type: str, retrieved: List[Dict[str, Any]], patterns: List[LearnedPattern]
    ) -> str:
        def fmt_page(c):
            return f"[Page {c.get('page_number', 1)}]"

        title = draft_type.replace('_', ' ').title()
        lines = [
            f"{title}",
            f"Source Document: {doc.original_filename}",
            "",
            "1. Parties & Background",
            f"- Document analyzed with {len(retrieved)} supporting evidence chunk(s).",
        ]
        if doc.structured_data:
            s = doc.structured_data
            if s.get('case_number'):
                lines.append(f"- Case number: {s['case_number']} {fmt_page(retrieved[0]) if retrieved else ''}".strip())
            if s.get('plaintiff') or s.get('defendant'):
                lines.append(f"- Parties: {s.get('plaintiff', 'Unknown')} vs. {s.get('defendant', 'Unknown')} {fmt_page(retrieved[0]) if retrieved else ''}".strip())
            if s.get('jurisdiction'):
                lines.append(f"- Jurisdiction: {s['jurisdiction']} {fmt_page(retrieved[0]) if retrieved else ''}".strip())
        lines.extend([
            "",
            "2. Key Facts",
        ])
        for c in retrieved[:4]:
            lines.append(f"- {c['chunk_text'][:220].strip()} {fmt_page(c)}")
        lines.extend([
            "",
            "3. Open Items",
            "- Missing or incomplete items should be validated against the source document.",
            "",
            "4. Learned Style Rules",
        ])
        if patterns:
            for p in patterns[:3]:
                lines.append(f"- {p.description}")
        else:
            lines.append("- No learned style rules yet.")
        return "\n".join(lines).strip()

    def _build_user_prompt(
        self, doc: Document, draft_type: str, evidence: str, patterns: str
    ) -> str:
        s = doc.structured_data or {}
        meta_lines = []
        if s.get("document_type"):
            meta_lines.append(f"Document Type: {s['document_type']}")
        if s.get("case_number"):
            meta_lines.append(f"Case Number: {s['case_number']}")
        if s.get("plaintiff"):
            meta_lines.append(f"Plaintiff: {s['plaintiff']}")
        if s.get("defendant"):
            meta_lines.append(f"Defendant: {s['defendant']}")
        if s.get("jurisdiction"):
            meta_lines.append(f"Jurisdiction: {s['jurisdiction']}")
        if s.get("dates_mentioned"):
            meta_lines.append(f"Dates: {', '.join(s['dates_mentioned'][:3])}")
        if s.get("amounts"):
            meta_lines.append(f"Amounts: {', '.join(s['amounts'][:3])}")

        meta = "\n".join(meta_lines) if meta_lines else "No structured metadata extracted."

        return f'''Document: {doc.original_filename}
Draft Type: {draft_type.replace('_', ' ').title()}

## Extracted Metadata:
{meta}

## Relevant Evidence from Document:
{evidence}
{patterns}

Please generate the {draft_type.replace('_', ' ')} now. Ground every statement in the evidence above. Use [Page X] citations.'''
