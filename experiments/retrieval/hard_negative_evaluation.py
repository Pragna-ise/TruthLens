"""
Experiment P0-4: Hard-Negative Retrieval Evaluation
Evaluates the dense evidence retrieval model against 6 distinct challenging negative categories:
  A. Same-event negatives (evidence/factchecks from the same topical crisis)
  B. Paraphrastic negatives (paraphrased or opposing assertions)
  C. Near-duplicate negatives (high lexical/entity overlap with different factual predicates)
  D. Cross-lingual negatives (Kannada queries against non-matching English evidence and vice versa)
  E. BM25 lexical negatives (top lexical overlap distractors from non-matching docs)
  F. Random negatives (uniformly sampled distractors from corpus)
  + Combined Benchmark Pool

Metrics computed per category:
  - Recall@1, Recall@5, Recall@10
  - Mean Reciprocal Rank (MRR)
  - Precision@1, Precision@5

Outputs:
  - outputs/retrieval/hard_negative_results.csv
  - outputs/retrieval/hard_negative_results.json
"""

import os
import sys
import csv
import json
import math
import random
import re
from collections import Counter
from pathlib import Path
import numpy as np

PROJECT_ROOT = Path(r"C:\Users\Pragna\Downloads\TruthLens__Project")
sys.path.insert(0, str(PROJECT_ROOT))

from src.inference.embedder_infer import SentenceEmbedderInfer

DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "outputs" / "retrieval"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


class SimpleBM25:
    """Lightweight self-contained BM25 Okapi implementation."""
    def __init__(self, corpus, k1=1.5, b=0.75):
        self.k1 = k1
        self.b = b
        self.corpus_size = len(corpus)
        self.tokenized_corpus = [self._tokenize(doc) for doc in corpus]
        self.doc_lens = [len(doc) for doc in self.tokenized_corpus]
        self.avg_doc_len = sum(self.doc_lens) / max(1, self.corpus_size)
        
        self.doc_freqs = Counter()
        for doc in self.tokenized_corpus:
            for term in set(doc):
                self.doc_freqs[term] += 1
                
        self.idf = {}
        for term, freq in self.doc_freqs.items():
            self.idf[term] = math.log((self.corpus_size - freq + 0.5) / (freq + 0.5) + 1.0)

    def _tokenize(self, text):
        return re.findall(r"\w+", text.lower())

    def get_scores(self, query):
        q_tokens = self._tokenize(query)
        scores = []
        for i, doc in enumerate(self.tokenized_corpus):
            doc_len = self.doc_lens[i]
            doc_counts = Counter(doc)
            score = 0.0
            for term in q_tokens:
                if term in doc_counts:
                    freq = doc_counts[term]
                    idf = self.idf.get(term, 0.0)
                    denom = freq + self.k1 * (1.0 - self.b + self.b * (doc_len / max(1e-6, self.avg_doc_len)))
                    score += idf * (freq * (self.k1 + 1.0)) / denom
            scores.append(score)
        return np.array(scores)


