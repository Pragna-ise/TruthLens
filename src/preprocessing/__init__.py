"""
NarrativeFlux Preprocessing Package
Handles multimodal feature extraction:
- Audio extraction (WAV 16kHz)
- Video frame extraction
- News chyron/ticker region cropping
- Speech-to-Text transcription with Whisper
- Multilingual OCR for ticker analysis
"""

from .audio_extractor import extract_audio
from .frame_extractor import extract_frames
from .chyron_cropper import crop_chyrons
from .transcriber import transcribe_audio
from .ocr_engine import extract_chyron_text
from .pipeline import run_preprocessing_pipeline

__all__ = [
    "extract_audio",
    "extract_frames",
    "crop_chyrons",
    "transcribe_audio",
    "extract_chyron_text",
    "run_preprocessing_pipeline"
]
