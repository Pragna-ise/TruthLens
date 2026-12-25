"""
Unified NarrativeFlux Inference Pipeline
Combines FramingClassifier, ClaimVerifier, and SentenceEmbedder into a single interface.
"""

from pathlib import Path
from typing import Dict, Any, List

from .framing_infer import FramingClassifierInfer
from .claim_verifier_infer import ClaimVerifierInfer
from .embedder_infer import SentenceEmbedderInfer

class UnifiedInferencePipeline:
    def __init__(self, models_dir: Path):
        self.models_dir = Path(models_dir)
        self.framing = FramingClassifierInfer(self.models_dir / "framing_classifier")
        self.verifier = ClaimVerifierInfer(self.models_dir / "claim_verifier")
        self.embedder = SentenceEmbedderInfer(self.models_dir / "sentence_embedder")
        
    def analyze_broadcast(self, transcript_text: str, claims: List[str] = None, reference_facts: List[str] = None) -> Dict[str, Any]:
        """
        Runs comprehensive multimodal narrative analysis on a broadcast segment.
        """
        framing_res = self.framing.predict(transcript_text)
        
        verification_res = []
        if claims and reference_facts:
            for c, f in zip(claims, reference_facts):
                v = self.verifier.verify(c, f)
                verification_res.append(v)
                
        return {
            "framing_analysis": framing_res,
            "claim_verifications": verification_res
        }
