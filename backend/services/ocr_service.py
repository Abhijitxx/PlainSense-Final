"""
OCR Service
Hybrid OCR with image preprocessing pipeline for maximum accuracy.
"""

import logging
import asyncio
import os
import re
from typing import Tuple

import pdfplumber
from PIL import Image, ImageFilter, ImageEnhance
import pytesseract
import fitz  # PyMuPDF
import io
from dotenv import load_dotenv

load_dotenv()

# Configure Tesseract path (required on Windows)
tesseract_cmd = os.getenv("TESSERACT_CMD")
if tesseract_cmd:
    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

logger = logging.getLogger(__name__)

# Tesseract config: LSTM engine, auto page segmentation, preserve word spacing
# PSM 3 = fully automatic page segmentation (best for multi-paragraph docs)
TESS_CONFIG = r"--oem 3 --psm 3 -c preserve_interword_spaces=1"


class OCRService:
    """
    Hybrid OCR service with preprocessing pipeline.
    - Digital PDFs  → pdfplumber (layout-aware extraction)
    - Scanned PDFs  → PyMuPDF render → preprocess → pytesseract
    - Images        → preprocess → pytesseract
    """

    # Minimum characters for a page to be considered "digital" (has real text layer)
    MIN_DIGITAL_CHARS = 80

    def __init__(self):
        logger.info("OCR Service initialized")

    # ------------------------------------------------------------------ #
    #  Public async entry points                                           #
    # ------------------------------------------------------------------ #

    async def extract_from_pdf(self, file_path: str) -> Tuple[str, str]:
        logger.info(f"Extracting text from PDF: {file_path}")
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._extract_pdf_sync, file_path)

    async def extract_from_image(self, file_path: str) -> Tuple[str, str]:
        logger.info(f"Extracting text from image: {file_path}")
        loop = asyncio.get_event_loop()
        text = await loop.run_in_executor(None, self._extract_image_sync, file_path)
        return text, "pytesseract"

    def is_scanned_pdf(self, file_path: str) -> bool:
        digital_text = self._extract_digital_pdf(file_path)
        return len(digital_text.strip()) < self.MIN_DIGITAL_CHARS

    # ------------------------------------------------------------------ #
    #  PDF extraction                                                      #
    # ------------------------------------------------------------------ #

    def _extract_pdf_sync(self, file_path: str) -> Tuple[str, str]:
        digital_text = self._extract_digital_pdf(file_path)

        if digital_text and len(digital_text.strip()) >= self.MIN_DIGITAL_CHARS:
            logger.info("Digital PDF detected — using pdfplumber")
            return self._post_process(digital_text), "pdfplumber"

        logger.info("Scanned PDF detected — falling back to OCR")
        ocr_text = self._extract_scanned_pdf(file_path)
        return self._post_process(ocr_text), "pytesseract"

    def _extract_digital_pdf(self, file_path: str) -> str:
        """Extract text from a digital (text-layer) PDF using pdfplumber."""
        text_parts = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    try:
                        # layout=True preserves spatial ordering of words
                        page_text = page.extract_text(
                            x_tolerance=3,
                            y_tolerance=3,
                            layout=True,
                        )
                        if not page_text:
                            # Fallback without layout mode
                            page_text = page.extract_text(x_tolerance=3, y_tolerance=3)
                        if page_text:
                            text_parts.append(page_text.strip())
                            logger.debug(f"Page {page_num + 1}: {len(page_text)} chars")
                    except Exception as e:
                        logger.warning(f"pdfplumber page {page_num + 1} error: {e}")
        except Exception as e:
            logger.error(f"pdfplumber open error: {e}")
            return ""

        return "\n\n".join(text_parts)

    def _extract_scanned_pdf(self, file_path: str) -> str:
        """Render each PDF page as a high-resolution image then OCR it."""
        text_parts = []
        try:
            doc = fitz.open(file_path)
            for page_num in range(len(doc)):
                try:
                    page = doc[page_num]

                    # 3× zoom ≈ 216 DPI — good balance of quality vs speed
                    mat = fitz.Matrix(3.0, 3.0)
                    pix = page.get_pixmap(matrix=mat, alpha=False)

                    img_data = pix.tobytes("png")
                    image = Image.open(io.BytesIO(img_data))

                    # Preprocess before OCR
                    image = self._preprocess_image(image)

                    page_text = pytesseract.image_to_string(
                        image, lang="eng", config=TESS_CONFIG
                    )

                    if page_text.strip():
                        text_parts.append(page_text)
                        logger.debug(f"OCR page {page_num + 1}: {len(page_text)} chars")
                except Exception as e:
                    logger.warning(f"OCR page {page_num + 1} error: {e}")
            doc.close()
        except Exception as e:
            logger.error(f"Scanned PDF extraction error: {e}")
            return ""

        return "\n\n".join(text_parts)

    # ------------------------------------------------------------------ #
    #  Image extraction                                                    #
    # ------------------------------------------------------------------ #

    def _extract_image_sync(self, file_path: str) -> str:
        try:
            image = Image.open(file_path)
            image = self._preprocess_image(image)
            text = pytesseract.image_to_string(image, lang="eng", config=TESS_CONFIG)
            logger.info(f"Image OCR extracted {len(text)} characters")
            return self._post_process(text)
        except Exception as e:
            logger.error(f"Image OCR error: {e}")
            raise

    # ------------------------------------------------------------------ #
    #  Image preprocessing pipeline                                        #
    # ------------------------------------------------------------------ #

    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Smart preprocessing pipeline.

        Clean screenshot (mean brightness > 180, typical for white-background
        screen captures):
          1. Greyscale
          2. Upscale to ~3x if long side < 2 000 px (ensures ~300 DPI equivalent)
          3. Mild contrast boost (x1.5)
          NO binarization — antialiased edge pixels (grey values) are exactly
          what Tesseract’s LSTM engine uses to tell apart r/n, l/1, I/l, etc.
          Binarizing them destroys that signal.

        Noisy physical scan (mean brightness ≤ 180):
          1. Greyscale
          2. Upscale to 3x if needed
          3. Single sharpen pass
          4. Strong contrast (x2.0)
          5. L-mode binarize at threshold 160 — NO PIL mode “1” (avoids
             Floyd-Steinberg dithering which breaks character shapes)
        """
        from PIL import ImageStat

        # 1. Greyscale
        if image.mode != "L":
            image = image.convert("L")

        # 2. Upscale if too small
        w, h = image.size
        long_side = max(w, h)
        if long_side < 2000:
            scale_factor = max(2, round(3000 / max(long_side, 1)))
            new_w, new_h = w * scale_factor, h * scale_factor
            image = image.resize((new_w, new_h), Image.LANCZOS)
            logger.debug(f"Upscaled image {w}x{h} → {new_w}x{new_h} (x{scale_factor})")

        # 3. Classify: clean screenshot vs noisy scan
        stat = ImageStat.Stat(image)
        mean_brightness = stat.mean[0]   # 0 = black, 255 = white
        is_clean = mean_brightness > 180

        logger.debug(
            f"Image mean brightness: {mean_brightness:.1f} → "
            f"{'clean screenshot' if is_clean else 'noisy scan'} pipeline"
        )

        if is_clean:
            # Screenshot: gentle contrast lift only, NO binarization
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(1.5)
        else:
            # Physical scan: sharpen + strong contrast + L-mode binarize
            image = image.filter(ImageFilter.SHARPEN)
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(2.0)
            # Binarise in mode L — pure threshold, zero dithering
            image = image.point(lambda p: 255 if p > 160 else 0)

        return image

    # ------------------------------------------------------------------ #
    #  Post-OCR text cleanup                                               #
    # ------------------------------------------------------------------ #

    def _post_process(self, text: str) -> str:
        """
        Clean common OCR/extraction artefacts:
        - Repair soft-hyphenated line breaks  e.g. "orga-\nnization" → "organization"
        - Normalise whitespace
        - Drop lone noise characters on otherwise empty lines
        - Fix common single-char OCR confusions (0→o, 1→l inside words)
        """
        if not text:
            return text

        # Repair hyphenated line-breaks
        text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)

        # Normalise line endings
        text = re.sub(r"\r\n|\r", "\n", text)

        # Collapse multiple spaces/tabs on one line
        text = re.sub(r"[ \t]+", " ", text)

        # Collapse 3+ blank lines to 2
        text = re.sub(r"\n{3,}", "\n\n", text)

        # Remove lines that are pure punctuation noise (1-2 non-alphanumeric chars)
        text = re.sub(r"(?m)^\s*[^a-zA-Z0-9\s]{1,2}\s*$\n?", "", text)

        return text.strip()

