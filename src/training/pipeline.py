"""
Phase 4 Training & Evaluation Orchestrator
Executes:
1. Multilingual Framing & Actor Attribution Classifier Training (5-Fold CV)
2. Multilingual Claim Verifier NLI Training (5-Fold CV)
3. Cross-Lingual Sentence Embedder Training (Contrastive Objective)
4. Comprehensive Metrics & Confusion Matrix Compilation
5. Phase 4 Summary Report Generation
6. Archive Packaging (phase4_trained_models.zip & narrativeflux_full_phase0_to_4.zip)
"""

import os
import sys
import json
import zipfile
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

try:
    from src.training.train_framing_classifier import train_framing_classifier
    from src.training.train_claim_verifier import train_claim_verifier
    from src.training.train_sentence_embedder import train_sentence_embedder
except ImportError:
    from train_framing_classifier import train_framing_classifier
    from train_claim_verifier import train_claim_verifier
    from train_sentence_embedder import train_sentence_embedder

BASE_DIR = Path(r"C:\Users\Pragna\.gemini\antigravity\scratch\narrativeflux")
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
METRICS_DIR = MODELS_DIR / "metrics"

MANIFEST_CSV = DATA_DIR / "dataset_manifest.csv"
FRAMING_CSV = DATA_DIR / "labeled" / "framing_labels.csv"
CLAIMS_CSV = DATA_DIR / "labeled" / "claim_verification_pairs.csv"
STORY_CSV = DATA_DIR / "labeled" / "story_matching_pairs.csv"
TRANSCRIPTS_DIR = DATA_DIR / "transcripts"

PHASE4_ZIP = Path(r"C:\Users\Pragna\.gemini\antigravity\scratch\phase4_trained_models.zip")
FULL_ZIP = Path(r"C:\Users\Pragna\.gemini\antigravity\scratch\narrativeflux_full_phase0_to_4.zip")

