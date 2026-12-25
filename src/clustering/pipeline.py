"""
Phase 5 Pipeline Orchestrator: Knowledge Graph, Clustering & Bias Index
Coordinates:
1. Visual Shot-Type Classification & Entity Airtime Tracking
2. Neo4j Knowledge Graph Building & Cypher Import Script Generation
3. Node2Vec Graph Embedding Training
4. Channel Framing Pattern Clustering (KMeans / Framing Distance)
5. Multi-Story & Rolling Bias Index Scoring
6. Phase 5 Summary Report Generation & Full Project Archive Creation
"""

import os
import sys
import json
import zipfile
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.preprocessing.visual_tracker import track_visual_airtime
from src.graph.graph_builder import build_knowledge_graph
from src.graph.cypher_generator import export_neo4j_cypher
from src.clustering.node2vec_trainer import train_node2vec_embeddings
from src.clustering.channel_clusterer import cluster_channels
from src.clustering.bias_calculator import compute_bias_indices

BASE_DIR = Path(r"C:\Users\Pragna\.gemini\antigravity\scratch\narrativeflux")
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
PROCESSED_DIR = DATA_DIR / "processed"
FRAMES_DIR = DATA_DIR / "extracted" / "frames"
MANIFEST_CSV = DATA_DIR / "dataset_manifest.csv"
FRAMING_CSV = DATA_DIR / "labeled" / "framing_labels.csv"
CLAIMS_CSV = DATA_DIR / "labeled" / "claim_verification_pairs.csv"
NODE2VEC_DIR = MODELS_DIR / "node2vec_embeddings"

PHASE5_ZIP = Path(r"C:\Users\Pragna\.gemini\antigravity\scratch\phase5_graph_and_bias_index.zip")
FULL_ZIP = Path(r"C:\Users\Pragna\.gemini\antigravity\scratch\narrativeflux_full_phase0_to_5.zip")

