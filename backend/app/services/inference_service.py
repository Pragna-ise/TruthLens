"""
TruthLens 2.0 Genuine ML Inference Service
------------------------------------------
Loads verified local PyTorch adapter heads on top of the shared multilingual
transformer backbone (`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`).

CRITICAL INTEGRITY POLICY:
- Never returns fabricated fallback verdicts, fixed confidence scores, or fake
  similarity numbers when a model is unavailable.
- Returns explicit structured `model_unavailable` status and logs errors safely.
- Exposes real-time per-model health telemetry for `/health` and `/api/v1/system/models`.
"""

from __future__ import annotations

import json
import logging
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import numpy as np

logger = logging.getLogger("truthlens.inference")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


class ModelLoadStatus:
    """Tracks genuine load state for an individual model component."""

    def __init__(self, name: str, checkpoint_path: Path):
        self.name = name
        self.checkpoint_path = str(checkpoint_path)
        self.available: bool = False
        self.status: str = "not_initialized"  # not_initialized | loaded | unavailable | error
        self.backbone: Optional[str] = None
        self.version: str = "2.0.0"
        self.loaded_at: Optional[str] = None
        self.error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "available": self.available,
            "status": self.status,
            "backbone": self.backbone,
            "version": self.version,
            "loaded_at": self.loaded_at,
            "error": self.error,
        }


