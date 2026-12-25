"""
Comprehensive Automated API Test Suite for NarrativeFlux FastAPI Backend
Tests:
- /health, /
- /events, /events/{event_name}
- /channels, /channels/{channel_id}
- /bias-index
- /clusters
- /fact-checks, /fact-checks/{clip_id}
- /timeline
- /graph
- /inference/framing, /inference/verify-claim, /inference/similarity
"""

import sys
from pathlib import Path
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(BACKEND_DIR))

from backend.app.main import app
from backend.app.services.data_service import data_service

client = TestClient(app)

def run_tests():
    print("=" * 70)
    print("Running NarrativeFlux FastAPI Test Suite")
    print("=" * 70)
    
    # 1. Health & Root
    r = client.get("/")
    assert r.status_code == 200, f"Root failed: {r.status_code}"
    print("[PASS] GET /")
    
    r = client.get("/health")
    assert r.status_code == 200, f"Health failed: {r.status_code}"
    data = r.json()
    assert data["status"] == "healthy"
    print(f"[PASS] GET /health -> Status: {data['status']}, Clips Indexed: {data['total_clips_indexed']}")
    
    # 2. Events Endpoints
    r = client.get("/events")
    assert r.status_code == 200, f"Events list failed: {r.status_code}"
    events = r.json()
    assert len(events) >= 10
    print(f"[PASS] GET /events -> Found {len(events)} events")
    
    ev_name = events[0]["event_name"]
    r = client.get(f"/events/{ev_name}")
    assert r.status_code == 200, f"Event detail failed: {r.status_code}"
    print(f"[PASS] GET /events/{ev_name} -> Clips: {r.json()['total_clips']}")
    
    # 3. Channels Endpoints
    r = client.get("/channels")
    assert r.status_code == 200, f"Channels list failed: {r.status_code}"
    channels = r.json()
    assert len(channels) == 8
    print(f"[PASS] GET /channels -> Found {len(channels)} channels")
    
    ch_name = channels[0]["channel_name"]
    r = client.get(f"/channels/{ch_name}")
    assert r.status_code == 200, f"Channel detail failed: {r.status_code}"
    print(f"[PASS] GET /channels/{ch_name} -> Total Clips: {r.json()['total_clips']}")
    
    # 4. Bias Index Endpoint
    r = client.get("/bias-index")
    assert r.status_code == 200, f"Bias index failed: {r.status_code}"
    bias_data = r.json()
    assert len(bias_data["overall_channel_rankings"]) == 8
    print(f"[PASS] GET /bias-index -> Top Ranked Channel: {bias_data['overall_channel_rankings'][0]['channel']} (Bias Score: {bias_data['overall_channel_rankings'][0]['bias_index']})")
    
    # 5. Clusters Endpoint
    r = client.get("/clusters")
    assert r.status_code == 200, f"Clusters failed: {r.status_code}"
    cluster_data = r.json()
    assert cluster_data["n_clusters"] == 3
    print(f"[PASS] GET /clusters -> Clusters: {cluster_data['n_clusters']}")
    
    # 6. Fact Checks Endpoints
    r = client.get("/fact-checks")
    assert r.status_code == 200, f"Fact checks failed: {r.status_code}"
    fact_checks = r.json()
    assert len(fact_checks) > 0
    print(f"[PASS] GET /fact-checks -> Total Advisories: {len(fact_checks)}")
    
    manifest = data_service.get_manifest()
    clip_id = manifest[0]["clip_id"]
    r = client.get(f"/fact-checks/{clip_id}")
    assert r.status_code == 200, f"Clip fact check failed: {r.status_code}"
    print(f"[PASS] GET /fact-checks/{clip_id} -> Channel: {r.json()['channel']}, Extracted Claims: {len(r.json()['extracted_claims'])}")
    
    # 7. Timeline Endpoint
    r = client.get("/timeline")
    assert r.status_code == 200, f"Timeline failed: {r.status_code}"
    timeline = r.json()
    assert timeline["total_timeline_events"] == 72
    print(f"[PASS] GET /timeline -> Broadcast Count: {timeline['total_timeline_events']}")
    
    # 8. Graph Endpoint
    r = client.get("/graph")
    assert r.status_code == 200, f"Graph failed: {r.status_code}"
    graph = r.json()
    assert graph["total_nodes"] > 0
    print(f"[PASS] GET /graph -> Nodes: {graph['total_nodes']}, Edges: {graph['total_edges']}")
    
    # 9. Inference Endpoints
    # 9a. Framing Inference
    payload_framing = {"text": "Finance Minister presents Union Budget with new tax slabs for middle class"}
    r = client.post("/inference/framing", json=payload_framing)
    assert r.status_code == 200, f"Framing infer failed: {r.status_code}"
    print(f"[PASS] POST /inference/framing -> Predicted: {r.json()['predicted_framing_event']}")
    
    # 9b. Claim Verification Inference
    payload_claim = {
        "claim": "Government announces complete exemption on income up to 7 lakh",
        "evidence": "PIB confirms tax rebate under new regime makes income up to 7 lakh tax free"
    }
    r = client.post("/inference/verify-claim", json=payload_claim)
    assert r.status_code == 200, f"Claim verify infer failed: {r.status_code}"
    print(f"[PASS] POST /inference/verify-claim -> Verdict: {r.json()['verdict']}")
    
    # 9c. Similarity Inference
    payload_sim = {
        "text_1": "Heavy rains flood Bengaluru roads disrupting traffic across Whitefield",
        "text_2": "ಬೆಂಗಳೂರಿನಲ್ಲಿ ಭಾರಿ ಮಳೆ ವೈಟ್‌ಫೀಲ್ಡ್ ರಸ್ತೆಗಳು ಜಲಾವೃತ ಸಂಚಾರ ಅಸ್ತವ್ಯಸ್ತ"
    }
    r = client.post("/inference/similarity", json=payload_sim)
    assert r.status_code == 200, f"Similarity infer failed: {r.status_code}"
    print(f"[PASS] POST /inference/similarity -> Cosine Sim: {r.json()['cosine_similarity']:.4f}, Match: {r.json()['is_same_story']}")
    
    print("\n" + "=" * 70)
    print("ALL API ENDPOINTS TESTED AND VERIFIED SUCCESSFULLY!")
    print("=" * 70)

if __name__ == "__main__":
    run_tests()
