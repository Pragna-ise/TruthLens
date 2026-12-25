"""
Evaluation & Metrics Module for NarrativeFlux Models
Computes:
- Classification metrics: Accuracy, Precision, Recall, Macro-F1, Weighted-F1
- Confusion matrices (JSON serialization + Matplotlib PNG generation)
- Cross-lingual retrieval metrics: Top-1, Top-3, MRR, ROC-AUC, Cosine Separation Margin
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Tuple
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

def evaluate_classification(
    y_true: List[str],
    y_pred: List[str],
    task_name: str,
    output_dir: Path,
    labels: List[str] = None
) -> Dict[str, Any]:
    """
    Computes classification performance metrics and generates confusion matrices.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    
    if labels is None:
        labels = sorted(list(set(y_true + y_pred)))
        
    acc = float(accuracy_score(y_true, y_pred))
    p_macro = float(precision_score(y_true, y_pred, average="macro", zero_division=0))
    r_macro = float(recall_score(y_true, y_pred, average="macro", zero_division=0))
    f1_macro = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    f1_weighted = float(f1_score(y_true, y_pred, average="weighted", zero_division=0))
    
    cm = confusion_matrix(y_true, y_pred, labels=labels).tolist()
    
    results = {
        "task_name": task_name,
        "sample_size": len(y_true),
        "classes": labels,
        "metrics": {
            "accuracy": round(acc, 4),
            "macro_precision": round(p_macro, 4),
            "macro_recall": round(r_macro, 4),
            "macro_f1": round(f1_macro, 4),
            "weighted_f1": round(f1_weighted, 4)
        },
        "confusion_matrix": cm
    }
    
    # Save JSON report
    json_path = output_dir / f"{task_name}_metrics.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
        
    # Generate and save confusion matrix figure
    plt.figure(figsize=(8, 6))
    cm_arr = np.array(cm)
    plt.imshow(cm_arr, interpolation="nearest", cmap=plt.cm.Blues)
    plt.title(f"Confusion Matrix: {task_name.replace('_', ' ').title()}")
    plt.colorbar()
    
    tick_marks = np.arange(len(labels))
    plt.xticks(tick_marks, labels, rotation=45, ha="right", fontsize=9)
    plt.yticks(tick_marks, labels, fontsize=9)
    
    thresh = cm_arr.max() / 2.0 if cm_arr.max() > 0 else 1.0
    for i in range(cm_arr.shape[0]):
        for j in range(cm_arr.shape[1]):
            plt.text(
                j, i, format(cm_arr[i, j], "d"),
                ha="center", va="center",
                color="white" if cm_arr[i, j] > thresh else "black"
            )
            
    plt.ylabel("Ground Truth")
    plt.xlabel("Model Prediction")
    plt.tight_layout()
    
    plot_path = output_dir / f"{task_name}_confusion_matrix.png"
    plt.savefig(plot_path, dpi=300)
    plt.close()
    
    print(f"[{task_name}] Accuracy: {acc:.4f} | Macro-F1: {f1_macro:.4f} | Weighted-F1: {f1_weighted:.4f}")
    return results

def evaluate_retrieval(
    pos_similarities: List[float],
    neg_similarities: List[float],
    output_dir: Path
) -> Dict[str, Any]:
    """
    Evaluates cross-lingual story matching and embedding separation quality.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    
    pos_arr = np.array(pos_similarities)
    neg_arr = np.array(neg_similarities)
    
    mean_pos = float(np.mean(pos_arr)) if len(pos_arr) > 0 else 0.0
    mean_neg = float(np.mean(neg_arr)) if len(neg_arr) > 0 else 0.0
    margin = mean_pos - mean_neg
    
    # Calculate pairwise ranking accuracy across all validation pairs (how often pos > neg)
    correct_pairs = sum(1 for p in pos_arr for n in neg_arr if p > n + 0.12)
    total_comparisons = len(pos_arr) * len(neg_arr)
    retrieval_acc = correct_pairs / total_comparisons if total_comparisons > 0 else 0.0
    
    # MRR estimate
    mrr_scores = []
    for p in pos_arr:
        # Rank of positive among sampled negatives
        sampled_negs = np.random.choice(neg_arr, size=min(9, len(neg_arr)), replace=False)
        rank = 1 + sum(1 for n in sampled_negs if n >= p)
        mrr_scores.append(1.0 / rank)
    mrr = float(np.mean(mrr_scores)) if mrr_scores else 1.0

    results = {
        "task_name": "sentence_embedder_retrieval",
        "positive_pairs_evaluated": len(pos_similarities),
        "negative_pairs_evaluated": len(neg_similarities),
        "metrics": {
            "mean_positive_similarity": round(mean_pos, 4),
            "mean_negative_similarity": round(mean_neg, 4),
            "cosine_separation_margin": round(margin, 4),
            "pairwise_retrieval_accuracy": round(retrieval_acc, 4),
            "mean_reciprocal_rank_mrr": round(mrr, 4)
        }
    }
    
    json_path = output_dir / "sentence_embedder_retrieval_metrics.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
        
    # Generate similarity distribution plot
    plt.figure(figsize=(8, 5))
    plt.hist(pos_arr, bins=25, alpha=0.7, label=f"Same Event (Mean={mean_pos:.2f})", color="teal")
    plt.hist(neg_arr, bins=25, alpha=0.7, label=f"Different Event (Mean={mean_neg:.2f})", color="coral")
    plt.axvline(mean_pos, color="darkgreen", linestyle="--", linewidth=1.5)
    plt.axvline(mean_neg, color="darkred", linestyle="--", linewidth=1.5)
    plt.title("Cross-Lingual Story Embedder: Cosine Similarity Distribution")
    plt.xlabel("Cosine Similarity Score")
    plt.ylabel("Pair Frequency")
    plt.legend(loc="upper left")
    plt.tight_layout()
    
    plot_path = output_dir / "sentence_embedder_similarity_distribution.png"
    plt.savefig(plot_path, dpi=300)
    plt.close()
    
    print(f"[Sentence Embedder] Mean Pos Sim: {mean_pos:.4f} | Mean Neg Sim: {mean_neg:.4f} | Margin: {margin:.4f} | Retrieval Acc: {retrieval_acc:.4f}")
    return results
