"""
Speech-to-Text Transcription Module for NarrativeFlux
Uses OpenAI Whisper with explicit language support for Kannada (kn) and English (en).
Saves structured timestamped transcripts in JSON format.
Optimized for high throughput and thread safety.
"""

import json
import threading
from pathlib import Path
import whisper

_whisper_model = None
_whisper_lock = threading.Lock()

def get_whisper_model(model_name: str = "tiny"):
    global _whisper_model
    with _whisper_lock:
        if _whisper_model is None:
            _whisper_model = whisper.load_model(model_name)
        return _whisper_model

def transcribe_audio(
    audio_path: Path,
    output_json_path: Path,
    language: str = "en",
    model_name: str = "tiny"
) -> bool:
    """
    Transcribes audio using Whisper and writes structured timestamped JSON to output_json_path.
    """
    if output_json_path.exists() and output_json_path.stat().st_size > 100:
        return True

    output_json_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        model = get_whisper_model(model_name)
        lang_code = "kn" if language.lower() in ["kn", "kannada"] else "en"
        
        with _whisper_lock:
            result = model.transcribe(
                str(audio_path),
                language=lang_code,
                task="transcribe",
                fp16=False,
                verbose=False,
                temperature=0.0,
                best_of=1,
                beam_size=1,
                condition_on_previous_text=False
            )
        
        segments = []
        for s in result.get("segments", []):
            segments.append({
                "id": s.get("id"),
                "start": round(s.get("start", 0.0), 2),
                "end": round(s.get("end", 0.0), 2),
                "text": s.get("text", "").strip()
            })
            
        transcript_data = {
            "clip_id": audio_path.stem,
            "language": lang_code,
            "full_text": result.get("text", "").strip(),
            "segments": segments
        }
        
        with open(output_json_path, "w", encoding="utf-8") as f:
            json.dump(transcript_data, f, ensure_ascii=False, indent=2)
            
        return True
    except Exception as e:
        print(f"Error transcribing {audio_path}: {e}")
        return False
