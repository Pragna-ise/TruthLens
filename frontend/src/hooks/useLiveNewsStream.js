import { useEffect, useRef, useState } from 'react';
import { API_BASE, fetchRecentLiveEvents } from '../services/api';

/**
 * TruthLens 2.5 Real-Time Live Stream Hook (Part 3)
 * -------------------------------------------------
 * - Primary transport: Server-Sent Events (SSE) via EventSource (`/api/v1/live/events`).
 * - Bounded fallback polling: `/api/v1/live/events/recent` when SSE drops or is unsupported.
 * - Deduplicates events by ID and tracks `lastSeq` across reconnects.
 * - Reports honest connection state: 'live' ONLY when genuinely connected, 'reconnecting', or 'offline'.
 */
export function useLiveNewsStream({ onEvent, enabled = true, fallbackPollMs = 15000 } = {}) {
  const [connectionState, setConnectionState] = useState(enabled ? 'reconnecting' : 'offline');
  const [lastUpdateAt, setLastUpdateAt] = useState(null);
  const [newEventsCount, setNewEventsCount] = useState(0);

  const onEventRef = useRef(onEvent);
  onEventRef.current = onEvent;

  const lastSeqRef = useRef(0);
  const seenIdsRef = useRef(new Set());
  const retryDelayRef = useRef(1500);

  useEffect(() => {
    if (!enabled) {
      setConnectionState('offline');
      return undefined;
    }

    let closed = false;
    let es = null;
    let reconnectTimer = null;
    let pollTimer = null;

    const dispatchIncoming = (ev) => {
      if (!ev || !ev.id) return;
      if (ev.id !== 'HANDSHAKE' && seenIdsRef.current.has(ev.id)) {
        return; // Duplicate event prevention
      }
      if (ev.id !== 'HANDSHAKE') {
        seenIdsRef.current.add(ev.id);
        if (seenIdsRef.current.size > 400) {
          // Bound memory footprint
          const first = seenIdsRef.current.values().next().value;
          seenIdsRef.current.delete(first);
        }
      }
      if (typeof ev.seq === 'number' && ev.seq > lastSeqRef.current) {
        lastSeqRef.current = ev.seq;
      }
      if (ev.event_type !== 'connected') {
        setLastUpdateAt(ev.created_at || new Date().toISOString());
        setNewEventsCount((c) => c + 1);
      }
      if (onEventRef.current) {
        onEventRef.current(ev);
      }
    };

    const startFallbackPoll = () => {
      if (pollTimer || closed) return;
      pollTimer = setInterval(async () => {
        if (closed) return;
        try {
          const res = await fetchRecentLiveEvents(lastSeqRef.current);
          if (typeof res.latest_seq === 'number' && res.latest_seq > lastSeqRef.current) {
            lastSeqRef.current = res.latest_seq;
          }
          (res.events || []).forEach(dispatchIncoming);
          setConnectionState((prev) => (prev === 'live' ? 'live' : 'reconnecting'));
        } catch {
          setConnectionState('offline');
        }
      }, fallbackPollMs);
    };

    const stopFallbackPoll = () => {
      if (pollTimer) {
        clearInterval(pollTimer);
        pollTimer = null;
      }
    };

    const connectSse = () => {
      if (closed) return;
      if (typeof window === 'undefined' || typeof window.EventSource === 'undefined') {
        setConnectionState('reconnecting');
        startFallbackPoll();
        return;
      }
      try {
        const url = `${API_BASE}/api/v1/live/events?after_seq=${lastSeqRef.current}`;
        es = new window.EventSource(url);

        const handleTyped = (e) => {
          try {
            const parsed = JSON.parse(e.data);
            dispatchIncoming(parsed);
          } catch {
            // Ignore malformed keepalive frames
          }
        };

        es.onopen = () => {
          if (closed) return;
          retryDelayRef.current = 1500;
          setConnectionState('live');
          stopFallbackPoll();
        };

        for (const evName of [
          'connected',
          'article_ingested',
          'article_updated',
          'article_verified',
          'source_health_changed',
          'community_activity_notice',
          'community_report_received',
          'community_match_discovered',
        ]) {
          es.addEventListener(evName, handleTyped);
        }

        es.onerror = () => {
          if (closed) return;
          if (es) {
            es.close();
            es = null;
          }
          setConnectionState('reconnecting');
          startFallbackPoll();
          const waitMs = Math.min(20000, retryDelayRef.current);
          retryDelayRef.current = Math.min(20000, Math.round(retryDelayRef.current * 1.7));
          reconnectTimer = setTimeout(connectSse, waitMs);
        };
      } catch {
        setConnectionState('offline');
        startFallbackPoll();
      }
    };

    connectSse();

    return () => {
      closed = true;
      if (es) es.close();
      if (reconnectTimer) clearTimeout(reconnectTimer);
      stopFallbackPoll();
    };
  }, [enabled, fallbackPollMs]);

  const resetNewCount = () => setNewEventsCount(0);

  return { connectionState, lastUpdateAt, newEventsCount, resetNewCount };
}
