"""
TruthLens 2.0 Image Analysis & OCR Verification Service (Part 7)
----------------------------------------------------------------
- Validates uploaded images and inspects genuine dimensions, sharpness, and EXIF metadata.
- Runs real OCR via EasyOCR (English + Kannada) or pytesseract when available on the host.
- Reports honest `ocr_status: "unavailable"` when OCR engines cannot load (never fabricates OCR text).
- Runs contextual claim verification on extracted OCR text and/or user-provided caption.
- Explicitly distinguishes content/context analysis from photographic authenticity proof.
"""

from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

import cv2
import numpy as np
from PIL import ExifTags, Image

from .verification_service import verification_service

logger = logging.getLogger("truthlens.image")


class ImageAnalysisService:
    """Genuine image inspection, OCR extraction (when runtime available), and claim verification."""

    def __init__(self):
        self._easyocr_reader = None
        self._easyocr_checked = False
        self._easyocr_error: Optional[str] = None

    def _get_easyocr_reader(self):
        if self._easyocr_checked:
            return self._easyocr_reader
        self._easyocr_checked = True
        import os
        if os.getenv("ENABLE_ML_MODELS", "true").strip().lower() in ("0", "false", "no", "off"):
            self._easyocr_reader = None
            self._easyocr_error = "EasyOCR skipped because ENABLE_ML_MODELS=false."
            return None
        try:
            import easyocr
            self._easyocr_reader = easyocr.Reader(["en", "kn"], gpu=False, verbose=False)
            self._easyocr_error = None
        except Exception as exc:
            self._easyocr_reader = None
            self._easyocr_error = f"EasyOCR unavailable in current runtime ({type(exc).__name__})"
            logger.warning("EasyOCR init failed: %s", exc)
        return self._easyocr_reader

    def get_capabilities(self) -> Dict[str, Any]:
        tesseract_path = shutil.which("tesseract")
        return {
            "pillow_exif_inspection": True,
            "opencv_image_metrics": True,
            "easyocr_en_kn": {
                "checked": self._easyocr_checked,
                "available": self._easyocr_reader is not None,
                "error": self._easyocr_error,
            },
            "tesseract_cli_available": bool(tesseract_path),
            "deepfake_authenticity_detector": False,
            "note": "Image pipeline performs metadata inspection, OCR text extraction, and contextual claim verification; it does NOT claim to prove photographic authenticity or detect AI manipulation.",
        }

    def _extract_exif(self, img: Image.Image) -> Dict[str, str]:
        exif_out: Dict[str, str] = {}
        try:
            raw_exif = img.getexif()
            if not raw_exif:
                return exif_out
            for tag_id, val in raw_exif.items():
                tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
                if isinstance(val, (bytes, bytearray)):
                    continue
                s = str(val).strip()
                if s and len(s) <= 200:
                    exif_out[str(tag_name)] = s
        except Exception:
            pass
        return exif_out

    def _run_ocr(self, image_path: Path) -> Dict[str, Any]:
        # 1. Try EasyOCR (English + Kannada cached weights)
        reader = self._get_easyocr_reader()
        if reader is not None:
            try:
                raw_results = reader.readtext(str(image_path))
                blocks: List[Dict[str, Any]] = []
                texts: List[str] = []
                for bbox, text, conf in raw_results:
                    cleaned = text.strip()
                    if not cleaned:
                        continue
                    texts.append(cleaned)
                    blocks.append(
                        {
                            "text": cleaned,
                            "confidence": round(float(conf), 4),
                            "bounding_box": [[int(pt[0]), int(pt[1])] for pt in bbox],
                        }
                    )
                return {
                    "status": "ok",
                    "engine": "easyocr (en+kn)",
                    "extracted_text": " ".join(texts),
                    "blocks": blocks,
                }
            except Exception as exc:
                logger.warning("EasyOCR readtext failed: %s", exc)

        # 2. Try pytesseract if installed
        try:
            import pytesseract

            if shutil.which("tesseract"):
                text = pytesseract.image_to_string(Image.open(image_path)).strip()
                return {
                    "status": "ok",
                    "engine": "pytesseract",
                    "extracted_text": text,
                    "blocks": [{"text": text, "confidence": None, "bounding_box": None}] if text else [],
                }
        except Exception:
            pass

        return {
            "status": "unavailable",
            "engine": None,
            "extracted_text": "",
            "blocks": [],
            "reason": (
                self._easyocr_error
                or "Neither EasyOCR (PyTorch) nor Tesseract OCR is available in this runtime. "
                   "You may supply the image caption or claim text manually to verify contextual claims."
            ),
        }

    def analyze_image(
        self,
        image_path: Path,
        file_meta: Dict[str, Any],
        user_caption: Optional[str] = None,
        language_hint: str = "auto",
    ) -> Dict[str, Any]:
        """Inspect image metadata/quality, attempt OCR, and verify extracted or supplied text."""
        with Image.open(image_path) as img:
            width, height = img.size
            img_format = img.format or file_meta.get("extension", "").lstrip(".").upper()
            color_mode = img.mode
            exif = self._extract_exif(img)

        # Genuine OpenCV visual quality metrics (sharpness & brightness)
        cv_img = cv2.imread(str(image_path))
        visual_metrics: Dict[str, Any] = {"width": width, "height": height, "format": img_format, "color_mode": color_mode}
        if cv_img is not None:
            gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
            visual_metrics["mean_brightness"] = round(float(np.mean(gray)), 2)
            visual_metrics["contrast_std"] = round(float(np.std(gray)), 2)
            visual_metrics["sharpness_laplacian_var"] = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2)

        ocr_result = self._run_ocr(image_path)
        combined_parts = [p.strip() for p in (ocr_result.get("extracted_text"), user_caption) if p and p.strip()]
        combined_text = ". ".join(combined_parts)

        verification: Optional[Dict[str, Any]] = None
        if combined_text:
            verification = verification_service.verify_text(
                input_text=combined_text,
                language_hint=language_hint,
                input_type="image",
                title=f"Image Verification: {file_meta.get('original_filename', 'upload')}",
                metadata={
                    "file": file_meta,
                    "visual_metrics": visual_metrics,
                    "ocr_status": ocr_result["status"],
                },
            )

        return {
            "modality": "image",
            "file_metadata": file_meta,
            "visual_metrics": visual_metrics,
            "exif_metadata": exif,
            "exif_present": bool(exif),
            "ocr": ocr_result,
            "user_caption": user_caption,
            "verification": verification,
            "authenticity_disclaimer": (
                "Image metadata and OCR text verification assess textual claims and file metadata only. "
                "TruthLens does NOT claim proof of photographic authenticity or deepfake absence without a separately validated forensic system."
            ),
        }


image_analysis_service = ImageAnalysisService()
