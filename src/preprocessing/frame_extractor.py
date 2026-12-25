"""
Frame Extractor Module for NarrativeFlux
Extracts keyframes from video files at specified regular time intervals.
"""

import subprocess
from pathlib import Path

def extract_frames(video_path: Path, output_frame_dir: Path, interval_sec: float = 10.0) -> int:
    """
    Extracts frames at regular intervals (every interval_sec seconds).
    Saves to output_frame_dir/frame_%04d.jpg.
    Returns the number of frames extracted.
    """
    output_frame_dir.mkdir(parents=True, exist_ok=True)
    
    existing = list(output_frame_dir.glob("frame_*.jpg"))
    if len(existing) > 0:
        return len(existing)
        
    out_pattern = output_frame_dir / "frame_%04d.jpg"
    
    # ffmpeg fps filter: 1 frame every interval_sec
    fps_val = 1.0 / interval_sec
    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-vf", f"fps={fps_val:.4f},scale=640:-1",
        "-qscale:v", "3",
        str(out_pattern)
    ]
    
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        frames = list(output_frame_dir.glob("frame_*.jpg"))
        return len(frames)
    except Exception as e:
        print(f"Error extracting frames from {video_path}: {e}")
        return 0
