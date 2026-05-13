import os
import re
import logging
from typing import Dict, Any, List
from app.config import settings

logger = logging.getLogger(__name__)

CHUNK_SIZE = 800       # characters
CHUNK_OVERLAP = 150


class DocumentProcessor:
    async def process(self, filename: str, file_type: str) -> Dict[str, Any]:
        file_path = os.path.join(settings.UPLOAD_DIR, filename)
        logger.info(f"Processing {filename} ({file_type})")

        text = ""
        pages = []
        ocr_used = False
        ocr_confidence = None
        page_count = 1

        try:
            if file_type == "pdf":
                text, pages, ocr_used, ocr_confidence = self._process_pdf(file_path)
                page_count = len(pages)
            elif file_type in ("png", "jpg", "jpeg"):
                from app.services.ocr_engine import OCREngine
                text, ocr_confidence = OCREngine().run_ocr(file_path)
                pages = [text]
                ocr_used = True
            elif file_type == "docx":
                text, pages = self._process_docx(file_path)
                page_count = len(pages)
            elif file_type == "txt":
                with open(file_path, "r", errors="replace") as f:
                    text = f.read()
                pages = [text]
            else:
                raise ValueError(f"Unsupported type: {file_type}")

            text = self._clean_text(text)
            structured = self._extract_structured(text)
            chunks = self._chunk_text(text, pages)

            return {
                "text": text,
                "pages": pages,
                "structured_data": structured,
                "chunks": chunks,
                "ocr_used": ocr_used,
                "ocr_confidence": ocr_confidence,
                "page_count": page_count,
            }
        except Exception as e:
            logger.error(f"Processing error: {e}", exc_info=True)
            raise

    def _process_pdf(self, path: str):
        import pdfplumber
        pages = []
        all_text = ""
        try:
            with pdfplumber.open(path) as pdf:
                for page in pdf.pages:
                    pt = page.extract_text() or ""
                    pages.append(pt)
                    all_text += pt + "\n"
        except Exception as e:
            logger.warning(f"pdfplumber error: {e}")

        if len(all_text.strip()) < 100:
            # Likely scanned — OCR it
            logger.info("Low text yield — switching to OCR")
            from app.services.ocr_engine import OCREngine
            engine = OCREngine()
            ocr_text, confidence = engine.ocr_pdf(path)
            return ocr_text, [ocr_text], True, confidence

        return all_text, pages, False, None

    def _process_docx(self, path: str):
        import docx
        doc = docx.Document(path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        text = "\n".join(paragraphs)
        # Treat every 20 paragraphs as a page
        page_size = 20
        pages = []
        for i in range(0, len(paragraphs), page_size):
            pages.append("\n".join(paragraphs[i:i + page_size]))
        return text, pages or [text]

    def _clean_text(self, text: str) -> str:
        text = re.sub(r"[^\x09\x0A\x0D\x20-\x7E\u00A0-\uFFFF]", " ", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _extract_structured(self, text: str) -> Dict[str, Any]:
        structured = {}

        # Case / docket number
        case_match = re.search(
            r"(?:case\s+no\.?|docket\s+no\.?|no\.?)\s*[:#]?\s*([\w\-/]+)",
            text, re.IGNORECASE
        )
        if case_match:
            structured["case_number"] = case_match.group(1).strip()

        # Parties (plaintiff / defendant)
        plaintiff = re.search(r"plaintiff[s]?[:\s]+([^,\n]+)", text, re.IGNORECASE)
        defendant = re.search(r"defendant[s]?[:\s]+([^,\n]+)", text, re.IGNORECASE)
        if plaintiff:
            structured["plaintiff"] = plaintiff.group(1).strip()[:100]
        if defendant:
            structured["defendant"] = defendant.group(1).strip()[:100]

        # VS / V pattern
        vs_match = re.search(r"([A-Z][\w\s]+)\s+v(?:s)?\.\s+([A-Z][\w\s]+)", text)
        if vs_match and "plaintiff" not in structured:
            structured["plaintiff"] = vs_match.group(1).strip()[:100]
            structured["defendant"] = vs_match.group(2).strip()[:100]

        # Dates
        dates = re.findall(
            r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4})\b",
            text
        )
        if dates:
            structured["dates_mentioned"] = list(dict.fromkeys(dates))[:5]

        # Dollar amounts
        amounts = re.findall(r"\$[\d,]+(?:\.\d{2})?", text)
        if amounts:
            structured["amounts"] = list(dict.fromkeys(amounts))[:5]

        # Jurisdiction / state
        states = ["Alabama","Alaska","Arizona","Arkansas","California","Colorado",
                  "Connecticut","Delaware","Florida","Georgia","Hawaii","Idaho",
                  "Illinois","Indiana","Iowa","Kansas","Kentucky","Louisiana",
                  "Maine","Maryland","Massachusetts","Michigan","Minnesota",
                  "Mississippi","Missouri","Montana","Nebraska","Nevada",
                  "New Hampshire","New Jersey","New Mexico","New York",
                  "North Carolina","North Dakota","Ohio","Oklahoma","Oregon",
                  "Pennsylvania","Rhode Island","South Carolina","South Dakota",
                  "Tennessee","Texas","Utah","Vermont","Virginia","Washington",
                  "West Virginia","Wisconsin","Wyoming"]
        for state in states:
            if state.lower() in text.lower():
                structured["jurisdiction"] = state
                break

        # Document type
        doc_types = {
            "contract": ["agreement", "contract", "terms", "covenant"],
            "complaint": ["complaint", "plaintiff alleges", "cause of action"],
            "motion": ["motion to", "motion for", "hereby moves"],
            "notice": ["notice of", "hereby notifies", "notice is given"],
            "order": ["it is ordered", "court orders", "so ordered"],
        }
        for dtype, keywords in doc_types.items():
            if any(kw in text.lower() for kw in keywords):
                structured["document_type"] = dtype
                break

        return structured

    def _chunk_text(self, text: str, pages: List[str]) -> List[Dict[str, Any]]:
        chunks = []
        # Build page index
        page_map = {}
        offset = 0
        for pg_num, pg_text in enumerate(pages, 1):
            page_map[pg_num] = (offset, offset + len(pg_text))
            offset += len(pg_text) + 1  # +1 for newline

        # Split into sentences first
        sentences = re.split(r"(?<=[.!?])\s+", text)
        current = ""
        current_start = 0
        pos = 0

        for sentence in sentences:
            if len(current) + len(sentence) > CHUNK_SIZE and current:
                # Save chunk
                page_num = self._find_page(current_start, page_map)
                chunks.append({
                    "text": current.strip(),
                    "page_number": page_num,
                    "start_char": current_start,
                    "end_char": current_start + len(current),
                })
                # Overlap: keep last CHUNK_OVERLAP chars
                overlap_text = current[-CHUNK_OVERLAP:] if len(current) > CHUNK_OVERLAP else current
                current = overlap_text + " " + sentence
                current_start = max(0, current_start + len(current) - CHUNK_OVERLAP - len(sentence))
            else:
                current = (current + " " + sentence).strip() if current else sentence
            pos += len(sentence) + 1

        if current.strip():
            page_num = self._find_page(current_start, page_map)
            chunks.append({
                "text": current.strip(),
                "page_number": page_num,
                "start_char": current_start,
                "end_char": current_start + len(current),
            })

        return chunks

    def _find_page(self, char_pos: int, page_map: Dict) -> int:
        for pg_num, (start, end) in page_map.items():
            if start <= char_pos < end:
                return pg_num
        return 1
