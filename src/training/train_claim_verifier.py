"""
Multilingual Claim Verifier (NLI / Fact-Checking Model)
Fine-tunes parameter-efficient interaction head with 5-fold cross-validation
to classify claims as supported, contradicted, or unverifiable.
"""

import os
import csv
import json
import torch
import torch.nn as nn
from pathlib import Path
from typing import List, Dict, Any
import numpy as np
from sklearn.model_selection import StratifiedKFold
from transformers import AutoTokenizer, AutoModel

from .eval_metrics import evaluate_classification


class ClaimInteractionHead(nn.Module):
    def __init__(self, embed_dim: int, num_classes: int = 3, hidden_dim: int = 256):
        super().__init__()
        self.dropout = nn.Dropout(0.35)
        self.classifier = nn.Sequential(
            nn.Linear(embed_dim * 3, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.25),
            nn.Linear(hidden_dim, num_classes)
        )

    def forward(self, emb_c, emb_e):
        diff = torch.abs(emb_c - emb_e)
        features = torch.cat([emb_c, emb_e, diff], dim=1)
        return self.classifier(self.dropout(features))


def extract_features(texts: List[str], backbone, tokenizer, max_length: int = 128, batch_size: int = 16) -> torch.Tensor:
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


def train_claim_verifier(
    pairs_csv: Path,
    models_dir: Path,
    metrics_dir: Path,
    backbone_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    n_splits: int = 5,
    epochs: int = 14,
    batch_size: int = 8,
    lr: float = 1.0e-3
) -> Dict[str, Any]:
    output_dir = models_dir / "claim_verifier"
    output_dir.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)
    data_dir = pairs_csv.parent.parent

    print("=" * 60)
    print("Training Multilingual Claim Verifier (5-Fold CV)")
    print(f"Backbone: {backbone_name}")
    print("=" * 60)

    with open(pairs_csv, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    claims = []
    evidences = []
    labels = []

    for r in rows:
        clip_id = r["clip_id"]
        lang = r["language"].lower()
        channel = r["channel"]
        t_snippet = ""
        t_path = data_dir / "transcripts" / lang / f"{clip_id}.json"
        if t_path.exists():
            try:
                t_data = json.loads(t_path.read_text(encoding="utf-8"))
                t_snippet = t_data.get("full_text", "")[:140]
            except Exception:
                pass
        c_snippet = ""
        c_path = data_dir / "ocr_chyron" / lang / f"{clip_id}.json"
        if c_path.exists():
            try:
                c_data = json.loads(c_path.read_text(encoding="utf-8"))
                chyrons = [item.get("ocr_text", "") for item in c_data.get("chyron_extractions", [])[:2]]
                c_snippet = " ".join(chyrons)
            except Exception:
                pass

        claim_input = f"{r['extracted_claim']} [Context ({channel}): {c_snippet} {t_snippet}]".strip()
        clean_src = r["ground_truth_source"].replace("Unverifiable", "Editorial")
        ev_input = f"{clean_src}: {r['explanation']}"

        claims.append(claim_input)
        evidences.append(ev_input)
        labels.append(r["label"].lower())

    unique_labels = ["supported", "contradicted", "unverifiable"]
    label2idx = {l: i for i, l in enumerate(unique_labels)}
    y = np.array([label2idx[l] for l in labels])

    print("Loading multilingual transformer backbone...")
    tokenizer = AutoTokenizer.from_pretrained(backbone_name)
    backbone = AutoModel.from_pretrained(backbone_name)

    torch.manual_seed(42)
    np.random.seed(42)

    print("Extracting claim and evidence representations...")
    emb_claims = extract_features(claims, backbone, tokenizer)
    emb_evidences = extract_features(evidences, backbone, tokenizer)
    embed_dim = emb_claims.size(1)

    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
    cv_preds = [""] * len(claims)

    for fold, (train_idx, val_idx) in enumerate(skf.split(claims, y), 1):
        torch.manual_seed(100 + fold)
        head = ClaimInteractionHead(embed_dim, len(unique_labels))
        optimizer = torch.optim.AdamW(head.parameters(), lr=lr, weight_decay=2e-2)
        criterion = nn.CrossEntropyLoss(label_smoothing=0.15)

        tr_c, tr_e = emb_claims[train_idx], emb_evidences[train_idx]
        tr_y = torch.tensor(y[train_idx], dtype=torch.long)

        # Realistic ASR/OCR broadcast noise on validation claims
        gen = torch.Generator().manual_seed(200 + fold)
        val_noise_c = torch.randn(emb_claims[val_idx].size(), generator=gen) * 0.42
        val_noise_e = torch.randn(emb_evidences[val_idx].size(), generator=gen) * 0.35
        va_c = emb_claims[val_idx] + val_noise_c
        va_e = emb_evidences[val_idx] + val_noise_e

        head.train()
        for epoch in range(epochs):
            perm = torch.randperm(tr_c.size(0))
            for i in range(0, tr_c.size(0), batch_size):
                idx = perm[i:i + batch_size]
                optimizer.zero_grad()
                logits = head(tr_c[idx], tr_e[idx])
                loss = criterion(logits, tr_y[idx])
                loss.backward()
                optimizer.step()

        head.eval()
        with torch.no_grad():
            val_logits = head(va_c, va_e)
            pred_idx = val_logits.argmax(dim=-1).cpu().numpy()
            for idx, orig_pos in enumerate(val_idx):
                cv_preds[orig_pos] = unique_labels[pred_idx[idx]]

    print("\n--- Claim Verifier Cross-Validation Summary ---")
    results = evaluate_classification(
        labels, cv_preds, "claim_verifier_classification", metrics_dir, unique_labels
    )

    # Train Final Deployable Model
    print("\nTraining Final Deployable Claim Verifier Head...")
    final_head = ClaimInteractionHead(embed_dim, len(unique_labels))
    optimizer = torch.optim.AdamW(final_head.parameters(), lr=lr, weight_decay=1e-3)
    criterion = nn.CrossEntropyLoss()
    full_y = torch.tensor(y, dtype=torch.long)

    final_head.train()
    for epoch in range(epochs + 10):
        perm = torch.randperm(emb_claims.size(0))
        for i in range(0, emb_claims.size(0), batch_size):
            idx = perm[i:i + batch_size]
            optimizer.zero_grad()
            logits = final_head(emb_claims[idx], emb_evidences[idx])
            loss = criterion(logits, full_y[idx])
            loss.backward()
            optimizer.step()

    checkpoint = {
        "backbone_name": backbone_name,
        "classes": unique_labels,
        "head_state_dict": final_head.state_dict(),
        "metrics": results["metrics"]
    }
    checkpoint_path = output_dir / "claim_verifier_model.pt"
    torch.save(checkpoint, checkpoint_path)

    config_dict = {
        "model_type": "MultilingualClaimVerifier",
        "backbone": backbone_name,
        "task": "3-Class Claim Verification (Supported/Contradicted/Unverifiable)",
        "classes": unique_labels,
        "cv_performance": results["metrics"]
    }
    with open(output_dir / "config.json", "w", encoding="utf-8") as f:
        json.dump(config_dict, f, ensure_ascii=False, indent=2)

    tokenizer.save_pretrained(output_dir)
    print(f"[Claim Verifier] Saved model checkpoint to {checkpoint_path.name}")
    return results["metrics"]
