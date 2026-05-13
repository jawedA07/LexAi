import uuid
import json
import logging
import difflib
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Draft, OperatorEdit, LearnedPattern

logger = logging.getLogger(__name__)


class EditLearnerService:
    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            self._client = Groq(api_key=settings.GROQ_API_KEY)
        return self._client

    async def process_edit(
        self,
        draft: Draft,
        edited_content: str,
        editor_notes: Optional[str],
        db: Session,
    ) -> OperatorEdit:
        original = draft.current_content or ""

        # Compute diff
        diff_summary = self._compute_diff(original, edited_content)

        # Similarity score
        similarity = difflib.SequenceMatcher(None, original, edited_content).ratio()

        # Extract patterns with Groq
        patterns = await self._extract_patterns(
            original, edited_content, diff_summary, editor_notes, draft.draft_type
        )

        # Store/update patterns in DB
        for p in patterns:
            self._upsert_pattern(p, draft.draft_type, db)

        # Create edit record
        edit = OperatorEdit(
            id=str(uuid.uuid4()),
            draft_id=draft.id,
            original_content=original,
            edited_content=edited_content,
            diff_summary=diff_summary,
            extracted_patterns=patterns,
            editor_notes=editor_notes,
            similarity_score=round(similarity, 3),
        )
        db.add(edit)

        # Update draft
        draft.current_content = edited_content
        draft.edit_count = (draft.edit_count or 0) + 1
        db.commit()
        db.refresh(edit)

        logger.info(
            f"Edit processed for draft {draft.id}: similarity={similarity:.2f}, "
            f"patterns={len(patterns)}"
        )
        return edit

    def _compute_diff(self, original: str, edited: str) -> Dict[str, Any]:
        orig_lines = original.splitlines(keepends=True)
        edit_lines = edited.splitlines(keepends=True)
        opcodes = difflib.SequenceMatcher(None, orig_lines, edit_lines).get_opcodes()

        added, removed, replaced = [], [], []
        for tag, i1, i2, j1, j2 in opcodes:
            if tag == "insert":
                added.append("".join(edit_lines[j1:j2]).strip()[:200])
            elif tag == "delete":
                removed.append("".join(orig_lines[i1:i2]).strip()[:200])
            elif tag == "replace":
                removed.append("".join(orig_lines[i1:i2]).strip()[:200])
                added.append("".join(edit_lines[j1:j2]).strip()[:200])

        orig_words = len(original.split())
        edit_words = len(edited.split())

        return {
            "additions": added[:10],
            "removals": removed[:10],
            "lines_added": sum(1 for t, *_ in opcodes if t in ("insert", "replace")),
            "lines_removed": sum(1 for t, *_ in opcodes if t in ("delete", "replace")),
            "word_count_change": edit_words - orig_words,
            "similarity": round(
                difflib.SequenceMatcher(None, original, edited).ratio(), 3
            ),
        }

    async def _extract_patterns(
        self,
        original: str,
        edited: str,
        diff: Dict,
        notes: Optional[str],
        draft_type: str,
    ) -> List[Dict[str, Any]]:
        if not settings.GROQ_API_KEY:
            return self._fallback_patterns(diff)

        # Truncate for API
        orig_snippet = original[:1500]
        edit_snippet = edited[:1500]

        prompt = f'''You are analyzing edits an operator made to a legal draft.

Draft Type: {draft_type}
Operator Notes: {notes or 'None provided'}

ORIGINAL (first 1500 chars):
{orig_snippet}

EDITED VERSION (first 1500 chars):
{edit_snippet}

Diff Summary:
- Lines added: {diff['lines_added']}
- Lines removed: {diff['lines_removed']}
- Word count change: {diff['word_count_change']}

Identify up to 5 reusable patterns from these edits. Each pattern should be a specific, actionable rule.

Respond with ONLY valid JSON:
{{
  "patterns": [
    {{
      "type": "tone|structure|content|format|completeness",
      "description": "Actionable rule in one sentence",
      "example_before": "Short example of what to avoid",
      "example_after": "Short example of preferred style",
      "impact_score": 0.0-1.0
    }}
  ]
}}'''

        try:
            client = self._get_client()
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": "You extract reusable editing patterns from legal draft revisions."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.1,
                max_tokens=800,
            )
            text = response.choices[0].message.content.strip()
            # Strip markdown fences if present
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            data = json.loads(text)
            return data.get("patterns", [])[:5]
        except Exception as e:
            logger.error(f"Groq pattern extraction error: {e}")
            return self._fallback_patterns(diff)

    def _fallback_patterns(self, diff: Dict) -> List[Dict[str, Any]]:
        patterns = []
        if diff["word_count_change"] > 50:
            patterns.append({
                "type": "completeness",
                "description": "Add more detail and expand explanations",
                "example_before": None,
                "example_after": None,
                "impact_score": 0.6,
            })
        elif diff["word_count_change"] < -50:
            patterns.append({
                "type": "format",
                "description": "Keep responses concise and remove unnecessary detail",
                "example_before": None,
                "example_after": None,
                "impact_score": 0.6,
            })
        return patterns

    def _upsert_pattern(self, pattern: Dict, draft_type: str, db: Session):
        desc = pattern.get("description", "")
        if not desc:
            return

        existing = (
            db.query(LearnedPattern)
            .filter(
                LearnedPattern.draft_type == draft_type,
                LearnedPattern.description == desc,
            )
            .first()
        )

        if existing:
            existing.frequency += 1
            existing.impact_score = max(existing.impact_score, pattern.get("impact_score", 0.5))
        else:
            new_p = LearnedPattern(
                id=str(uuid.uuid4()),
                draft_type=draft_type,
                pattern_type=pattern.get("type", "general"),
                description=desc,
                example_before=pattern.get("example_before"),
                example_after=pattern.get("example_after"),
                frequency=1,
                impact_score=pattern.get("impact_score", 0.5),
            )
            db.add(new_p)

        db.commit()