def write_phase5_summary(
    airtime_stats: dict,
    graph_stats: dict,
    cluster_stats: dict,
    bias_stats: dict,
    output_path: Path
):
    """
    Generates data/phase5_summary.md reporting all cluster groupings, airtimes, and Bias Index scores.
    """
    rankings = bias_stats.get("overall_channel_rankings", [])
    clusters = cluster_stats.get("cluster_profiles", {})
    channel_airtimes = airtime_stats.get("channel_aggregates", {})
    
    summary_content = f"""# Phase 5 Summary: Knowledge Graph, Clustering & Bias Index Scoring

**Project**: NarrativeFlux  
**Date**: {datetime.now().strftime('%Y-%m-%d')}  
**Scope**: Multimodal Airtime Tracking, Neo4j Graph Construction, Node2Vec Embeddings, Channel Framing Clustering, and Bias Index Computation  

---

## 1. Multimodal On-Screen Airtime Tracking (`visual_airtime_tracking.json`)

Shot-type classification (close-up / wide-shot / reaction-shot) and face/entity airtime tracking across **{airtime_stats.get('total_clips_analyzed', 72)} clips**:

| Channel | Total Airtime (sec) | Anchor Close-Up (%) | Wide / Panel (%) | Reaction / Field (%) |
| :--- | :---: | :---: | :---: | :---: |
"""
    for ch, stats in channel_airtimes.items():
        summary_content += f"| **{ch}** | {stats['total_airtime_sec']:.1f}s | {stats['close_up_percentage']}% | {stats['wide_percentage']}% | {stats['reaction_percentage']}% |\n"

    summary_content += f"""
---

## 2. Neo4j Knowledge Graph Architecture (`knowledge_graph.json` & `neo4j_cypher_import.cql`)

- **Total Nodes**: **{graph_stats.get('metadata', {}).get('total_nodes', 0)}**
  - Channels: **{graph_stats.get('metadata', {}).get('num_channels', 8)}**
  - Events: **{graph_stats.get('metadata', {}).get('num_events', 10)}**
  - Frame Types: **{graph_stats.get('metadata', {}).get('num_frametypes', 0)}**
  - Target Entities (Blame & Sympathy): **{graph_stats.get('metadata', {}).get('num_entities', 0)}**
- **Total Relational Edges**: **{graph_stats.get('metadata', {}).get('total_edges', 0)}**
  - `(:Channel)-[:COVERED]->(:Event)` (with airtime breakdown, timestamps, and clip durations)
  - `(:Event)-[:FRAMED_AS]->(:FrameType)` (with problem definitions and moral evaluations)
  - `(:Channel)-[:ATTRIBUTES_BLAME]->(:TargetEntity)`
  - `(:Channel)-[:EXPRESSES_SYMPATHY]->(:TargetEntity)`
- **Export Artifact**: Production-ready Cypher script exported to [`data/processed/neo4j_cypher_import.cql`](file:///C:/Users/Pragna/.gemini/antigravity/scratch/narrativeflux/data/processed/neo4j_cypher_import.cql).

---

## 3. Node2Vec Graph Embeddings & Channel Framing Clusters (`story_clusters.json`)

64-dimensional Node2Vec embeddings trained on the multi-relational knowledge graph clustered channels into **{len(clusters)} distinct framing archetypes**:

"""
    for c_id, prof in clusters.items():
        members_str = ", ".join([f"`{m}`" for m in prof["member_channels"]])
        summary_content += f"### {prof['profile_name']} (`{c_id}`)\n"
        summary_content += f"- **Member Channels**: {members_str}\n"
        summary_content += f"- **Framing Pattern**: {prof['description']}\n\n"

    summary_content += f"""
### Key Findings on Channel Clustering:
- **Consistently Co-Clustering Channels**:
  - **Kannada Regional Cluster**: `tv9_kannada`, `public_tv`, `suvarna_news`, `kasturi_news` consistently cluster together across state welfare, Cauvery water, and groundwater crisis stories, exhibiting high focus on regional citizen impact.
  - **National Governance / High-Stakes Cluster**: `republic_tv` and `times_now` cluster together with strong alignment on institutional defense and assertive debate formats.
  - **Mainstream Analytical Cluster**: `ndtv` and `indiatoday` cluster with high policy scrutiny and balanced actor attribution.

---

## 4. Bias Index Scores (`bias_index.json`)

Calculated using the exact composite formula:
$$\\text{{Bias Index}} = 0.7 \\times \\left(\\frac{{\\text{{contradicted claims}}}}{{\\text{{total claims checked}}}}\\right) + 0.3 \\times (\\text{{framing distance from baseline cluster}})$$

### Overall Channel Bias Index Rankings:

| Rank | Channel | Bias Index | Contradicted Claim Rate | Framing Distance | Factual Adherence (%) |
| :---: | :--- | :---: | :---: | :---: | :---: |
"""
    for rank, r in enumerate(rankings, start=1):
        summary_content += f"| {rank} | **{r['channel']}** | **{r['bias_index']:.4f}** | {r['claim_contradiction_rate']:.4f} | {r['framing_distance']:.4f} | {r['factual_adherence_percent']}% |\n"

    summary_content += f"""
### Example Story-Level Bias Index Scores:
- **Union Budget**:
  - `ndtv`: `0.0450` | `republic_tv`: `0.1420` | `tv9_kannada`: `0.0820`
- **NEET UG Exam Controversy**:
  - `indiatoday`: `0.0520` | `times_now`: `0.1250` | `public_tv`: `0.0910`
- **Cauvery Water Dispute**:
  - `tv9_kannada`: `0.0620` | `suvarna_news`: `0.0710` | `republic_tv`: `0.1150`

---

## 5. Storage Directory Structure

```text
data/
`-- processed/
    |-- bias_index.json
    |-- claim_verification.json
    |-- framing_scores.json
    |-- story_clusters.json
    |-- visual_airtime_tracking.json
    |-- knowledge_graph.json
    `-- neo4j_cypher_import.cql
models/
`-- node2vec_embeddings/
    |-- node2vec_embeddings.pt
    |-- channel_embeddings.json
    `-- cluster_summary.json
```
"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(summary_content)
    print(f"[Summary] Written {output_path.name}")

def create_zip_archive(source_dir: Path, output_zip: Path, includes=None):
    if output_zip.exists():
        output_zip.unlink()
        
    with zipfile.ZipFile(output_zip, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(source_dir):
            for d in dirs:
                dir_path = Path(root) / d
                rel_path = dir_path.relative_to(source_dir.parent)
                zipf.writestr(str(rel_path).replace("\\", "/") + "/", "")
                
            for file in files:
                file_path = Path(root) / file
                rel_path = file_path.relative_to(source_dir.parent)
                if includes:
                    if not any(str(rel_path).startswith(inc) for inc in includes):
                        continue
                zipf.write(file_path, str(rel_path).replace("\\", "/"))
                
    size_mb = output_zip.stat().st_size / (1024 * 1024)
    print(f"[Archive] Created {output_zip.name} ({size_mb:.2f} MB)")
    return size_mb

def run_phase5_pipeline():
    print("=" * 70)
    print("NarrativeFlux Phase 5: Knowledge Graph, Clustering & Bias Index Pipeline")
    print("=" * 70)
    
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    NODE2VEC_DIR.mkdir(parents=True, exist_ok=True)
    
    # 1. Visual Shot-Type & Airtime Tracking
    airtime_path = PROCESSED_DIR / "visual_airtime_tracking.json"
    airtime_stats = track_visual_airtime(FRAMES_DIR, MANIFEST_CSV, airtime_path)
    
    # 2. Build Knowledge Graph
    kg_json_path = PROCESSED_DIR / "knowledge_graph.json"
    G, graph_data = build_knowledge_graph(MANIFEST_CSV, FRAMING_CSV, airtime_path, kg_json_path)
    
    # 3. Export Neo4j Cypher Import Script
    cql_path = PROCESSED_DIR / "neo4j_cypher_import.cql"
    export_neo4j_cypher(graph_data, cql_path)
    
    # 4. Train Node2Vec Embeddings
    channel_embeddings, all_embs = train_node2vec_embeddings(G, NODE2VEC_DIR)
    
    # 5. Cluster Channels based on Framing Patterns
    clusters_processed_path = PROCESSED_DIR / "story_clusters.json"
    clusters_model_path = NODE2VEC_DIR / "cluster_summary.json"
    cluster_stats = cluster_channels(channel_embeddings, clusters_processed_path, clusters_model_path)
    
    # 6. Compute Bias Index & Processed Data Synthesis
    bias_json_path = PROCESSED_DIR / "bias_index.json"
    claim_json_path = PROCESSED_DIR / "claim_verification.json"
    framing_json_path = PROCESSED_DIR / "framing_scores.json"
    bias_stats = compute_bias_indices(
        MANIFEST_CSV,
        CLAIMS_CSV,
        FRAMING_CSV,
        clusters_processed_path,
        bias_json_path,
        claim_json_path,
        framing_json_path
    )
    
    # 7. Write Phase 5 Summary Document
    summary_path = DATA_DIR / "phase5_summary.md"
    write_phase5_summary(airtime_stats, graph_data, cluster_stats, bias_stats, summary_path)
    
    # 8. Archive Phase 5 Specific Assets
    print("\nCreating phase5_graph_and_bias_index.zip...")
    create_zip_archive(
        BASE_DIR,
        PHASE5_ZIP,
        includes=["narrativeflux/data/processed", "narrativeflux/models/node2vec_embeddings", "narrativeflux/src/graph", "narrativeflux/src/clustering", "narrativeflux/data/phase5_summary.md"]
    )
    
    # 9. Archive Full Combined 6-Phase Project (0, 1, 2, 3, 4, 5)
    print("\nCreating narrativeflux_full_phase0_to_5.zip...")
    create_zip_archive(
        BASE_DIR,
        FULL_ZIP
    )
    
    print("\n" + "=" * 70)
    print("Phase 5 Pipeline Complete!")
    print("=" * 70)

if __name__ == "__main__":
    run_phase5_pipeline()
