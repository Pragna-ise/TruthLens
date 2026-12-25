"""
Audio Extractor Module for NarrativeFlux
Extracts 16kHz mono WAV audio streams from raw video files for ASR/Whisper processing.
"""

import subprocess
from pathlib import Path

def extract_audio(video_path: Path, output_audio_path: Path, sample_rate: int = 16000) -> bool:
    """
    Extracts audio from video_path to output_audio_path as 16kHz mono PCM WAV.
    """
    if output_audio_path.exists() and output_audio_path.stat().st_size > 1000:
        return True

    output_audio_path.parent.mkdir(parents=True, exist_ok=True)
    
    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", str(sample_rate),
        "-ac", "1",
        str(output_audio_path)
    ]
    
    try:
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return res.returncode == 0 and output_audio_path.exists() and output_audio_path.stat().st_size > 1000
    except Exception as e:
        print(f"Error extracting audio from {video_path}: {e}")
        return False
