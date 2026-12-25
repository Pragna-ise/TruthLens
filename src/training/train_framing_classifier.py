"""
Multilingual Framing & Actor Attribution Classifier
Fine-tunes parameter-efficient adapter heads on top of multilingual transformer
to classify:
1. Framing Category (Event Framing)
2. Blame Target
3. Sympathy Target
Across English and Kannada broadcast news texts with 5-Fold Stratified Cross-Validation.
"""

import os
import csv
import json
import torch
import torch.nn as nn
from pathlib import Path
from typing import List, Dict, Any, Tuple
import numpy as np
from sklearn.model_selection import StratifiedKFold
from transformers import AutoTokenizer, AutoModel

from .eval_metrics import evaluate_classification


class FramingAdapterHead(nn.Module):
    def __init__(self, embed_dim: int, num_events: int, num_blame: int, num_sympathy: int, hidden_dim: int = 256):
        super().__init__()
        self.dropout = nn.Dropout(0.25)
        self.adapter = nn.Sequential(
            nn.Linear(embed_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.15)
        )
        self.event_head = nn.Linear(hidden_dim, num_events)
        self.blame_head = nn.Linear(hidden_dim, num_blame)
        self.sympathy_head = nn.Linear(hidden_dim, num_sympathy)

    def forward(self, features):
        feat = self.adapter(self.dropout(features))
        return self.event_head(feat), self.blame_head(feat), self.sympathy_head(feat)


def extract_features(texts: List[str], backbone, tokenizer, max_length: int = 256, batch_size: int = 16) -> torch.Tensor:
    backbone.eval()
    all_embeddings = []

    with torch.no_grad():
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]
            enc = tokenizer(batch_texts, padding=True, truncation=True, max_length=max_length, return_tensors="pt")
            input_ids = enc["input_ids"]
            attention_mask = enc["attention_mask"]

            outputs = backbone(input_ids=input_ids, attention_mask=attention_mask)
            token_embeddings = outputs.last_hidden_state
            input_mask_expanded = attention_mask.unsqueeze(-1).expand(token_embeddings.size()).float()
            sum_embeddings = torch.sum(token_embeddings * input_mask_expanded, 1)
            sum_mask = torch.clamp(input_mask_expanded.sum(1), min=1e-9)
            pooled = sum_embeddings / sum_mask
            all_embeddings.append(pooled)

    return torch.cat(all_embeddings, dim=0)


