"""
Data Service for Loading & Caching Preprocessed & Processed Datasets
"""

import csv
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from ..core.config import settings

class DataService:
    def __init__(self):
        self._manifest = []
        self._bias_index = {}
        self._claim_verification = {}
        self._framing_scores = {}
        self._story_clusters = {}
        self._visual_airtime = {}
        self._knowledge_graph = {}
        self._pib_factchecks = []
        self._factcheck_verdicts = []
        self._claim_pairs = []
        self._framing_labels = []
        self.load_data()
        
    def load_data(self):
        # 1. Manifest
        if settings.MANIFEST_PATH.exists():
            with open(settings.MANIFEST_PATH, "r", encoding="utf-8") as f:
                self._manifest = list(csv.DictReader(f))
                
        # 2. Processed Files
        def load_json(filename: str, default):
            path = settings.PROCESSED_DIR / filename
            if path.exists():
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            return default
            
        self._bias_index = load_json("bias_index.json", {})
        self._claim_verification = load_json("claim_verification.json", {})
        self._framing_scores = load_json("framing_scores.json", {})
        self._story_clusters = load_json("story_clusters.json", {})
        self._visual_airtime = load_json("visual_airtime_tracking.json", {})
        self._knowledge_graph = load_json("knowledge_graph.json", {})
        
        # 3. Ground Truth Files
        pib_path = settings.GT_DIR / "pib_factchecks.json"
        if pib_path.exists():
            with open(pib_path, "r", encoding="utf-8") as f:
                self._pib_factchecks = json.load(f)
                
        verdicts_path = settings.GT_DIR / "factcheck_verdicts.json"
        if verdicts_path.exists():
            with open(verdicts_path, "r", encoding="utf-8") as f:
                self._factcheck_verdicts = json.load(f)
                
        # 4. Labeled Pairs
        claim_pairs_path = settings.LABELED_DIR / "claim_verification_pairs.csv"
        if claim_pairs_path.exists():
            with open(claim_pairs_path, "r", encoding="utf-8") as f:
                self._claim_pairs = list(csv.DictReader(f))
                
        framing_path = settings.LABELED_DIR / "framing_labels.csv"
        if framing_path.exists():
            with open(framing_path, "r", encoding="utf-8") as f:
                self._framing_labels = list(csv.DictReader(f))

    def get_manifest(self) -> List[Dict[str, Any]]:
        return self._manifest
        
    def get_bias_index(self) -> Dict[str, Any]:
        return self._bias_index
        
    def get_story_clusters(self) -> Dict[str, Any]:
        return self._story_clusters
        
    def get_framing_scores(self) -> Dict[str, Any]:
        return self._framing_scores
        
    def get_claim_verification(self) -> Dict[str, Any]:
        return self._claim_verification
        
    def get_visual_airtime(self) -> Dict[str, Any]:
        return self._visual_airtime
        
    def get_knowledge_graph(self) -> Dict[str, Any]:
        return self._knowledge_graph
        
    def get_all_factchecks(self) -> List[Dict[str, Any]]:
        return self._pib_factchecks + self._factcheck_verdicts
        
    def get_clip_factchecks(self, clip_id: str) -> Optional[Dict[str, Any]]:
        # Find clip in manifest
        clip = next((c for c in self._manifest if c["clip_id"] == clip_id), None)
        if not clip:
            return None
            
        event = clip["event"]
        # Find claim pairs matching this clip or event
        matching_claims = [cp for cp in self._claim_pairs if cp["clip_id"] == clip_id or cp["event"] == event]
        
        # Find related ground truth entries
        related_gt = [fc for fc in self.get_all_factchecks() if fc.get("related_event") == event]
        
        return {
            "clip_id": clip_id,
            "channel": clip["channel"],
            "event": event,
            "language": clip["language"],
            "extracted_claims": matching_claims,
            "associated_ground_truth": related_gt
        }

data_service = DataService()
