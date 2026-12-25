"""
Chyron / Ticker Cropping Module for NarrativeFlux
Isolates and crops the lower-third on-screen news ticker bar from video frames.
"""

from pathlib import Path
from PIL import Image

def crop_chyrons(frame_dir: Path, output_crop_dir: Path, crop_top_ratio: float = 0.72, crop_bottom_ratio: float = 0.96) -> int:
    """
    Crops the lower-third news ticker / chyron area from all frames in frame_dir.
    Saves cropped images to output_crop_dir/crop_%04d.jpg.
    Returns the number of crops created.
    """
    output_crop_dir.mkdir(parents=True, exist_ok=True)
    
    frame_files = sorted(list(frame_dir.glob("frame_*.jpg")))
    existing_crops = list(output_crop_dir.glob("crop_*.jpg"))
    if len(existing_crops) >= len(frame_files) and len(existing_crops) > 0:
        return len(existing_crops)
        
    count = 0
    for frame_path in frame_files:
        try:
            with Image.open(frame_path) as img:
                w, h = img.size
                # Bounding box: left, top, right, bottom
                box = (
                    int(0.02 * w),
                    int(crop_top_ratio * h),
                    int(0.98 * w),
                    int(crop_bottom_ratio * h)
                )
                cropped = img.crop(box)
                
                crop_filename = frame_path.name.replace("frame_", "crop_")
                out_path = output_crop_dir / crop_filename
                cropped.save(out_path, quality=90)
                count += 1
        except Exception as e:
            print(f"Error cropping frame {frame_path}: {e}")
            
    return count
