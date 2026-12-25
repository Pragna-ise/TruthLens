"""
TruthLens 2.5 Live Event Bus (Part 3 — Real-Time SSE & Bounded Fallback Polling)
--------------------------------------------------------------------------------
Persists ordered live notifications in `live_events` (supporting `Last-Event-ID` replay,
duplicate prevention, and bounded fallback polling) and fans out instant notifications to
connected Server-Sent Events (SSE) subscribers without leaking private community metadata.
"""

from __future__ import annotations

import asyncio
import json
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from ..db.database import TruthLensDatabase, db


class LiveEventBus:
    """Thread-safe durable event bus supporting SSE streaming and fallback polling."""

    def __init__(self, database: Optional[TruthLensDatabase] = None):
        self.db = database or db
        self._lock = threading.Lock()
        self._subscribers: List[Tuple[asyncio.AbstractEventLoop, asyncio.Queue, bool]] = []
        self._total_published = 0

    def publish(
        self,
        event_type: str,
        payload: Dict[str, Any],
        scope: str = "public",
    ) -> Dict[str, Any]:
        """Persist event to SQLite/PostgreSQL and broadcast to all live SSE subscribers."""
        ev_id = f"EVT-{uuid.uuid4().hex[:12].upper()}"
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO live_events (id, event_type, scope, payload_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (ev_id, event_type, scope, json.dumps(payload, ensure_ascii=False), now_iso),
            )
            seq = int(cur.lastrowid or 0)

        event = {
            "seq": seq,
            "id": ev_id,
            "event_type": event_type,
            "scope": scope,
            "payload": payload,
            "created_at": now_iso,
        }
        with self._lock:
            self._total_published += 1
            active = list(self._subscribers)

        for loop, queue, include_reviewer in active:
            if scope == "reviewer" and not include_reviewer:
                continue
            try:
                loop.call_soon_threadsafe(self._safe_put, queue, event)
            except Exception:
                pass
        return event

    @staticmethod
    def _safe_put(queue: asyncio.Queue, item: Dict[str, Any]) -> None:
        if queue.full():
            try:
                queue.get_nowait()
            except Exception:
                pass
        try:
            queue.put_nowait(item)
        except Exception:
            pass

    def subscribe(self, loop: asyncio.AbstractEventLoop, include_reviewer: bool = False) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=100)
        with self._lock:
            self._subscribers.append((loop, q, include_reviewer))
        return q

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        with self._lock:
            self._subscribers = [s for s in self._subscribers if s[1] is not queue]

    def get_events_since(
        self,
        after_seq: int = 0,
        limit: int = 50,
        include_reviewer: bool = False,
    ) -> List[Dict[str, Any]]:
        limit = max(1, min(200, limit))
        scope_clause = "" if include_reviewer else "AND scope = 'public'"
        with self.db.connection() as conn:
            rows = conn.execute(
                f"""
                SELECT seq, id, event_type, scope, payload_json, created_at
                FROM live_events
                WHERE seq > ? {scope_clause}
                ORDER BY seq ASC
                LIMIT ?
                """,
                (after_seq, limit),
            ).fetchall()
        out: List[Dict[str, Any]] = []
        for r in rows:
            out.append(
                {
                    "seq": int(r["seq"]),
                    "id": r["id"],
                    "event_type": r["event_type"],
                    "scope": r["scope"],
                    "payload": json.loads(r["payload_json"]),
                    "created_at": r["created_at"],
                }
            )
        return out

    def get_latest_seq(self) -> int:
        with self.db.connection() as conn:
            row = conn.execute("SELECT MAX(seq) AS m FROM live_events").fetchone()
        return int(row["m"] or 0) if row else 0

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            subs = len(self._subscribers)
        return {
            "transport": "SSE (Server-Sent Events) with bounded fallback polling",
            "active_sse_subscribers": subs,
            "latest_event_seq": self.get_latest_seq(),
            "published_since_boot": self._total_published,
        }


live_event_bus = LiveEventBus()
