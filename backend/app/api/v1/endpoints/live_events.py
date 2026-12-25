"""
TruthLens 2.5 Real-Time SSE Stream & Bounded Fallback Polling Endpoints (Part 3)
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import StreamingResponse

from ....services.live_event_bus import live_event_bus
from .auth import get_optional_current_user

router = APIRouter(prefix="/live")


def _format_sse(event: Dict[str, Any]) -> str:
    data = json.dumps(event, ensure_ascii=False)
    return f"id: {event['seq']}\nevent: {event['event_type']}\ndata: {data}\n\n"


@router.get("/events", summary="Server-Sent Events (SSE) real-time live news & verification stream")
async def stream_live_events(
    request: Request,
    after_seq: int = Query(default=0, ge=0),
    last_event_id: Optional[str] = Header(default=None, alias="Last-Event-ID"),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
):
    include_reviewer = bool(user is not None)
    start_seq = after_seq
    if last_event_id and last_event_id.isdigit():
        start_seq = max(start_seq, int(last_event_id))

    loop = asyncio.get_running_loop()
    queue = live_event_bus.subscribe(loop, include_reviewer=include_reviewer)

    async def event_generator():
        try:
            # 1. Immediate connected handshake event
            init_payload = {
                "seq": live_event_bus.get_latest_seq(),
                "id": "HANDSHAKE",
                "event_type": "connected",
                "payload": {"status": "live", "reviewer_channel": include_reviewer},
            }
            yield _format_sse(init_payload)

            # 2. Replay missed events since Last-Event-ID / after_seq
            if start_seq > 0:
                missed = live_event_bus.get_events_since(start_seq, limit=50, include_reviewer=include_reviewer)
                for ev in missed:
                    yield _format_sse(ev)

            # 3. Live push loop with heartbeat keepalive
            while True:
                if await request.is_disconnected():
                    break
                try:
                    ev = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield _format_sse(ev)
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            live_event_bus.unsubscribe(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/events/recent", summary="Bounded fallback polling endpoint for live events since a sequence number")
def get_recent_events(
    after_seq: int = Query(default=0, ge=0),
    limit: int = Query(default=40, ge=1, le=100),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    include_reviewer = bool(user is not None)
    events = live_event_bus.get_events_since(after_seq=after_seq, limit=limit, include_reviewer=include_reviewer)
    return {
        "events": events,
        "latest_seq": live_event_bus.get_latest_seq(),
        "stream_status": live_event_bus.get_status(),
    }
