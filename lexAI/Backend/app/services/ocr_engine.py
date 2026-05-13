import logging
import tempfile
from typing import Tuple, Optional

logger = logging.getLogger(__name__)


class OCREngine:
    def ocr_pdf(self, pdf_path: str) -> Tuple[str, float]:
        try:
            from pdf2image import convert_from_path
            images = convert_from_path(pdf_path, dpi=200)
        except Exception as e:
            logger.error(f"pdf2image error: {e}")
            return "", 0.0

        all_text = []
        total_conf = 0.0
        for i, image in enumerate(images):
            try:
                text, conf = self.run_ocr_image(image)
                all_text.append(text)
                total_conf += conf
            except Exception as e:
                logger.warning(f"OCR error on page {i+1}: {e}")

        combined = "\n\n".join(all_text)
        avg_conf = total_conf / len(images) if images else 0.0
        return combined, round(avg_conf, 2)

    def run_ocr(self, image_path: str) -> Tuple[str, float]:
        from PIL import Image
        image = Image.open(image_path)
        return self.run_ocr_image(image)

    def run_ocr_image(self, image) -> Tuple[str, float]:
        import pytesseract
        from PIL import ImageFilter, ImageEnhance

        image = image.convert("L")
        image = ImageEnhance.Contrast(image).enhance(2.0)
        image = image.filter(ImageFilter.SHARPEN)

        data = pytesseract.image_to_data(
            image, output_type=pytesseract.Output.DICT, config="--oem 3 --psm 6"
        )

        words = [w for w in data["text"] if str(w).strip()]
        confs = [int(c) for c, w in zip(data["conf"], data["text"])
                 if str(w).strip() and int(c) >= 0]
        avg_conf = sum(confs) / len(confs) / 100 if confs else 0.0

        text = pytesseract.image_to_string(image, config="--oem 3 --psm 6")
        return text.strip(), round(avg_conf, 2)
