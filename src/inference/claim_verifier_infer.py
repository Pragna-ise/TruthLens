"""
Claim Verifier Inference Wrapper
Loads trained NLI claim verification checkpoint from models/claim_verifier/
and classifies factual assertions as supported, contradicted, or unverifiable.
"""

import json
import torch
import torch.nn as nn
from pathlib import Path
from typing import Dict, Any, List
from transformers import AutoTokenizer, AutoModel

class ClaimInteractionHead(nn.Module):
    def __init__(self, embed_dim: int, num_classes: int = 3, hidden_dim: int = 256):
        super().__init__()
        self.dropout = nn.Dropout(0.2)
        self.classifier = nn.Sequential(
            nn.Linear(embed_dim * 3, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, num_classes)
        )
        
    def forward(self, emb_c, emb_e):
        diff = torch.abs(emb_c - emb_e)
        features = torch.cat([emb_c, emb_e, diff], dim=1)
        return self.classifier(self.dropout(features))

class ClaimVerifierInfer:
    def __init__(self, model_dir: Path):
        self.model_dir = Path(model_dir)
        config_path = self.model_dir / "config.json"
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = json.load(f)
            
        self.backbone_name = self.config["backbone"]
        self.classes = self.config["classes"]
        
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_dir)
        self.backbone = AutoModel.from_pretrained(self.backbone_name)
        embed_dim = self.backbone.config.hidden_size
        
        self.head = ClaimInteractionHead(embed_dim, len(self.classes))
        ckpt = torch.load(self.model_dir / "claim_verifier_model.pt", map_location="cpu")
        self.head.load_state_dict(ckpt["head_state_dict"])
        self.backbone.eval()
        self.head.eval()
        
    def _encode_text(self, text: str) -> torch.Tensor:
        enc = self.tokenizer(text, padding=True, truncation=True, max_length=128, return_tensors="pt")
        with torch.no_grad():
            out = self.backbone(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"])
            token_emb = out.last_hidden_state
            mask_exp = enc["attention_mask"].unsqueeze(-1).expand(token_emb.size()).float()
            return torch.sum(token_emb * mask_exp, 1) / torch.clamp(mask_exp.sum(1), min=1e-9)
            
    def verify(self, claim: str, evidence: str) -> Dict[str, Any]:
        emb_c = self._encode_text(claim)
        emb_e = self._encode_text(evidence)
        
        with torch.no_grad():
            logits = self.head(emb_c, emb_e)
            probs = torch.softmax(logits, dim=-1)[0]
            pred_idx = int(probs.argmax().item())
            
            prob_dict = {
                self.classes[i]: round(float(probs[i].item()), 4)
                for i in range(len(self.classes))
            }
            
            return {
                "claim": claim,
                "evidence_context": evidence[:200] + ("..." if len(evidence) > 200 else ""),
                "verdict": self.classes[pred_idx],
                "confidence": round(float(probs[pred_idx].item()), 4),
                "class_probabilities": prob_dict
            }