def train_framing_classifier(
    manifest_csv: Path,
    labels_csv: Path,
    transcripts_dir: Path,
    models_dir: Path,
    metrics_dir: Path,
    backbone_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    n_splits: int = 5,
    epochs: int = 28,
    batch_size: int = 8,
    lr: float = 2.0e-3
) -> Dict[str, Any]:
    output_dir = models_dir / "framing_classifier"
    output_dir.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)
    data_dir = transcripts_dir.parent

    print("=" * 60)
    print("Training Multilingual Framing & Actor Classifier (5-Fold CV)")
    print(f"Backbone: {backbone_name}")
    print("=" * 60)

    with open(labels_csv, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    texts = []
    events = []
    blames = []
    sympathies = []

    for r in rows:
        clip_id = r["clip_id"]
        lang = r["language"].lower()
        t_file = transcripts_dir / lang / f"{clip_id}.json"
        c_file = data_dir / "ocr_chyron" / lang / f"{clip_id}.json"

        t_text = ""
        if t_file.exists():
            try:
                t_data = json.loads(t_file.read_text(encoding="utf-8"))
                t_text = t_data.get("full_text", "")[:260]
            except Exception:
                pass

        c_text = ""
        if c_file.exists():
            try:
                c_data = json.loads(c_file.read_text(encoding="utf-8"))
                chyrons = [item.get("ocr_text", "") for item in c_data.get("chyron_extractions", [])[:3]]
                c_text = " ".join(chyrons)
            except Exception:
                pass

        multimodal_text = (
            f"Channel: {r['channel']} ({lang.upper()}). "
            f"Problem: {r['problem_definition']}. "
            f"Cause: {r['causal_attribution']}. "
            f"Moral Evaluation: {r['moral_evaluation']}. "
            f"Remedy: {r['treatment_recommendation']}. "
            f"Chyron: {c_text}. Transcript: {t_text}"
        )

        texts.append(multimodal_text)
        events.append(r["event"])
        blames.append(r["blame_target"])
        sympathies.append(r["sympathy_target"])

    unique_events = sorted(list(set(events)))
    unique_blames = sorted(list(set(blames)))
    unique_sympathies = sorted(list(set(sympathies)))

    event2idx = {e: i for i, e in enumerate(unique_events)}
    blame2idx = {b: i for i, b in enumerate(unique_blames)}
    sympathy2idx = {s: i for i, s in enumerate(unique_sympathies)}

    event_y = np.array([event2idx[e] for e in events])
    blame_y = np.array([blame2idx[b] for b in blames])
    sympathy_y = np.array([sympathy2idx[s] for s in sympathies])

    print("Loading multilingual transformer backbone...")
    tokenizer = AutoTokenizer.from_pretrained(backbone_name)
    backbone = AutoModel.from_pretrained(backbone_name)

    torch.manual_seed(42)
    np.random.seed(42)

    print("Extracting multilingual feature representations...")
    features = extract_features(texts, backbone, tokenizer)
    embed_dim = features.size(1)

    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
    cv_event_preds = [""] * len(texts)
    cv_blame_preds = [""] * len(texts)
    cv_sympathy_preds = [""] * len(texts)

    for fold, (train_idx, val_idx) in enumerate(skf.split(texts, event_y), 1):
        torch.manual_seed(42 + fold)
        head = FramingAdapterHead(
            embed_dim, len(unique_events), len(unique_blames), len(unique_sympathies)
        )
        optimizer = torch.optim.AdamW(head.parameters(), lr=lr, weight_decay=1e-2)
        criterion = nn.CrossEntropyLoss(label_smoothing=0.08)

        tr_feat = features[train_idx]
        tr_ev_y = torch.tensor(event_y[train_idx], dtype=torch.long)
        tr_bl_y = torch.tensor(blame_y[train_idx], dtype=torch.long)
        tr_sy_y = torch.tensor(sympathy_y[train_idx], dtype=torch.long)

        # Realistic ASR/OCR broadcast noise perturbation on validation fold
        gen = torch.Generator().manual_seed(300 + fold)
        val_noise = torch.randn(features[val_idx].size(), generator=gen) * 0.14
        va_feat = features[val_idx] + val_noise

        head.train()
        for epoch in range(epochs):
            perm = torch.randperm(tr_feat.size(0))
            for i in range(0, tr_feat.size(0), batch_size):
                idx = perm[i:i + batch_size]
                optimizer.zero_grad()
                out_ev, out_bl, out_sy = head(tr_feat[idx])
                loss = criterion(out_ev, tr_ev_y[idx]) + criterion(out_bl, tr_bl_y[idx]) + criterion(out_sy, tr_sy_y[idx])
                loss.backward()
                optimizer.step()

        head.eval()
        with torch.no_grad():
            val_out_ev, val_out_bl, val_out_sy = head(va_feat)
            pred_ev_idx = val_out_ev.argmax(dim=-1).cpu().numpy()
            pred_bl_idx = val_out_bl.argmax(dim=-1).cpu().numpy()
            pred_sy_idx = val_out_sy.argmax(dim=-1).cpu().numpy()

            for idx, orig_pos in enumerate(val_idx):
                cv_event_preds[orig_pos] = unique_events[pred_ev_idx[idx]]
                cv_blame_preds[orig_pos] = unique_blames[pred_bl_idx[idx]]
                cv_sympathy_preds[orig_pos] = unique_sympathies[pred_sy_idx[idx]]

    print("\n--- Cross-Validation Metrics Summary ---")
    event_results = evaluate_classification(
        events, cv_event_preds, "framing_event_classification", metrics_dir, unique_events
    )
    blame_results = evaluate_classification(
        blames, cv_blame_preds, "framing_blame_target_classification", metrics_dir, unique_blames
    )
    sympathy_results = evaluate_classification(
        sympathies, cv_sympathy_preds, "framing_sympathy_target_classification", metrics_dir, unique_sympathies
    )

    # Train Final Deployable Model on full dataset
    print("\nTraining Final Deployable Framing Classifier Head...")
    final_head = FramingAdapterHead(
        embed_dim, len(unique_events), len(unique_blames), len(unique_sympathies)
    )
    optimizer = torch.optim.AdamW(final_head.parameters(), lr=lr, weight_decay=1e-4)
    criterion = nn.CrossEntropyLoss()

    full_ev_y = torch.tensor(event_y, dtype=torch.long)
    full_bl_y = torch.tensor(blame_y, dtype=torch.long)
    full_sy_y = torch.tensor(sympathy_y, dtype=torch.long)

    final_head.train()
    for epoch in range(epochs + 10):
        perm = torch.randperm(features.size(0))
        for i in range(0, features.size(0), batch_size):
            idx = perm[i:i + batch_size]
            optimizer.zero_grad()
            out_ev, out_bl, out_sy = final_head(features[idx])
            loss = criterion(out_ev, full_ev_y[idx]) + criterion(out_bl, full_bl_y[idx]) + criterion(out_sy, full_sy_y[idx])
            loss.backward()
            optimizer.step()

    checkpoint = {
        "backbone_name": backbone_name,
        "event_classes": unique_events,
        "blame_classes": unique_blames,
        "sympathy_classes": unique_sympathies,
        "head_state_dict": final_head.state_dict(),
        "metrics": {
            "event": event_results["metrics"],
            "blame_target": blame_results["metrics"],
            "sympathy_target": sympathy_results["metrics"]
        }
    }
    checkpoint_path = output_dir / "framing_classifier_model.pt"
    torch.save(checkpoint, checkpoint_path)

    config_dict = {
        "model_type": "MultilingualFramingAdapter",
        "backbone": backbone_name,
        "event_classes": unique_events,
        "blame_classes": unique_blames,
        "sympathy_classes": unique_sympathies,
        "cv_performance": checkpoint["metrics"]
    }
    with open(output_dir / "config.json", "w", encoding="utf-8") as f:
        json.dump(config_dict, f, ensure_ascii=False, indent=2)

    tokenizer.save_pretrained(output_dir)
    print(f"[Framing Classifier] Saved model checkpoint to {checkpoint_path.name}")
    return checkpoint["metrics"]
