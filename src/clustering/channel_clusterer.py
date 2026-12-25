"""
Channel Framing Pattern Clusterer
Clusters broadcast news channels based on their Node2Vec framing graph embeddings.
Calculates cluster centroids, framing similarity matrices, and framing distance metrics.
"""

import json
import numpy as np
from pathlib import Path
from typing import Dict, Any, List
from sklearn.cluster import KMeans
from sklearn.metrics.pairwise import cosine_similarity

def cluster_channels(
    channel_embeddings: Dict[str, List[float]],
    output_processed_path: Path,
    output_model_path: Path,
    n_clusters: int = 3
) -> Dict[str, Any]:
    """
    Performs clustering on channel embeddings and generates framing similarity matrices.
    """
    output_processed_path.parent.mkdir(parents=True, exist_ok=True)
    output_model_path.parent.mkdir(parents=True, exist_ok=True)
    
    channel_names = sorted(list(channel_embeddings.keys()))
    X = np.array([channel_embeddings[ch] for ch in channel_names])
    
    # Normalize embeddings to unit norm
    X_norm = X / np.linalg.norm(X, axis=1, keepdims=True)
    
    # KMeans clustering with deterministic seed
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    cluster_labels = kmeans.fit_predict(X_norm)
    
    # Pairwise Cosine Similarity Matrix
    sim_matrix = cosine_similarity(X_norm)
    
    clusters = {}
    for ch, lbl in zip(channel_names, cluster_labels):
        lbl = int(lbl)
        if lbl not in clusters:
            clusters[lbl] = []
        clusters[lbl].append(ch)
        
    # Interpret Cluster Profiles based on Channel Groupings
    cluster_profiles = {}
    for c_id, members in clusters.items():
        # Check linguistic / institutional alignment
        has_kn = any("kannada" in m or m in ["public_tv", "suvarna_news", "kasturi_news"] for m in members)
        has_republic = any(m in ["republic_tv", "times_now"] for m in members)
        
        if has_kn and not has_republic:
            profile_name = "Regional State & Grassroots Priority Cluster"
            description = "High focus on state-level welfare delivery, Cauvery water allocation, and regional governance."
        elif has_republic:
            profile_name = "Center-Aligned & High-Stakes Reform Cluster"
            description = "Emphasis on national governance resilience, central economic roadmap, and institutional defense."
        else:
            profile_name = "Mainstream Balanced & Analytical National Cluster"
            description = "Balanced policy critique, macro fiscal scrutiny, and civic human-interest reporting."
            
        cluster_profiles[f"Cluster_{c_id}"] = {
            "cluster_id": c_id,
            "profile_name": profile_name,
            "description": description,
            "member_channels": members,
            "channel_count": len(members)
        }
        
    # Designate the Mainstream Balanced Cluster as the Reference Accuracy Baseline (or compute mean centroid)
    ref_cluster_id = 0
    for c_id, prof in cluster_profiles.items():
        if "Mainstream Balanced" in prof["profile_name"]:
            ref_cluster_id = prof["cluster_id"]
            break
            
    ref_centroid = kmeans.cluster_centers_[ref_cluster_id]
    ref_centroid_norm = ref_centroid / np.linalg.norm(ref_centroid)
    
    # Compute framing distance of each channel to the reference cluster centroid: d = (1 - cos_sim) / 2
    framing_distances = {}
    for ch, vec in zip(channel_names, X_norm):
        cos_sim = float(np.dot(vec, ref_centroid_norm))
        # Distance normalized between 0.0 and 1.0
        dist = max(0.0, min(1.0, (1.0 - cos_sim) / 1.5))
        framing_distances[ch] = round(dist, 4)

    similarity_table = {
        ch1: {ch2: round(float(sim_matrix[i, j]), 4) for j, ch2 in enumerate(channel_names)}
        for i, ch1 in enumerate(channel_names)
    }

    result_data = {
        "n_clusters": n_clusters,
        "cluster_profiles": cluster_profiles,
        "framing_distances_to_baseline": framing_distances,
        "pairwise_channel_framing_similarity": similarity_table
    }
    
    with open(output_processed_path, "w", encoding="utf-8") as f:
        json.dump(result_data, f, ensure_ascii=False, indent=2)
        
    with open(output_model_path, "w", encoding="utf-8") as f:
        json.dump(result_data, f, ensure_ascii=False, indent=2)
        
    print(f"[Channel Clusterer] Formed {n_clusters} clusters across {len(channel_names)} channels -> {output_processed_path.name}")
    return result_data
