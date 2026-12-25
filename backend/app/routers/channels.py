"""
Channels Router: Channel profiles, coverage statistics, and visual breakdown.
"""

from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Any, Optional
from ..services.data_service import data_service
from ..models.schemas import ChannelSummary, ChannelDetail

router = APIRouter(prefix="/channels", tags=["Channels"])

@router.get("", response_model=List[ChannelSummary])
def list_channels(
    language: Optional[str] = Query(None, description="Filter channels by language ('en' or 'kn')")
):
    manifest = data_service.get_manifest()
    bias_data = data_service.get_bias_index().get("overall_channel_rankings", [])
    bias_map = {r["channel"].lower(): r for r in bias_data}
    airtime_data = data_service.get_visual_airtime().get("channel_aggregates", {})
    clusters = data_service.get_story_clusters().get("cluster_profiles", {})
    
    ch_clusters = {}
    for c_id, prof in clusters.items():
        for m in prof["member_channels"]:
            ch_clusters[m.lower()] = prof["profile_name"]
            
    channels_map = {}
    for m in manifest:
        ch = m["channel"].lower()
        lang = m["language"]
        if language and lang != language:
            continue
            
        if ch not in channels_map:
            channels_map[ch] = {
                "channel_id": ch,
                "channel_name": ch,
                "language": lang,
                "total_clips": 0,
            }
        channels_map[ch]["total_clips"] += 1
        
    result = []
    for ch, data in channels_map.items():
        b_info = bias_map.get(ch, {})
        air_info = airtime_data.get(ch, {})
        result.append(ChannelSummary(
            channel_id=data["channel_id"],
            channel_name=data["channel_name"],
            language=data["language"],
            total_clips=data["total_clips"],
            total_airtime_sec=air_info.get("total_airtime_sec", 0.0),
            bias_index=b_info.get("bias_index", 0.15),
            factual_adherence_percent=b_info.get("factual_adherence_percent", 75.0),
            cluster_group=ch_clusters.get(ch, "Standard Broadcast")
        ))
        
    return sorted(result, key=lambda x: x.bias_index)

@router.get("/{channel_id}", response_model=ChannelDetail)
def get_channel_detail(channel_id: str):
    ch_clean = channel_id.lower().strip()
    manifest = data_service.get_manifest()
    matching_clips = [m for m in manifest if m["channel"].lower() == ch_clean]
    if not matching_clips:
        raise HTTPException(status_code=404, detail=f"Channel '{channel_id}' not found.")
        
    bias_data = data_service.get_bias_index().get("overall_channel_rankings", [])
    b_info = next((r for r in bias_data if r["channel"].lower() == ch_clean), {})
    
    air_data = data_service.get_visual_airtime().get("channel_aggregates", {}).get(ch_clean, {})
    framing_data = data_service.get_framing_scores().get(ch_clean, {})
    
    covered_events = sorted(list(set(m["event"] for m in matching_clips)))
    
    return ChannelDetail(
        channel_name=ch_clean,
        language=matching_clips[0]["language"],
        country="India",
        total_clips=len(matching_clips),
        total_airtime_sec=air_data.get("total_airtime_sec", 0.0),
        shot_type_percentages={
            "close_up": air_data.get("close_up_percentage", 35.0),
            "wide_shot": air_data.get("wide_percentage", 45.0),
            "reaction_shot": air_data.get("reaction_percentage", 20.0)
        },
        bias_index_details=b_info,
        primary_blame_targets=framing_data.get("primary_blame_targets", []),
        primary_sympathy_targets=framing_data.get("primary_sympathy_targets", []),
        covered_events=covered_events
    )
