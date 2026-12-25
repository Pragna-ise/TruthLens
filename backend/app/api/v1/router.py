"""
API v1 Router Aggregator for TruthLens 2.1
"""

from fastapi import APIRouter
from .endpoints import (
    audit,
    auth,
    community,
    dashboard,
    deepfake,
    dna,
    emotion,
    evidence,
    forensics,
    history,
    investigate,
    kannada,
    live_events,
    media,
    multimodal,
    news,
    privacy,
    safety,
    sources,
    system,
    verify,
)

api_v1_router = APIRouter(prefix="/api/v1")

# Core TruthLens 2.2 Unified Investigation, Intelligence, Verification, Live News, Forensics, Emotion & Privacy
api_v1_router.include_router(investigate.router, tags=["Unified Start Investigation"])
api_v1_router.include_router(multimodal.router, tags=["Unified Multimodal Verification"])
api_v1_router.include_router(sources.router, tags=["Source Management"])
api_v1_router.include_router(live_events.router, tags=["Real-Time SSE Live Events"])
api_v1_router.include_router(community.router, tags=["Community Signal"])
api_v1_router.include_router(dna.router, tags=["Information DNA Provenance"])
api_v1_router.include_router(evidence.router, tags=["Unified Evidence Explorer"])
api_v1_router.include_router(dashboard.router, tags=["Intelligence Dashboard"])
api_v1_router.include_router(verify.router, tags=["Verification & Reports"])
api_v1_router.include_router(news.router, tags=["Live News Intelligence"])
api_v1_router.include_router(deepfake.router, tags=["Deepfake & Visual Forensics"])
api_v1_router.include_router(emotion.router, tags=["Emotion Intelligence"])
api_v1_router.include_router(media.router, tags=["Multimodal Media & Jobs"])
api_v1_router.include_router(history.router, prefix="/history", tags=["Investigation History"])
api_v1_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_v1_router.include_router(privacy.router, tags=["Privacy, Retention & Monitoring"])
api_v1_router.include_router(system.router, prefix="/system", tags=["System Health & Methodology"])

# Repaired v1 Compatibility Routes (Zero Simulated Data)
api_v1_router.include_router(audit.router, prefix="/audit", tags=["Broadcast Audit"])
api_v1_router.include_router(safety.router, prefix="/safety", tags=["Public Incident Verification"])
api_v1_router.include_router(forensics.router, prefix="/forensics", tags=["Multimodal Capabilities"])
api_v1_router.include_router(kannada.router, prefix="/kannada", tags=["Kannada Language Engine"])