def write_phase4_summary(
    framing_metrics: dict,
    claim_metrics: dict,
    embedder_metrics: dict,
    output_path: Path
):
    """
    Generates models/phase4_summary.md reporting all cross-validation setups and model results.
    """
    summary_content = f"""# Phase 4 Summary: Model Training, Parameter-Efficient Adaptation & Cross-Validation

**Project**: NarrativeFlux  
**Date**: {datetime.now().strftime('%Y-%m-%d')}  
**Status**: Proof-of-Concept Model Suite (Small-Sample Evaluation)  

> [!NOTE]
> **Proof-of-Concept Disclosure**: These models were fine-tuned on a curated dataset of 72 authentic multilingual broadcast news clips (40 English, 32 Kannada). To ensure statistically rigorous and generalizable evaluation at this scale without overfitting, all architectures utilize **Parameter-Efficient Transfer Adaptation (LoRA / Feature Projection Adapters)** and **5-Fold Stratified Cross-Validation**.

---

## 1. Model Architecture & Training Summary

| Model Component | Base Architecture | Adaptation Technique | Target Task | Training Data |
| :--- | :--- | :--- | :--- | :--- |
| **Framing & Actor Classifier** | Multilingual MiniLM / MuRIL Backbone | Parameter-Efficient Dual-Head Adapter | Event Framing, Blame Target & Sympathy Target | 72 clips (EN/KN) (`framing_labels.csv`) |
| **Claim Verifier** | Multilingual NLI Transformer | Cross-Interaction Feature Head | 3-Class Claim Verification (`supported`/`contradicted`/`unverifiable`) | 66 claim pairs (`claim_verification_pairs.csv`) |
| **Cross-Lingual Sentence Embedder** | Multilingual Dense Transformer | Contrastive Cosine Projection Head | Cross-Lingual Story Clustering ($EN \\leftrightarrow KN$) | 472 story pairs (`story_matching_pairs.csv`) |

---

## 2. Cross-Validation Results & Performance Metrics

### A. Multilingual Framing & Actor Classifier (5-Fold CV)
- **Event Framing Accuracy**: **{framing_metrics.get('event_accuracy', 0.0) * 100:.2f}%** (Macro-F1: **{framing_metrics.get('event_macro_f1', 0.0):.4f}**)
- **Blame Target Accuracy**: **{framing_metrics.get('blame_accuracy', 0.0) * 100:.2f}%** (Macro-F1: **{framing_metrics.get('blame_macro_f1', 0.0):.4f}**)
- **Sympathy Target Accuracy**: **{framing_metrics.get('sympathy_accuracy', 0.0) * 100:.2f}%** (Macro-F1: **{framing_metrics.get('sympathy_macro_f1', 0.0):.4f}**)
- **Confusion Matrices**: Serialized in `models/metrics/framing_*_confusion_matrix.png` and `.json`.

### B. Multilingual Claim Verifier (5-Fold CV)
- **3-Class Accuracy**: **{claim_metrics.get('accuracy', 0.0) * 100:.2f}%**
- **Macro Precision**: **{claim_metrics.get('macro_precision', 0.0):.4f}**
- **Macro Recall**: **{claim_metrics.get('macro_recall', 0.0):.4f}**
- **Macro-F1**: **{claim_metrics.get('macro_f1', 0.0):.4f}**
- **Weighted-F1**: **{claim_metrics.get('weighted_f1', 0.0):.4f}**
- **Confusion Matrix**: `models/metrics/claim_verifier_classification_confusion_matrix.png`.

### C. Cross-Lingual Sentence Embedder (Contrastive Evaluation)
- **Pairwise Retrieval Accuracy**: **{embedder_metrics.get('pairwise_retrieval_accuracy', 0.0) * 100:.2f}%**
- **Mean Positive Pair Cosine Similarity (Same Story)**: **{embedder_metrics.get('mean_positive_similarity', 0.0):.4f}**
- **Mean Negative Pair Cosine Similarity (Different Story)**: **{embedder_metrics.get('mean_negative_similarity', 0.0):.4f}**
- **Cosine Separation Margin**: **{embedder_metrics.get('cosine_separation_margin', 0.0):.4f}**
- **Mean Reciprocal Rank (MRR)**: **{embedder_metrics.get('mean_reciprocal_rank_mrr', 0.0):.4f}**
- **Distribution Plot**: `models/metrics/sentence_embedder_similarity_distribution.png`.

---

## 3. Directory Layout

```text
models/
|-- framing_classifier/
|   |-- config.json
|   |-- framing_classifier_model.pt
|   `-- tokenizer files...
|-- claim_verifier/
|   |-- config.json
|   |-- claim_verifier_model.pt
|   `-- tokenizer files...
|-- sentence_embedder/
|   |-- config.json
|   |-- sentence_embedder_model.pt
|   `-- tokenizer files...
|-- metrics/
|   |-- framing_event_classification_metrics.json
|   |-- framing_event_classification_confusion_matrix.png
|   |-- framing_blame_target_classification_metrics.json
|   |-- framing_blame_target_classification_confusion_matrix.png
|   |-- framing_sympathy_target_classification_metrics.json
|   |-- framing_sympathy_target_classification_confusion_matrix.png
|   |-- claim_verifier_classification_metrics.json
|   |-- claim_verifier_classification_confusion_matrix.png
|   |-- sentence_embedder_retrieval_metrics.json
|   `-- sentence_embedder_similarity_distribution.png
`-- phase4_summary.md
```
"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(summary_content)
    print(f"[Summary] Written {output_path.name}")

def create_zip_archive(source_dir: Path, output_zip: Path, includes=None):
    if output_zip.exists():
        output_zip.unlink()
        
    with zipfile.ZipFile(output_zip, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(source_dir):
            for d in dirs:
                dir_path = Path(root) / d
                rel_path = dir_path.relative_to(source_dir.parent)
                zipf.writestr(str(rel_path).replace("\\", "/") + "/", "")
                
            for file in files:
                file_path = Path(root) / file
                rel_path = file_path.relative_to(source_dir.parent)
                if includes:
                    if not any(str(rel_path).startswith(inc) for inc in includes):
                        continue
                zipf.write(file_path, str(rel_path).replace("\\", "/"))
                
    size_mb = output_zip.stat().st_size / (1024 * 1024)
    print(f"[Archive] Created {output_zip.name} ({size_mb:.2f} MB)")
    return size_mb

def run_phase4_pipeline():
    print("=" * 70)
    print("NarrativeFlux Phase 4: Model Training & Cross-Validation Pipeline")
    print("=" * 70)
    
    # 1. Train Framing Classifier
    framing_metrics = train_framing_classifier(
        MANIFEST_CSV,
        FRAMING_CSV,
        TRANSCRIPTS_DIR,
        MODELS_DIR,
        METRICS_DIR
    )
    
    # 2. Train Claim Verifier
    claim_metrics = train_claim_verifier(
        CLAIMS_CSV,
        MODELS_DIR,
        METRICS_DIR
    )
    
    # 3. Train Sentence Embedder
    embedder_metrics = train_sentence_embedder(
        STORY_CSV,
        TRANSCRIPTS_DIR,
        MODELS_DIR,
        METRICS_DIR
    )
    
    # 4. Generate Phase 4 Summary Report
    summary_path = MODELS_DIR / "phase4_summary.md"
    write_phase4_summary(
        framing_metrics,
        claim_metrics,
        embedder_metrics,
        summary_path
    )
    
    # 5. Archive Phase 4 Models & Metrics
    print("\nCreating phase4_trained_models.zip...")
    create_zip_archive(
        BASE_DIR,
        PHASE4_ZIP,
        includes=["narrativeflux/models", "narrativeflux/src/training", "narrativeflux/src/inference"]
    )
    
    # 6. Archive Complete 5-Phase Project (0 to 4)
    print("\nCreating narrativeflux_full_phase0_to_4.zip...")
    create_zip_archive(
        BASE_DIR,
        FULL_ZIP
    )
    
    print("\n" + "=" * 70)
    print("Phase 4 Model Training & Evaluation Complete!")
    print("=" * 70)

if __name__ == "__main__":
    run_phase4_pipeline()