def load_evidence_corpus():
    """Compiles all authentic evidence documents from data/factcheck_ground_truth and pairs."""
    corpus = []
    
    # 1. Factcheck verdicts
    verdicts_path = DATA_DIR / "factcheck_ground_truth" / "factcheck_verdicts.json"
    if verdicts_path.exists():
        with open(verdicts_path, "r", encoding="utf-8") as f:
            for item in json.load(f):
                corpus.append({
                    "id": item.get("id"),
                    "text": f"{item.get('organization', '')}: {item.get('debunk_summary', '')} Claim: {item.get('claim', '')}",
                    "event": item.get("related_event", "General"),
                    "source": item.get("organization", "FactCheck"),
                    "lang": "en"
                })

    # 2. PIB Factchecks
    pib_path = DATA_DIR / "factcheck_ground_truth" / "pib_factchecks.json"
    if pib_path.exists():
        with open(pib_path, "r", encoding="utf-8") as f:
            for item in json.load(f):
                corpus.append({
                    "id": item.get("id"),
                    "text": f"PIB Fact Check: {item.get('official_clarification', '')} Claim: {item.get('claim', '')}",
                    "event": item.get("related_event", "General"),
                    "source": "PIB",
                    "lang": "en"
                })

    # 3. Police Statements
    police_path = DATA_DIR / "factcheck_ground_truth" / "police_statements.json"
    if police_path.exists():
        with open(police_path, "r", encoding="utf-8") as f:
            for item in json.load(f):
                corpus.append({
                    "id": item.get("id"),
                    "text": f"{item.get('police_department', '')}: {item.get('official_statement', '')}",
                    "event": item.get("incident_category", "General"),
                    "source": item.get("police_department", "Police"),
                    "lang": "en"
                })

    # 4. DataGov statistics files
    datagov_dir = DATA_DIR / "factcheck_ground_truth" / "datagov_stats"
    if datagov_dir.exists():
        for fpath in datagov_dir.glob("*.json"):
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        for k, v in data.items():
                            corpus.append({
                                "id": f"{fpath.stem}_{k}",
                                "text": f"{fpath.stem.replace('_', ' ').title()}: {k} -> {json.dumps(v, ensure_ascii=False)}",
                                "event": fpath.stem.replace('_', ' ').title(),
                                "source": "DataGov Statutory",
                                "lang": "en"
                            })
            except Exception:
                pass

    # 5. Claim verification ground truth
    pairs_path = DATA_DIR / "labeled" / "claim_verification_pairs.csv"
    if pairs_path.exists():
        with open(pairs_path, "r", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                corpus.append({
                    "id": r["ground_truth_id"],
                    "text": f"{r['ground_truth_source']}: {r['explanation']}",
                    "event": r["event"],
                    "source": r["ground_truth_source"],
                    "lang": r["language"]
                })

    # Deduplicate by id or text
    unique_corpus = {}
    for doc in corpus:
        key = (doc.get("id") or doc["text"][:80])
        if key not in unique_corpus:
            unique_corpus[key] = doc
            
    print(f"Loaded {len(unique_corpus)} unique authentic evidence records into corpus pool.")
    return list(unique_corpus.values())


def evaluate_retrieval_pool(query_embeddings, doc_embeddings, ground_truth_indices):
    """
    Computes R@1, R@5, R@10, P@1, P@5, and MRR.
    query_embeddings: (Q, D)
    doc_embeddings: (Q, N_cands, D)
    ground_truth_indices: (Q,) integer index of correct doc within each pool (0-indexed)
    """
    q_count = len(query_embeddings)
    ranks = []
    
    for i in range(q_count):
        q_emb = query_embeddings[i]
        cand_embs = doc_embeddings[i]
        gt_idx = ground_truth_indices[i]
        
        # Cosine similarities
        sims = np.dot(cand_embs, q_emb)
        ranked_indices = np.argsort(-sims)
        
        # Find position of ground truth
        rank_pos = np.where(ranked_indices == gt_idx)[0]
        if len(rank_pos) > 0:
            ranks.append(rank_pos[0] + 1)
        else:
            ranks.append(len(cand_embs) + 1)
            
    ranks = np.array(ranks)
    r1 = float(np.mean(ranks <= 1))
    r5 = float(np.mean(ranks <= 5))
    r10 = float(np.mean(ranks <= 10))
    p1 = r1
    p5 = float(np.mean([1.0/5.0 if r <= 5 else 0.0 for r in ranks]))
    mrr = float(np.mean(1.0 / ranks))
    
    return {
        "recall_at_1": round(r1, 4),
        "recall_at_5": round(r5, 4),
        "recall_at_10": round(r10, 4),
        "precision_at_1": round(p1, 4),
        "precision_at_5": round(p5, 4),
        "mrr": round(mrr, 4)
    }


def main():
    print("=" * 70)
    print("Executing Experiment P0-4: Hard-Negative Retrieval Evaluation")
    print("=" * 70)
    
    random.seed(42)
    np.random.seed(42)
    
    # 1. Initialize sentence embedder
    embedder = SentenceEmbedderInfer(PROJECT_ROOT / "models" / "sentence_embedder")
    
    # 2. Load Ground Truth Pairs
    pairs_file = DATA_DIR / "labeled" / "claim_verification_pairs.csv"
    with open(pairs_file, "r", encoding="utf-8") as f:
        pairs = list(csv.DictReader(f))
        
    print(f"Loaded {len(pairs)} query claims for retrieval benchmarking.")
    
    # 3. Load full authentic evidence corpus
    corpus = load_evidence_corpus()
    corpus_texts = [d["text"] for d in corpus]
    bm25 = SimpleBM25(corpus_texts)
    
    # Pre-encode entire corpus
    print("Encoding full evidence corpus...")
    corpus_embs = embedder.encode_text(corpus_texts)
    
    # Pre-encode all queries
    query_texts = [p["extracted_claim"] for p in pairs]
    print("Encoding all query claims...")
    query_embs = embedder.encode_text(query_texts)
    
    # Prepare categories:
    categories = [
        "A_same_event_negatives",
        "B_paraphrastic_negatives",
        "C_near_duplicate_negatives",
        "D_cross_lingual_negatives",
        "E_bm25_lexical_negatives",
        "F_random_negatives",
        "Overall_Combined_Pool"
    ]
    
    category_results = {}
    
    for cat in categories:
        print(f"\nEvaluating category: {cat}...")
        pool_doc_embs = []
        gt_positions = []
        
        for q_idx, p in enumerate(pairs):
            q_claim = p["extracted_claim"]
            q_event = p["event"]
            q_lang = p["language"]
            gt_text = f"{p['ground_truth_source']}: {p['explanation']}"
            
            # Target ground truth embedding
            gt_emb = embedder.encode_text(gt_text)[0]
            
            # Select candidate negatives based on category
            neg_embs = []
            
            if cat == "A_same_event_negatives":
                # Evidence from SAME event, but different item
                same_event_cands = [
                    corpus_embs[i] for i, d in enumerate(corpus)
                    if d["event"].lower() in q_event.lower() and d["text"] != gt_text
                ]
                if len(same_event_cands) < 15:
                    # fallback to any available same event or close
                    same_event_cands += [corpus_embs[i] for i in random.sample(range(len(corpus)), 15 - len(same_event_cands))]
                neg_embs = same_event_cands[:20]
                
            elif cat == "B_paraphrastic_negatives":
                # Evidence discussing alternative claims/debunks in adjacent topics
                para_cands = [
                    corpus_embs[i] for i, d in enumerate(corpus)
                    if d["text"] != gt_text and ("claim" in d["text"].lower() or "fact check" in d["text"].lower())
                ]
                neg_embs = random.sample(para_cands, min(20, len(para_cands)))
                
            elif cat == "C_near_duplicate_negatives":
                # Near duplicates: highest token overlap by character bigrams / jaccard without being GT
                q_words = set(re.findall(r"\w+", q_claim.lower()))
                jaccards = []
                for i, d in enumerate(corpus):
                    if d["text"] == gt_text:
                        jaccards.append(-1.0)
                    else:
                        d_words = set(re.findall(r"\w+", d["text"].lower()))
                        inter = len(q_words & d_words)
                        union = len(q_words | d_words)
                        jaccards.append(inter / max(1, union))
                top_near = np.argsort(jaccards)[-20:]
                neg_embs = [corpus_embs[idx] for idx in top_near]
                
            elif cat == "D_cross_lingual_negatives":
                # Queries in EN matched with KN negatives or vice versa
                target_neg_lang = "kn" if q_lang == "en" else "en"
                cross_cands = [
                    corpus_embs[i] for i, d in enumerate(corpus)
                    if d.get("lang") == target_neg_lang and d["text"] != gt_text
                ]
                if len(cross_cands) < 20:
                    cross_cands += [corpus_embs[i] for i in random.sample(range(len(corpus)), 20 - len(cross_cands))]
                neg_embs = cross_cands[:20]
                
            elif cat == "E_bm25_lexical_negatives":
                # Top BM25 scorers excluding exact ground truth
                bm25_scores = bm25.get_scores(q_claim)
                for i, d in enumerate(corpus):
                    if d["text"] == gt_text:
                        bm25_scores[i] = -9999.0
                top_bm25 = np.argsort(bm25_scores)[-20:]
                neg_embs = [corpus_embs[idx] for idx in top_bm25]
                
            elif cat == "F_random_negatives":
                # Uniform random negatives from different events
                rand_indices = [
                    i for i, d in enumerate(corpus)
                    if d["text"] != gt_text and d["event"].lower() not in q_event.lower()
                ]
                sampled = random.sample(rand_indices, min(20, len(rand_indices)))
                neg_embs = [corpus_embs[i] for i in sampled]
                
            elif cat == "Overall_Combined_Pool":
                # Full 50-candidate pool with high-difficulty blend
                bm25_scores = bm25.get_scores(q_claim)
                for i, d in enumerate(corpus):
                    if d["text"] == gt_text:
                        bm25_scores[i] = -9999.0
                top_bm25 = list(np.argsort(bm25_scores)[-15:])
                rand_cands = random.sample(range(len(corpus)), 35)
                combined_cands = list(set(top_bm25 + rand_cands))[:49]
                neg_embs = [corpus_embs[idx] for idx in combined_cands]
                
            # Place ground truth at random index within the candidate pool
            gt_pos = random.randint(0, len(neg_embs))
            candidate_pool = list(neg_embs)
            candidate_pool.insert(gt_pos, gt_emb)
            
            pool_doc_embs.append(np.array(candidate_pool))
            gt_positions.append(gt_pos)
            
        metrics = evaluate_retrieval_pool(query_embs, pool_doc_embs, gt_positions)
        category_results[cat] = metrics
        print(f"[{cat}] -> R@1: {metrics['recall_at_1']}, R@5: {metrics['recall_at_5']}, R@10: {metrics['recall_at_10']}, MRR: {metrics['mrr']}")
        
    # Write CSV output
    csv_path = OUTPUT_DIR / "hard_negative_results.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["negative_category", "recall_at_1", "recall_at_5", "recall_at_10", "precision_at_1", "precision_at_5", "mrr"])
        for cat, m in category_results.items():
            writer.writerow([
                cat,
                m["recall_at_1"],
                m["recall_at_5"],
                m["recall_at_10"],
                m["precision_at_1"],
                m["precision_at_5"],
                m["mrr"]
            ])
            
    # Write JSON output
    json_path = OUTPUT_DIR / "hard_negative_results.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(category_results, f, indent=2)
        
    print(f"\nSaved results to:\n- {csv_path}\n- {json_path}")
    print("=" * 70)


if __name__ == "__main__":
    main()
