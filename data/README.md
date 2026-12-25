# Data Directory (`data/`)

This directory houses all raw, intermediate, labeled, and processed data artifacts across the multimodal pipeline.

## Subdirectories & Files
- `raw_video/`: Original video broadcasts separated by channel and language:
  - `channel_en/`: English news channel broadcasts.
  - `channel_kn/`: Kannada news channel broadcasts.
- `extracted/`: Intermediate modalities extracted from raw broadcasts:
  - `audio/`: Extracted audio streams (.wav / .mp3).
  - `frames/`: Keyframes sampled from video segments.
  - `chyron_crops/`: Cropped lower-third news ticker/chyron regions.
- `transcripts/`: Automated and manual speech-to-text transcriptions:
  - `en/`: English transcripts with timestamp alignments.
  - `kn/`: Kannada transcripts with timestamp alignments.
- `ocr_chyron/`: Extracted and cleaned text from chyron ticker crops via OCR.
- `factcheck_ground_truth/`: Curated ground truth data for claim verification:
  - `datagov_stats/`: Official statistics and reports (e.g., data.gov.in) for factual validation.
- `labeled/`: Annotations for framing categories, claim spans, stance, and entity relations.
- `processed/`: Final multimodal feature matrices, tokenized datasets, and train/val/test splits.
- `dataset_manifest.csv`: Master metadata index tracking all video clips (`clip_id`, `channel`, `language`, `event`, `duration`, `source_url`, `date_collected`).
