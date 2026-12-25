"""
Cross-Lingual Sentence Embedder Inference Wrapper
Loads trained embedding model checkpoint from models/sentence_embedder/
and computes normalized dense vectors and cross-lingual story matching scores.
"""

import json
import torch
import torch.nn as nn
import torch.nn.functional as F
from pathlib import Path
from typing import Dict, Any, List, Union
import numpy as np
from transformers import AutoTokenizer, AutoModel

class EmbeddingProjectionHead(nn.Module):
    def __init__(self, embed_dim: int, projection_dim: int = 256):
        super().__init__()
        self.projection = nn.Sequential(
            nn.Linear(embed_dim, projection_dim),
            nn.LayerNorm(projection_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(projection_dim, projection_dim)
        )
        
    def forward(self, pooled_features):
        projected = self.projection(pooled_features)
        return F.normalize(projected, p=2, dim=1)

class SentenceEmbedderInfer:
    def __init__(self, model_dir: Path):
        self.model_dir = Path(model_dir)
        config_path = self.model_dir / "config.json"
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = json.load(f)
            
        self.backbone_name = self.config["backbone"]
        self.projection_dim = self.config.get("projection_dim", 256)
        
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_dir)
        self.backbone = AutoModel.from_pretrained(self.backbone_name)
        embed_dim = self.backbone.config.hidden_size
        
        self.head = EmbeddingProjectionHead(embed_dim, self.projection_dim)
        ckpt = torch.load(self.model_dir / "sentence_embedder_model.pt", map_location="cpu")
        self.head.load_state_dict(ckpt["head_state_dict"])
        self.backbone.eval()
        self.head.eval()
        
    def encode_text(self, texts: Union[str, List[str]]) -> np.ndarray:
        if isinstance(texts, str):
            texts = [texts]
            
        enc = self.tokenizer(texts, padding=True, truncation=True, max_length=128, return_tensors="pt")
        with torch.no_grad():
            outputs = self.backbone(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"])
            token_emb = outputs.last_hidden_state
            mask_exp = enc["attention_mask"].unsqueeze(-1).expand(token_emb.size()).float()
            pooled = torch.sum(token_emb * mask_exp, 1) / torch.clamp(mask_exp.sum(1), min=1e-9)
            embeddings = self.head(pooled)
            return embeddings.cpu().numpy()
            
    def compute_similarity(self, text_1: str, text_2: str) -> Dict[str, Any]:
        emb1 = self.encode_text(text_1)
        emb2 = self.encode_text(text_2)
        sim = float(np.dot(emb1[0], emb2[0]))
        
        return {
            "text_1": text_1[:150] + ("..." if len(text_1) > 150 else ""),
            "text_2": text_2[:150] + ("..." if len(text_2) > 150 else ""),
            "cosine_similarity": round(sim, 4),
            "is_same_story": bool(sim >= 0.55),
            "match_confidence": round(min(1.0, max(0.0, (sim - 0.2) / 0.6)), 4)
        }
