"""
NarrativeFlux Annotation Package (Phase 3)
Handles:
- Ground-truth fact-check collection (PIB, BOOM, Alt News, Data.gov.in)
- Entman framing annotation (Problem, Cause, Moral, Treatment, Blame, Sympathy)
- Claim verification pair synthesis
- Cross-lingual and multi-channel story matching pair generation
"""

from .factcheck_collector import collect_ground_truth
from .framing_annotator import annotate_framing
from .pair_generator import generate_claim_pairs, generate_story_pairs
from .pipeline import run_phase3_pipeline

__all__ = [
    "collect_ground_truth",
    "annotate_framing",
    "generate_claim_pairs",
    "generate_story_pairs",
    "run_phase3_pipeline"
]
