"""
NarrativeFlux Model Training Package (Phase 4)
Provides parameter-efficient fine-tuning (LoRA / Adapters) and k-fold cross-validation
for:
1. Multilingual Framing & Actor Attribution Classifier
2. Multilingual Claim Verification NLI Model
3. Cross-Lingual Sentence Embedder with Contrastive Objective
"""

from .train_framing_classifier import train_framing_classifier
from .train_claim_verifier import train_claim_verifier
from .train_sentence_embedder import train_sentence_embedder
from .eval_metrics import evaluate_classification, evaluate_retrieval
from .pipeline import run_phase4_pipeline

__all__ = [
    "train_framing_classifier",
    "train_claim_verifier",
    "train_sentence_embedder",
    "evaluate_classification",
    "evaluate_retrieval",
    "run_phase4_pipeline"
]
