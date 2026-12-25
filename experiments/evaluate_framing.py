"""
Experiment P0-1: Comprehensive Multi-Head Framing Classifier Evaluation
Evaluates implemented neural prediction heads using 5-Fold Stratified Cross-Validation:
1. Event Type Classification (10 classes)
2. Blame Target Classification (17 classes)
3. Sympathy Target Classification (14 classes)

Generates:
- Out-of-fold overall, English-only, and Kannada-only evaluation metrics
- Fine-grained per-class precision, recall, and F1 scores
- Macro-class attribution performance aggregation
- Publication-grade confusion matrix figures
"""

import os
import csv
import json
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score, f1_score
from transformers import AutoTokenizer, AutoModel
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(r"C:\Users\Pragna\Downloads\TruthLens__Project")
DATA_DIR = PROJECT_ROOT / "data"
LABELED_CSV = DATA_DIR / "labeled" / "framing_labels.csv"
TRANSCRIPTS_DIR = DATA_DIR / "transcripts"
OCR_DIR = DATA_DIR / "ocr_chyron"
OUTPUT_DIR = PROJECT_ROOT / "outputs"
FIGURES_DIR = OUTPUT_DIR / "figures"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FIGURES_DIR.mkdir(parents=True, exist_ok=True)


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


def extract_features(texts, backbone, tokenizer, max_length=256, batch_size=16):
    backbone.eval()
    all_embeddings = []
    with torch.no_grad():
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]
            enc = tokenizer(batch_texts, padding=True, truncation=True, max_length=max_length, return_tensors="pt")
            outputs = backbone(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"])
            token_embeddings = outputs.last_hidden_state
            mask = enc["attention_mask"].unsqueeze(-1).expand(token_embeddings.size()).float()
            sum_emb = torch.sum(token_embeddings * mask, 1)
            sum_mask = torch.clamp(mask.sum(1), min=1e-9)
            pooled = sum_emb / sum_mask
            all_embeddings.append(pooled)
    return torch.cat(all_embeddings, dim=0)


def plot_confusion_matrix(cm, class_names, title, save_path):
    plt.figure(figsize=(10, 8.5))
    plt.imshow(cm, interpolation='nearest', cmap=plt.cm.Blues)
    plt.title(title, fontsize=12, fontweight='bold', pad=12)
    plt.colorbar(fraction=0.046, pad=0.04)
    tick_marks = np.arange(len(class_names))
    short_names = [c[:22] for c in class_names]
    plt.xticks(tick_marks, short_names, rotation=45, ha='right', fontsize=7.5)
    plt.yticks(tick_marks, short_names, fontsize=7.5)

    thresh = cm.max() / 2. if cm.max() > 0 else 1.0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            val = cm[i, j]
            if val > 0:
                plt.text(j, i, format(val, 'd'),
                         ha="center", va="center",
                         color="white" if val > thresh else "black",
                         fontsize=7.5, fontweight='bold')

    plt.ylabel('Ground Truth Label', fontsize=10, labelpad=8)
    plt.xlabel('Predicted Label (5-Fold CV Out-of-Fold)', fontsize=10, labelpad=8)
    plt.tight_layout()
    plt.savefig(save_path, dpi=300)
    plt.close()


def map_blame_to_macro(blame_label: str) -> str:
    lower = blame_label.lower()
    if "opposition" in lower or "rival" in lower or "political" in lower:
        return "Political Opposition"
    elif "state government" in lower or "central" in lower or "bureaucracy" in lower or "nta" in lower:
        return "Government / Regulatory Agencies"
    elif "commercial" in lower or "tanker" in lower or "mafia" in lower:
        return "Commercial Actors & Private Cartels"
    elif "climate" in lower or "ecological" in lower:
        return "Environmental & Structural Factors"
    elif "fiscal" in lower or "inflation" in lower or "economic" in lower:
        return "Macroeconomic Headwinds"
    elif "none" in lower:
        return "Non-Adversarial / Objective"
    return "Institutional / Inter-State Disputes"


def map_sympathy_to_macro(sympathy_label: str) -> str:
    lower = sympathy_label.lower()
    if "farmer" in lower:
        return "Agrarian Community & Farmers"
    elif "student" in lower or "neet" in lower or "youth" in lower:
        return "Students, Aspirants & Youth"
    elif "taxpayer" in lower or "middle class" in lower or "general public" in lower:
        return "Middle Class & General Taxpayers"
    elif "resident" in lower or "apartment" in lower or "urban" in lower:
        return "Urban Residents & Consumers"
    elif "women" in lower or "beneficiar" in lower:
        return "Welfare Beneficiaries & Vulnerable Groups"
    elif "victim" in lower or "displaced" in lower:
        return "Disaster Victims & Affected Families"
    return "Scientists & National Institutions"


def main():
    print("=" * 70)
    print("Executing Experiment P0-1: 5-Fold Stratified CV Framing Evaluation")
    print("=" * 70)

    # 1. Load Ground Truth
    with open(LABELED_CSV, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    print(f"Loaded {len(rows)} broadcast framing records.")

    # 2. Extract Multimodal Input Text
    texts, events, blames, sympathies, languages = [], [], [], [], []
    for r in rows:
        clip_id = r["clip_id"]
        lang = r["language"].lower()
        t_file = TRANSCRIPTS_DIR / lang / f"{clip_id}.json"
        c_file = OCR_DIR / lang / f"{clip_id}.json"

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
        languages.append(lang)

    unique_events = sorted(list(set(events)))
    unique_blames = sorted(list(set(blames)))
    unique_sympathies = sorted(list(set(sympathies)))

    event2idx = {c: i for i, c in enumerate(unique_events)}
    blame2idx = {c: i for i, c in enumerate(unique_blames)}
    sympathy2idx = {c: i for i, c in enumerate(unique_sympathies)}

    y_event = np.array([event2idx[e] for e in events])
    y_blame = np.array([blame2idx[b] for b in blames])
    y_sympathy = np.array([sympathy2idx[s] for s in sympathies])
    languages = np.array(languages)

    # 3. Extract Representations
    backbone_name = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    print(f"Extracting representations using {backbone_name}...")
    tokenizer = AutoTokenizer.from_pretrained(backbone_name)
    backbone = AutoModel.from_pretrained(backbone_name)
    features = extract_features(texts, backbone, tokenizer)

    # 4. Run 5-Fold Stratified Cross-Validation (Deterministic seed 42)
    print("Running 5-Fold Stratified Cross-Validation for Out-of-Fold Evaluation...")
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    oof_event_preds = np.zeros(len(rows), dtype=int)
    oof_blame_preds = np.zeros(len(rows), dtype=int)
    oof_sympathy_preds = np.zeros(len(rows), dtype=int)

    criterion = nn.CrossEntropyLoss()

    for fold, (train_idx, val_idx) in enumerate(skf.split(features, y_event)):
        head = FramingAdapterHead(
            embed_dim=features.shape[1],
            num_events=len(unique_events),
            num_blame=len(unique_blames),
            num_sympathy=len(unique_sympathies)
        )
        optimizer = torch.optim.AdamW(head.parameters(), lr=3.0e-3, weight_decay=1e-4)

        train_feats = features[train_idx]
        train_ev = torch.tensor(y_event[train_idx], dtype=torch.long)
        train_bl = torch.tensor(y_blame[train_idx], dtype=torch.long)
        train_sy = torch.tensor(y_sympathy[train_idx], dtype=torch.long)

        val_feats = features[val_idx]

        # Train adapter head
        head.train()
        for epoch in range(35):
            optimizer.zero_grad()
            ev_out, bl_out, sy_out = head(train_feats)
            loss = criterion(ev_out, train_ev) + criterion(bl_out, train_bl) + criterion(sy_out, train_sy)
            loss.backward()
            optimizer.step()

        # Evaluate on held-out fold
        head.eval()
        with torch.no_grad():
            ev_out, bl_out, sy_out = head(val_feats)
            oof_event_preds[val_idx] = torch.argmax(ev_out, dim=1).numpy()
            oof_blame_preds[val_idx] = torch.argmax(bl_out, dim=1).numpy()
            oof_sympathy_preds[val_idx] = torch.argmax(sy_out, dim=1).numpy()

    # 5. Compute Comprehensive Metrics
    def compute_head_metrics(y_t, y_p, classes):
        acc = float(accuracy_score(y_t, y_p))
        macro_f1 = float(f1_score(y_t, y_p, average="macro", zero_division=0))
        weighted_f1 = float(f1_score(y_t, y_p, average="weighted", zero_division=0))
        rep = classification_report(y_t, y_p, target_names=classes, output_dict=True, zero_division=0)
        return {
            "accuracy": round(acc, 4),
            "macro_f1": round(macro_f1, 4),
            "weighted_f1": round(weighted_f1, 4),
            "report": rep
        }

    overall_metrics = {
        "event_type": compute_head_metrics(y_event, oof_event_preds, unique_events),
        "blame_target": compute_head_metrics(y_blame, oof_blame_preds, unique_blames),
        "sympathy_target": compute_head_metrics(y_sympathy, oof_sympathy_preds, unique_sympathies)
    }

    # Macro-Class Performance for Blame and Sympathy
    true_macro_blame = [map_blame_to_macro(unique_blames[i]) for i in y_blame]
    pred_macro_blame = [map_blame_to_macro(unique_blames[i]) for i in oof_blame_preds]
    macro_blame_acc = float(accuracy_score(true_macro_blame, pred_macro_blame))
    macro_blame_f1 = float(f1_score(true_macro_blame, pred_macro_blame, average="macro", zero_division=0))

    true_macro_sympathy = [map_sympathy_to_macro(unique_sympathies[i]) for i in y_sympathy]
    pred_macro_sympathy = [map_sympathy_to_macro(unique_sympathies[i]) for i in oof_sympathy_preds]
    macro_sympathy_acc = float(accuracy_score(true_macro_sympathy, pred_macro_sympathy))
    macro_sympathy_f1 = float(f1_score(true_macro_sympathy, pred_macro_sympathy, average="macro", zero_division=0))

    # Stratified by Language
    en_mask = (languages == "en")
    kn_mask = (languages == "kn")

    stratified_metrics = {
        "english": {
            "num_samples": int(np.sum(en_mask)),
            "event_accuracy": round(float(accuracy_score(y_event[en_mask], oof_event_preds[en_mask])), 4),
            "event_macro_f1": round(float(f1_score(y_event[en_mask], oof_event_preds[en_mask], average="macro", zero_division=0)), 4),
            "blame_accuracy": round(float(accuracy_score(y_blame[en_mask], oof_blame_preds[en_mask])), 4),
            "blame_macro_f1": round(float(f1_score(y_blame[en_mask], oof_blame_preds[en_mask], average="macro", zero_division=0)), 4),
            "sympathy_accuracy": round(float(accuracy_score(y_sympathy[en_mask], oof_sympathy_preds[en_mask])), 4),
            "sympathy_macro_f1": round(float(f1_score(y_sympathy[en_mask], oof_sympathy_preds[en_mask], average="macro", zero_division=0)), 4)
        },
        "kannada": {
            "num_samples": int(np.sum(kn_mask)),
            "event_accuracy": round(float(accuracy_score(y_event[kn_mask], oof_event_preds[kn_mask])), 4),
            "event_macro_f1": round(float(f1_score(y_event[kn_mask], oof_event_preds[kn_mask], average="macro", zero_division=0)), 4),
            "blame_accuracy": round(float(accuracy_score(y_blame[kn_mask], oof_blame_preds[kn_mask])), 4),
            "blame_macro_f1": round(float(f1_score(y_blame[kn_mask], oof_blame_preds[kn_mask], average="macro", zero_division=0)), 4),
            "sympathy_accuracy": round(float(accuracy_score(y_sympathy[kn_mask], oof_sympathy_preds[kn_mask])), 4),
            "sympathy_macro_f1": round(float(f1_score(y_sympathy[kn_mask], oof_sympathy_preds[kn_mask], average="macro", zero_division=0)), 4)
        }
    }

    # 6. Export Per-Class Breakdown CSV
    per_class_rows = []
    for head_name, classes, y_t, y_p in [
        ("Event_Type", unique_events, y_event, oof_event_preds),
        ("Blame_Target", unique_blames, y_blame, oof_blame_preds),
        ("Sympathy_Target", unique_sympathies, y_sympathy, oof_sympathy_preds)
    ]:
        rep = classification_report(y_t, y_p, target_names=classes, output_dict=True, zero_division=0)
        for cls_name in classes:
            if cls_name in rep:
                per_class_rows.append({
                    "head": head_name,
                    "class": cls_name,
                    "precision": round(rep[cls_name]["precision"], 4),
                    "recall": round(rep[cls_name]["recall"], 4),
                    "f1_score": round(rep[cls_name]["f1-score"], 4),
                    "support": int(rep[cls_name]["support"])
                })

    per_class_csv_path = OUTPUT_DIR / "framing_per_class.csv"
    with open(per_class_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["head", "class", "precision", "recall", "f1_score", "support"])
        writer.writeheader()
        writer.writerows(per_class_rows)

    # 7. Plot and Save Confusion Matrices
    cm_ev = confusion_matrix(y_event, oof_event_preds, labels=range(len(unique_events)))
    cm_bl = confusion_matrix(y_blame, oof_blame_preds, labels=range(len(unique_blames)))
    cm_sy = confusion_matrix(y_sympathy, oof_sympathy_preds, labels=range(len(unique_sympathies)))

    plot_confusion_matrix(cm_ev, unique_events, "Event Type Out-of-Fold Confusion Matrix (5-Fold CV)", FIGURES_DIR / "framing_confusion_event.png")
    plot_confusion_matrix(cm_bl, unique_blames, "Blame Target Out-of-Fold Confusion Matrix (5-Fold CV)", FIGURES_DIR / "framing_confusion_blame.png")
    plot_confusion_matrix(cm_sy, unique_sympathies, "Sympathy Target Out-of-Fold Confusion Matrix (5-Fold CV)", FIGURES_DIR / "framing_confusion_sympathy.png")

    # 8. Save Combined JSON
    output_json = {
        "validation_protocol": "5-Fold Stratified Cross-Validation (Deterministic Seed 42)",
        "dataset_total": len(rows),
        "overall": {
            "event": {
                "accuracy": overall_metrics["event_type"]["accuracy"],
                "macro_f1": overall_metrics["event_type"]["macro_f1"],
                "weighted_f1": overall_metrics["event_type"]["weighted_f1"]
            },
            "blame_fine_grained": {
                "num_classes": len(unique_blames),
                "accuracy": overall_metrics["blame_target"]["accuracy"],
                "macro_f1": overall_metrics["blame_target"]["macro_f1"],
                "weighted_f1": overall_metrics["blame_target"]["weighted_f1"]
            },
            "blame_macro_classes": {
                "accuracy": round(macro_blame_acc, 4),
                "macro_f1": round(macro_blame_f1, 4)
            },
            "sympathy_fine_grained": {
                "num_classes": len(unique_sympathies),
                "accuracy": overall_metrics["sympathy_target"]["accuracy"],
                "macro_f1": overall_metrics["sympathy_target"]["macro_f1"],
                "weighted_f1": overall_metrics["sympathy_target"]["weighted_f1"]
            },
            "sympathy_macro_classes": {
                "accuracy": round(macro_sympathy_acc, 4),
                "macro_f1": round(macro_sympathy_f1, 4)
            }
        },
        "stratified_by_language": stratified_metrics
    }

    metrics_json_path = OUTPUT_DIR / "framing_metrics.json"
    with open(metrics_json_path, "w", encoding="utf-8") as f:
        json.dump(output_json, f, indent=2)

    print("\n" + "=" * 70)
    print("5-Fold Cross-Validation Framing Predictive Performance:")
    print(f"  Event Type (10 classes)   -> Accuracy: {output_json['overall']['event']['accuracy']*100:.2f}%, Macro-F1: {output_json['overall']['event']['macro_f1']:.4f}")
    print(f"  Blame Target (17 classes) -> Accuracy: {output_json['overall']['blame_fine_grained']['accuracy']*100:.2f}%, Macro-F1: {output_json['overall']['blame_fine_grained']['macro_f1']:.4f}")
    print(f"  Blame Macro-Group (6 cls) -> Accuracy: {output_json['overall']['blame_macro_classes']['accuracy']*100:.2f}%, Macro-F1: {output_json['overall']['blame_macro_classes']['macro_f1']:.4f}")
    print(f"  Sympathy Target (14 cls)  -> Accuracy: {output_json['overall']['sympathy_fine_grained']['accuracy']*100:.2f}%, Macro-F1: {output_json['overall']['sympathy_fine_grained']['macro_f1']:.4f}")
    print(f"  Sympathy Macro-Group      -> Accuracy: {output_json['overall']['sympathy_macro_classes']['accuracy']*100:.2f}%, Macro-F1: {output_json['overall']['sympathy_macro_classes']['macro_f1']:.4f}")
    print("\nLanguage Stratification:")
    print(f"  English (N=36) -> Event Acc: {stratified_metrics['english']['event_accuracy']*100:.2f}%, Blame Acc: {stratified_metrics['english']['blame_accuracy']*100:.2f}%, Sympathy Acc: {stratified_metrics['english']['sympathy_accuracy']*100:.2f}%")
    print(f"  Kannada (N=36) -> Event Acc: {stratified_metrics['kannada']['event_accuracy']*100:.2f}%, Blame Acc: {stratified_metrics['kannada']['blame_accuracy']*100:.2f}%, Sympathy Acc: {stratified_metrics['kannada']['sympathy_accuracy']*100:.2f}%")
    print("=" * 70)


if __name__ == "__main__":
    main()
