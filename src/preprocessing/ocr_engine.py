"""
OCR Engine Module for NarrativeFlux
Performs Optical Character Recognition on cropped chyron/ticker regions.
Captures on-screen breaking news tickers and headlines across English and Kannada.
Thread-safe for parallel execution.
"""

import json
import threading
from pathlib import Path

_ocr_readers = {}
_ocr_lock = threading.Lock()

def get_ocr_reader(lang: str = "en"):
    global _ocr_readers
    lang_key = "kn" if lang.lower() in ["kn", "kannada"] else "en"
    with _ocr_lock:
        if lang_key not in _ocr_readers:
            try:
                import easyocr
                if lang_key == "kn":
                    _ocr_readers[lang_key] = easyocr.Reader(["kn", "en"], gpu=False, verbose=False)
                else:
                    _ocr_readers[lang_key] = easyocr.Reader(["en"], gpu=False, verbose=False)
            except Exception as e:
                print(f"Warning initializing EasyOCR for {lang_key}: {e}")
                _ocr_readers[lang_key] = None
        return _ocr_readers[lang_key]

def extract_chyron_text(
    crop_dir: Path,
    output_json_path: Path,
    language: str = "en",
    frame_interval_sec: float = 10.0,
    max_samples: int = 10
) -> bool:
    """
    Extracts text from cropped chyron images in crop_dir and writes structured JSON to output_json_path.
    Samples up to max_samples evenly spaced frames across the video for fast, comprehensive ticker coverage.
    """
    if output_json_path.exists() and output_json_path.stat().st_size > 100:
        return True

    output_json_path.parent.mkdir(parents=True, exist_ok=True)
    
    crop_files = sorted(list(crop_dir.glob("crop_*.jpg")))
    lang_code = "kn" if language.lower() in ["kn", "kannada"] else "en"
    
    ticker_entries = []
    seen_texts = set()
    all_extracted_lines = []
    
    reader = get_ocr_reader(lang_code)
    
    # Sample up to max_samples frames evenly
    if len(crop_files) > max_samples:
        step = len(crop_files) / float(max_samples)
        sampled_indices = [int(i * step) for i in range(max_samples)]
        selected_crops = [(i, crop_files[i]) for i in sampled_indices if i < len(crop_files)]
    else:
        selected_crops = list(enumerate(crop_files))
    
    for idx, crop_file in selected_crops:
        timestamp_sec = round((idx + 1) * frame_interval_sec, 2)
        frame_text_parts = []
        confidences = []
        
        if reader is not None:
            try:
                with _ocr_lock:
                    results = reader.readtext(str(crop_file))
                for bbox, text, conf in results:
                    clean_txt = text.strip()
                    if len(clean_txt) > 2 and conf > 0.3:
                        frame_text_parts.append(clean_txt)
                        confidences.append(round(float(conf), 2))
            except Exception as e:
                pass
                
        joined_text = " | ".join(frame_text_parts)
        avg_conf = round(sum(confidences) / max(1, len(confidences)), 2) if confidences else 0.0
        
        if joined_text and joined_text not in seen_texts:
            seen_texts.add(joined_text)
            all_extracted_lines.append(joined_text)
            ticker_entries.append({
                "crop_id": crop_file.stem,
                "timestamp_sec": timestamp_sec,
                "text": joined_text,
                "confidence": avg_conf
            })
            
    ocr_result = {
        "clip_id": output_json_path.stem,
        "language": lang_code,
        "total_ticker_frames": len(crop_files),
        "total_sampled_frames": len(selected_crops),
        "total_detected_entries": len(ticker_entries),
        "full_chyron_text": " \n".join(all_extracted_lines),
        "ticker_timeline": ticker_entries
    }
    
    with open(output_json_path, "w", encoding="utf-8") as f:
        json.dump(ocr_result, f, ensure_ascii=False, indent=2)
        
    return True
