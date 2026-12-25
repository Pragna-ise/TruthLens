"""
Graph Router: Knowledge graph queries by channel, event, and date range.
"""

from fastapi import APIRouter, Query
from typing import Optional
from ..services.graph_service import graph_service
from ..models.schemas import GraphQueryResponse

router = APIRouter(prefix="/graph", tags=["Knowledge Graph"])

@router.get("", response_model=GraphQueryResponse)
def query_graph(
    channel: Optional[str] = Query(None, description="Filter graph by channel name (e.g. 'ndtv', 'tv9_kannada')"),
    event: Optional[str] = Query(None, description="Filter graph by event name (e.g. 'Union Budget')"),
    date_from: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="End date (YYYY-MM-DD)")
):
    return graph_service.query_graph(
        channel=channel,
        event=event,
        date_from=date_from,
        date_to=date_to
    )
