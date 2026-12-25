"""
Framing Classifier Inference Wrapper
Loads trained model checkpoint from models/framing_classifier/
and predicts framing category, blame target, and sympathy target on raw text.
"""

import json
import torch
import torch.nn as nn
from pathlib import Path
from typing import Dict, Any, List
from transformers import AutoTokenizer, AutoModel

class FramingAdapterHead(nn.Module):
    def __init__(self, embed_dim: int, num_events: int, num_blame: int, num_sympathy: int, hidden_dim: int = 256):
        super().__init__()
        self.dropout = nn.Dropout(0.2)
        self.adapter = nn.Sequential(
            nn.Linear(embed_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1)
        )
        self.event_head = nn.Linear(hidden_dim, num_events)
        self.blame_head = nn.Linear(hidden_dim, num_blame)
        self.sympathy_head = nn.Linear(hidden_dim, num_sympathy)
        
    def forward(self, features):
        feat = self.adapter(self.dropout(features))
        return self.event_head(feat), self.blame_head(feat), self.sympathy_head(feat)

class FramingClassifierInfer:
    def __init__(self, model_dir: Path):
        self.model_dir = Path(model_dir)
        config_path = self.model_dir / "config.json"
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = json.load(f)
            
        self.backbone_name = self.config["backbone"]
        self.event_classes = self.config["event_classes"]
        self.blame_classes = self.config["blame_classes"]
        self.sympathy_classes = self.config["sympathy_classes"]
        
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_dir)
        self.backbone = AutoModel.from_pretrained(self.backbone_name)
        embed_dim = self.backbone.config.hidden_size
        
        self.head = FramingAdapterHead(
            embed_dim,
            len(self.event_classes),
            len(self.blame_classes),
            len(self.sympathy_classes)
        )
        
        ckpt = torch.load(self.model_dir / "framing_classifier_model.pt", map_location="cpu")
        self.head.load_state_dict(ckpt["head_state_dict"])
        self.backbone.eval()
        self.head.eval()
        
    def predict(self, text: str) -> Dict[str, Any]:
        enc = self.tokenizer(text, padding=True, truncation=True, max_length=256, return_tensors="pt")
        with torch.no_grad():
            outputs = self.backbone(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"])
            token_embeddings = outputs.last_hidden_state
            mask_exp = enc["attention_mask"].unsqueeze(-1).expand(token_embeddings.size()).float()
            pooled = torch.sum(token_embeddings * mask_exp, 1) / torch.clamp(mask_exp.sum(1), min=1e-9)
            
            out_ev, out_bl, out_sy = self.head(pooled)
            prob_ev = torch.softmax(out_ev, dim=-1)[0]
            prob_bl = torch.softmax(out_bl, dim=-1)[0]
            prob_sy = torch.softmax(out_sy, dim=-1)[0]
            
            ev_idx = int(prob_ev.argmax().item())
            bl_idx = int(prob_bl.argmax().item())
            sy_idx = int(prob_sy.argmax().item())
            
            return {
                "input_text": text[:200] + ("..." if len(text) > 200 else ""),
                "predicted_framing_event": self.event_classes[ev_idx],
                "event_confidence": round(float(prob_ev[ev_idx].item()), 4),
                "predicted_blame_target": self.blame_classes[bl_idx],
                "blame_confidence": round(float(prob_bl[bl_idx].item()), 4),
                "predicted_sympathy_target": self.sympathy_classes[sy_idx],
                "sympathy_confidence": round(float(prob_sy[sy_idx].item()), 4)
            }
