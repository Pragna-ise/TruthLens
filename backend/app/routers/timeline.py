"""
Timeline Router: Serves chronological news event timelines and broadcast coverage distribution.
"""

from fastapi import APIRouter, Query
from typing import List, Dict, Any, Optional
from ..services.data_service import data_service

router = APIRouter(prefix="/timeline", tags=["Timeline"])

@router.get("")
def get_timeline(
    event: Optional[str] = Query(None, description="Filter timeline by event"),
    channel: Optional[str] = Query(None, description="Filter timeline by channel")
):
    manifest = data_service.get_manifest()
    
    events_timeline = []
    for m in manifest:
        ev = m["event"]
        ch = m["channel"]
        if event and ev.lower() != event.lower():
            continue
        if channel and ch.lower() != channel.lower():
            continue
            
        events_timeline.append({
            "clip_id": m["clip_id"],
            "event": ev,
            "channel": ch,
            "language": m["language"],
            "date": m.get("date_collected", "2026-08-17"),
            "duration_sec": float(m.get("duration", 0.0)),
            "title": m.get("title", "")
        })
        
    sorted_timeline = sorted(events_timeline, key=lambda x: (x["date"], x["event"], x["channel"]))
    
    # Chronological summary groups
    date_groups = {}
    for item in sorted_timeline:
        d = item["date"]
        if d not in date_groups:
            date_groups[d] = {"date": d, "total_broadcasts": 0, "events": set(), "channels": set(), "items": []}
        date_groups[d]["total_broadcasts"] += 1
        date_groups[d]["events"].add(item["event"])
        date_groups[d]["channels"].add(item["channel"])
        date_groups[d]["items"].append(item)
        
    summary_list = []
    for d, g in date_groups.items():
        summary_list.append({
            "date": d,
            "total_broadcasts": g["total_broadcasts"],
            "unique_events_covered": len(g["events"]),
            "events": sorted(list(g["events"])),
            "channels": sorted(list(g["channels"])),
            "broadcasts": g["items"]
        })
        
    return {
        "total_timeline_events": len(sorted_timeline),
        "chronological_series": summary_list
    }
