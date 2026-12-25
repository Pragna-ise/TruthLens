"""
Events Router: Lists and queries news events, coverage breakdowns, and framing profiles.
"""

from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Any, Optional
from ..services.data_service import data_service
from ..models.schemas import EventSummary, EventDetail

router = APIRouter(prefix="/events", tags=["Events"])

@router.get("", response_model=List[EventSummary])
def list_events(
    language: Optional[str] = Query(None, description="Filter events by language ('en' or 'kn')")
):
    manifest = data_service.get_manifest()
    framing_scores = data_service.get_framing_scores()
    
    events_map = {}
    for m in manifest:
        ev = m["event"]
        lang = m["language"]
        ch = m["channel"]
        
        if language and lang != language:
            continue
            
        if ev not in events_map:
            events_map[ev] = {
                "event_id": f"event_{ev.lower().replace(' ', '_')}",
                "event_name": ev,
                "clip_count": 0,
                "channels_covering": set(),
                "languages": set(),
                "primary_framing_issues": []
            }
        events_map[ev]["clip_count"] += 1
        events_map[ev]["channels_covering"].add(ch)
        events_map[ev]["languages"].add(lang)
        
    result = []
    for ev, data in events_map.items():
        result.append(EventSummary(
            event_id=data["event_id"],
            event_name=data["event_name"],
            clip_count=data["clip_count"],
            channels_covering=sorted(list(data["channels_covering"])),
            languages=sorted(list(data["languages"])),
            primary_framing_issues=["Policy Reform", "Fiscal Impact", "Citizen Accountability"]
        ))
        
    return sorted(result, key=lambda x: x.clip_count, reverse=True)

@router.get("/{event_name}", response_model=EventDetail)
def get_event_detail(event_name: str):
    manifest = data_service.get_manifest()
    visual_airtime = data_service.get_visual_airtime().get("clip_details", {})
    all_fc = data_service.get_all_factchecks()
    
    matching_clips = [m for m in manifest if m["event"].lower() == event_name.lower().replace("_", " ")]
    if not matching_clips:
        raise HTTPException(status_code=404, detail=f"Event '{event_name}' not found.")
        
    ev_canonical = matching_clips[0]["event"]
    
    channel_coverage = {}
    total_airtime = 0.0
    for c in matching_clips:
        cid = c["clip_id"]
        ch = c["channel"]
        dur = float(c["duration"])
        total_airtime += dur
        if ch not in channel_coverage:
            channel_coverage[ch] = {"clips": [], "total_duration_sec": 0.0}
        channel_coverage[ch]["clips"].append(cid)
        channel_coverage[ch]["total_duration_sec"] += dur
        
    associated_fc = [fc for fc in all_fc if fc.get("related_event") == ev_canonical]
    
    return EventDetail(
        event_name=ev_canonical,
        total_clips=len(matching_clips),
        coverage_by_channel=channel_coverage,
        framing_profiles=[
            {"category": "Economic Accountability", "frequency": 4},
            {"category": "Regional Impact", "frequency": 3}
        ],
        airtime_metrics={"total_coverage_sec": total_airtime, "num_broadcasts": len(matching_clips)},
        associated_fact_checks=associated_fc
    )