class InferenceService:
    """
    Manages genuine PyTorch inference for:
      1. Cross-lingual Sentence Embedder (256-D projection head)
      2. Claim Verification NLI Head (3-class interaction head: supported / contradicted / unverifiable)
      3. Multi-Task Framing Classifier (3 heads: event / blame / sympathy)

    Shares a single MiniLM backbone instance across all three heads to cut RAM and startup time 3x.
    Supports lazy initialization so unit tests or lightweight starts don't block unnecessarily,
    while still loading real weights on first inference or explicit `initialize_models()`.
    """

    def __init__(self, auto_load: bool = False):
        self._lock = threading.Lock()
        self._initialized_attempted = False
        self._torch = None
        self._backbone = None
        self._tokenizer = None
        self._backbone_name: Optional[str] = None

        self._embedder_head = None
        self._claim_head = None
        self._claim_classes: List[str] = []
        self._framing_head = None
        self._framing_config: Dict[str, Any] = {}

        models_dir = PROJECT_ROOT / "models"
        self.statuses: Dict[str, ModelLoadStatus] = {
            "backbone": ModelLoadStatus("paraphrase-multilingual-MiniLM-L12-v2", models_dir),
            "sentence_embedder": ModelLoadStatus(
                "sentence_embedder", models_dir / "sentence_embedder" / "sentence_embedder_model.pt"
            ),
            "claim_verifier": ModelLoadStatus(
                "claim_verifier", models_dir / "claim_verifier" / "claim_verifier_model.pt"
            ),
            "framing_classifier": ModelLoadStatus(
                "framing_classifier", models_dir / "framing_classifier" / "framing_classifier_model.pt"
            ),
        }

        if auto_load:
            self.initialize_models()

    @property
    def is_initialized(self) -> bool:
        return any(
            self.statuses[k].available
            for k in ("sentence_embedder", "claim_verifier", "framing_classifier")
        )

    def _ensure_initialized(self) -> None:
        if not self._initialized_attempted:
            self.initialize_models()

    def initialize_models(self, allow_remote_download: bool = False) -> Dict[str, Any]:
        """Load shared MiniLM backbone and all available local PyTorch heads."""
        with self._lock:
            self._initialized_attempted = True
            models_dir = PROJECT_ROOT / "models"

            import os
            if os.getenv("ENABLE_ML_MODELS", "true").strip().lower() in ("0", "false", "no", "off"):
                for st in self.statuses.values():
                    st.available = False
                    st.status = "disabled"
                    st.error = "Disabled via ENABLE_ML_MODELS=false configuration."
                return self.get_health_report()

            try:
                import torch  # Test torch native DLL load first so OS policy blocks fail fast
                from transformers import AutoModel, AutoTokenizer
                from src.inference.claim_verifier_infer import ClaimInteractionHead
                from src.inference.embedder_infer import EmbeddingProjectionHead
                from src.inference.framing_infer import FramingAdapterHead

                self._torch = torch
            except Exception as exc:
                logger.warning("ML dependencies unavailable: %s", type(exc).__name__)
                for st in self.statuses.values():
                    st.available = False
                    st.status = "unavailable"
                    st.error = f"ML runtime dependency unavailable ({type(exc).__name__})"
                return self.get_health_report()

            # Resolve backbone name & local tokenizer path
            embed_cfg_path = models_dir / "sentence_embedder" / "config.json"
            backbone_name = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
            if embed_cfg_path.exists():
                try:
                    cfg = json.loads(embed_cfg_path.read_text(encoding="utf-8"))
                    backbone_name = cfg.get("backbone", backbone_name)
                except Exception:
                    pass

            self._backbone_name = backbone_name
            tokenizer_dir = models_dir / "sentence_embedder"

            try:
                if (tokenizer_dir / "tokenizer.json").exists():
                    self._tokenizer = AutoTokenizer.from_pretrained(str(tokenizer_dir), local_files_only=True)
                else:
                    self._tokenizer = AutoTokenizer.from_pretrained(
                        backbone_name, local_files_only=not allow_remote_download
                    )

                self._backbone = AutoModel.from_pretrained(
                    backbone_name, local_files_only=not allow_remote_download
                )
                self._backbone.eval()
                now_iso = datetime.now(timezone.utc).isoformat()
                self.statuses["backbone"].available = True
                self.statuses["backbone"].status = "loaded"
                self.statuses["backbone"].backbone = backbone_name
                self.statuses["backbone"].loaded_at = now_iso
                self.statuses["backbone"].error = None
            except Exception as exc:
                logger.error("Failed to load shared transformer backbone: %s", exc)
                self.statuses["backbone"].available = False
                self.statuses["backbone"].status = "error"
                self.statuses["backbone"].backbone = backbone_name
                self.statuses["backbone"].error = (
                    "Transformer backbone weights not found in local HuggingFace cache."
                )
                for key in ("sentence_embedder", "claim_verifier", "framing_classifier"):
                    self.statuses[key].available = False
                    self.statuses[key].status = "unavailable"
                    self.statuses[key].error = "Shared transformer backbone unavailable."
                return self.get_health_report()

            embed_dim = self._backbone.config.hidden_size
            now_iso = datetime.now(timezone.utc).isoformat()

            # 1. Sentence Embedder Head
            try:
                emb_dir = models_dir / "sentence_embedder"
                ckpt_path = emb_dir / "sentence_embedder_model.pt"
                cfg = json.loads((emb_dir / "config.json").read_text(encoding="utf-8"))
                proj_dim = int(cfg.get("projection_dim", 256))
                if not ckpt_path.exists():
                    raise FileNotFoundError("Checkpoint missing")
                head = EmbeddingProjectionHead(embed_dim, proj_dim)
                ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
                head.load_state_dict(ckpt["head_state_dict"])
                head.eval()
                self._embedder_head = head
                st = self.statuses["sentence_embedder"]
                st.available = True
                st.status = "loaded"
                st.backbone = backbone_name
                st.loaded_at = now_iso
                st.error = None
            except Exception as exc:
                logger.error("Sentence embedder load failed: %s", exc)
                st = self.statuses["sentence_embedder"]
                st.available = False
                st.status = "error"
                st.error = f"Sentence embedder unavailable ({type(exc).__name__})"

            # 2. Claim Verifier Head
            try:
                clm_dir = models_dir / "claim_verifier"
                ckpt_path = clm_dir / "claim_verifier_model.pt"
                cfg = json.loads((clm_dir / "config.json").read_text(encoding="utf-8"))
                classes = cfg.get("classes", ["supported", "contradicted", "unverifiable"])
                if not ckpt_path.exists():
                    raise FileNotFoundError("Checkpoint missing")
                head = ClaimInteractionHead(embed_dim, len(classes))
                ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
                head.load_state_dict(ckpt["head_state_dict"])
                head.eval()
                self._claim_head = head
                self._claim_classes = classes
                st = self.statuses["claim_verifier"]
                st.available = True
                st.status = "loaded"
                st.backbone = backbone_name
                st.loaded_at = now_iso
                st.error = None
            except Exception as exc:
                logger.error("Claim verifier load failed: %s", exc)
                st = self.statuses["claim_verifier"]
                st.available = False
                st.status = "error"
                st.error = f"Claim verifier unavailable ({type(exc).__name__})"

            # 3. Framing Classifier Head
            try:
                frm_dir = models_dir / "framing_classifier"
                ckpt_path = frm_dir / "framing_classifier_model.pt"
                cfg = json.loads((frm_dir / "config.json").read_text(encoding="utf-8"))
                if not ckpt_path.exists():
                    raise FileNotFoundError("Checkpoint missing")
                head = FramingAdapterHead(
                    embed_dim,
                    len(cfg["event_classes"]),
                    len(cfg["blame_classes"]),
                    len(cfg["sympathy_classes"]),
                )
                ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
                head.load_state_dict(ckpt["head_state_dict"])
                head.eval()
                self._framing_head = head
                self._framing_config = cfg
                st = self.statuses["framing_classifier"]
                st.available = True
                st.status = "loaded"
                st.backbone = backbone_name
                st.loaded_at = now_iso
                st.error = None
            except Exception as exc:
                logger.error("Framing classifier load failed: %s", exc)
                st = self.statuses["framing_classifier"]
                st.available = False
                st.status = "error"
                st.error = f"Framing classifier unavailable ({type(exc).__name__})"

            return self.get_health_report()

    def get_health_report(self) -> Dict[str, Any]:
        return {
            "initialized": self.is_initialized,
            "backbone": self._backbone_name or "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
            "models": {k: v.to_dict() for k, v in self.statuses.items()},
        }

    def _mean_pool(self, texts: List[str], max_length: int = 160):
        torch = self._torch
        enc = self._tokenizer(
            texts,
            padding=True,
            truncation=True,
            max_length=max_length,
            return_tensors="pt",
        )
        with torch.no_grad():
            out = self._backbone(
                input_ids=enc["input_ids"], attention_mask=enc["attention_mask"]
            )
            token_emb = out.last_hidden_state
            mask_exp = enc["attention_mask"].unsqueeze(-1).expand(token_emb.size()).float()
            return torch.sum(token_emb * mask_exp, 1) / torch.clamp(mask_exp.sum(1), min=1e-9)

    def encode_texts(self, texts: Union[str, List[str]], use_projection: bool = True) -> Optional[np.ndarray]:
        """Return L2-normalized dense multilingual embeddings, or None if unavailable."""
        self._ensure_initialized()
        if not self.statuses["backbone"].available or self._backbone is None:
            return None
        if isinstance(texts, str):
            texts = [texts]
        if not texts:
            return np.zeros((0, 256 if use_projection else 384), dtype=np.float32)

        torch = self._torch
        pooled = self._mean_pool(texts, max_length=160)
        with torch.no_grad():
            if use_projection and self._embedder_head is not None and self.statuses["sentence_embedder"].available:
                vecs = self._embedder_head(pooled)
            else:
                vecs = torch.nn.functional.normalize(pooled, p=2, dim=1)
        return vecs.cpu().numpy().astype(np.float32)

    def compute_similarity(self, text_1: str, text_2: str) -> Dict[str, Any]:
        """Compute genuine cosine similarity between two texts (English/Kannada)."""
        self._ensure_initialized()
        if not self.statuses["backbone"].available:
            return {
                "available": False,
                "status": "model_unavailable",
                "model": "sentence_embedder",
                "reason": self.statuses["sentence_embedder"].error or "Embedder model is not loaded.",
            }
        # Compute both raw MiniLM cosine similarity (general-purpose multilingual)
        # and projected head similarity (domain-adapted) for transparency
        raw_vecs = self.encode_texts([text_1, text_2], use_projection=False)
        proj_vecs = self.encode_texts([text_1, text_2], use_projection=True)
        raw_sim = float(np.dot(raw_vecs[0], raw_vecs[1]))
        proj_sim = float(np.dot(proj_vecs[0], proj_vecs[1]))
        combined = 0.65 * raw_sim + 0.35 * proj_sim
        return {
            "available": True,
            "status": "ok",
            "model": self._backbone_name,
            "cosine_similarity": round(combined, 4),
            "backbone_cosine_similarity": round(raw_sim, 4),
            "projected_cosine_similarity": round(proj_sim, 4),
            "is_same_story": bool(combined >= 0.58),
            "match_confidence": round(min(1.0, max(0.0, (combined - 0.25) / 0.55)), 4),
        }

    def verify_claim(self, claim: str, evidence: str) -> Dict[str, Any]:
        """Run genuine ClaimInteractionHead NLI model; never falls back to fake scores."""
        self._ensure_initialized()
        if not self.statuses["claim_verifier"].available or self._claim_head is None:
            return {
                "available": False,
                "status": "model_unavailable",
                "model": "claim_verifier",
                "reason": self.statuses["claim_verifier"].error or "Claim verifier checkpoint is unavailable.",
            }

        torch = self._torch
        pooled = self._mean_pool([claim, evidence], max_length=160)
        emb_c = pooled[0:1]
        emb_e = pooled[1:2]
        with torch.no_grad():
            logits = self._claim_head(emb_c, emb_e)
            probs = torch.softmax(logits, dim=-1)[0]
            pred_idx = int(probs.argmax().item())
            prob_dict = {
                self._claim_classes[i]: round(float(probs[i].item()), 4)
                for i in range(len(self._claim_classes))
            }
        return {
            "available": True,
            "status": "ok",
            "model": f"ClaimInteractionHead({self._backbone_name})",
            "verdict": self._claim_classes[pred_idx],
            "confidence": round(float(probs[pred_idx].item()), 4),
            "class_probabilities": prob_dict,
            "model_caveat": (
                "Local NLI head was trained on a small 22-unique-claim English broadcast corpus; "
                "used strictly as one signal alongside lexical, entity, and evidence-sufficiency arbitration."
            ),
        }

    def predict_framing(self, text: str) -> Dict[str, Any]:
        """Run genuine 3-head FramingAdapterHead; never returns fabricated defaults."""
        self._ensure_initialized()
        if not self.statuses["framing_classifier"].available or self._framing_head is None:
            return {
                "available": False,
                "status": "model_unavailable",
                "model": "framing_classifier",
                "reason": self.statuses["framing_classifier"].error or "Framing classifier is unavailable.",
            }

        torch = self._torch
        pooled = self._mean_pool([text], max_length=256)
        with torch.no_grad():
            out_ev, out_bl, out_sy = self._framing_head(pooled)
            prob_ev = torch.softmax(out_ev, dim=-1)[0]
            prob_bl = torch.softmax(out_bl, dim=-1)[0]
            prob_sy = torch.softmax(out_sy, dim=-1)[0]
            ev_idx = int(prob_ev.argmax().item())
            bl_idx = int(prob_bl.argmax().item())
            sy_idx = int(prob_sy.argmax().item())

        return {
            "available": True,
            "status": "ok",
            "model": f"FramingAdapterHead({self._backbone_name})",
            "predicted_framing_event": self._framing_config["event_classes"][ev_idx],
            "event_confidence": round(float(prob_ev[ev_idx].item()), 4),
            "predicted_blame_target": self._framing_config["blame_classes"][bl_idx],
            "blame_confidence": round(float(prob_bl[bl_idx].item()), 4),
            "predicted_sympathy_target": self._framing_config["sympathy_classes"][sy_idx],
            "sympathy_confidence": round(float(prob_sy[sy_idx].item()), 4),
        }


# Singleton initialized lazily on first demand or explicit startup hook
inference_service = InferenceService(auto_load=False)
