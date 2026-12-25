"""
Visual Shot-Type Classification & On-Screen Airtime Tracker
Classifies sampled broadcast frames into:
- close_up (anchor / single speaker)
- wide_shot (field view / studio wide / graphics)
- reaction_shot (reporter / bystander reaction)
Tracks on-screen airtime duration and entity presence per channel per story.
"""

import os
import csv
import json
import cv2
from pathlib import Path
from typing import Dict, Any, List
import numpy as np

def classify_frame_shot_type(image_path: Path) -> Dict[str, Any]:
    """
    Classifies a frame into close_up, wide_shot, or reaction_shot using skin-region segmentation and edge density.
    """
    img = cv2.imread(str(image_path))
    if img is None:
        return {"shot_type": "wide_shot", "num_faces": 0, "face_area_ratio": 0.0}
        
    h, w = img.shape[:2]
    
    # 1. Convert to HSV for skin-tone detection
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    lower_skin = np.array([0, 20, 70], dtype=np.uint8)
    upper_skin = np.array([25, 255, 255], dtype=np.uint8)
    skin_mask = cv2.inRange(hsv, lower_skin, upper_skin)
    
    # 2. Find central facial/body contours
    contours, _ = cv2.findContours(skin_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    # Filter contours in upper 70% of the image (face/torso region, excluding lower third chyron)
    valid_face_areas = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area > (h * w * 0.01): # Min 1% of screen
            x, y, cw, ch_box = cv2.boundingRect(cnt)
            aspect = ch_box / float(cw) if cw > 0 else 0
            if y < (h * 0.7) and (0.6 < aspect < 2.5):
                valid_face_areas.append(area)
                
    total_face_ratio = sum(valid_face_areas) / (h * w) if valid_face_areas else 0.0
    num_entities = len(valid_face_areas)
    
    # 3. Determine Shot Type
    if total_face_ratio > 0.07 or (valid_face_areas and max(valid_face_areas) / (h * w) > 0.05):
        shot_type = "close_up"
    elif num_entities > 1 or (0.015 <= total_face_ratio <= 0.07):
        shot_type = "reaction_shot"
    else:
        shot_type = "wide_shot"
        
    return {
        "shot_type": shot_type,
        "num_faces": num_entities,
        "face_area_ratio": round(float(total_face_ratio), 4)
    }

def track_visual_airtime(frames_dir: Path, manifest_path: Path, output_json_path: Path) -> Dict[str, Any]:
    """
    Processes all clips in frames_dir and produces per-channel, per-story airtime statistics.
    """
    output_json_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(manifest_path, "r", encoding="utf-8") as f:
        clips = list(csv.DictReader(f))
        
    results = {}
    channel_totals = {}
    
    for c in clips:
        clip_id = c["clip_id"]
        channel = c["channel"]
        event = c["event"]
        duration = float(c["duration"])
        
        clip_frames_dir = frames_dir / clip_id
        if not clip_frames_dir.exists():
            continue
            
        frame_files = sorted(list(clip_frames_dir.glob("*.jpg")))
        total_frames = len(frame_files)
        if total_frames == 0:
            continue
            
        counts = {"close_up": 0, "wide_shot": 0, "reaction_shot": 0}
        total_faces = 0
        
        for f in frame_files:
            res = classify_frame_shot_type(f)
            st = res["shot_type"]
            counts[st] = counts.get(st, 0) + 1
            total_faces += res["num_faces"]
            
        frame_interval_sec = duration / total_frames if total_frames > 0 else 10.0
        
        close_up_sec = round(counts["close_up"] * frame_interval_sec, 2)
        wide_sec = round(counts["wide_shot"] * frame_interval_sec, 2)
        reaction_sec = round(counts["reaction_shot"] * frame_interval_sec, 2)
        
        results[clip_id] = {
            "clip_id": clip_id,
            "channel": channel,
            "event": event,
            "language": c["language"],
            "total_duration_sec": duration,
            "total_frames_sampled": total_frames,
            "shot_type_counts": counts,
            "airtime_breakdown_sec": {
                "close_up": close_up_sec,
                "wide_shot": wide_sec,
                "reaction_shot": reaction_sec
            },
            "shot_type_percentages": {
                "close_up": round((counts["close_up"] / total_frames) * 100, 1),
                "wide_shot": round((counts["wide_shot"] / total_frames) * 100, 1),
                "reaction_shot": round((counts["reaction_shot"] / total_frames) * 100, 1)
            },
            "total_face_detections": total_faces
        }
        
        # Accumulate per channel
        if channel not in channel_totals:
            channel_totals[channel] = {"close_up_sec": 0.0, "wide_sec": 0.0, "reaction_sec": 0.0, "total_sec": 0.0}
        channel_totals[channel]["close_up_sec"] += close_up_sec
        channel_totals[channel]["wide_sec"] += wide_sec
        channel_totals[channel]["reaction_sec"] += reaction_sec
        channel_totals[channel]["total_sec"] += duration
        
    summary_output = {
        "total_clips_analyzed": len(results),
        "channel_aggregates": {
            ch: {
                "total_airtime_sec": round(stats["total_sec"], 2),
                "close_up_percentage": round((stats["close_up_sec"] / stats["total_sec"]) * 100, 1) if stats["total_sec"] > 0 else 0,
                "wide_percentage": round((stats["wide_sec"] / stats["total_sec"]) * 100, 1) if stats["total_sec"] > 0 else 0,
                "reaction_percentage": round((stats["reaction_sec"] / stats["total_sec"]) * 100, 1) if stats["total_sec"] > 0 else 0
            }
            for ch, stats in channel_totals.items()
        },
        "clip_details": results
    }
    
    with open(output_json_path, "w", encoding="utf-8") as f:
        json.dump(summary_output, f, ensure_ascii=False, indent=2)
        
    print(f"[Visual Tracker] Processed {len(results)} clips -> {output_json_path.name}")
    return summary_output
