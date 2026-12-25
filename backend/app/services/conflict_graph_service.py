"""
TruthLens 2.0 Innovation 1: Evidence Conflict Graph Service (Part 9)
--------------------------------------------------------------------
Constructs a genuine NetworkX directed graph linking:
  - Claims
  - Publishers / Sources
  - Evidence Passages
  - Primary Document Lineage Roots (tracking syndicated / repeated sources)
  - Shared Entities (People, Organizations, Locations, Events)

Typed Edges:
  - SUPPORTS
  - CONTRADICTS
  - ADDS_CONTEXT
  - OUTDATED_FOR
  - PUBLISHED_BY
  - CITES_SAME_ORIGIN
  - MENTIONS
"""

from __future__ import annotations

from typing import Any, Dict, List
import networkx as nx


class ConflictGraphService:
    """Builds structured Evidence Conflict Graphs and computes conflict/independence topology."""

    def build_graph(
        self,
        investigation_id: str,
        evaluated_claims: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        G = nx.DiGraph()

        def _add_node(node_id: str, label: str, node_type: str, meta: Dict[str, Any] | None = None):
            if not G.has_node(node_id):
                G.add_node(
                    node_id,
                    id=node_id,
                    label=label,
                    node_type=node_type,
                    metadata=meta or {},
                )

        conflict_edges = 0
        support_edges = 0
        context_edges = 0
        outdated_edges = 0
        shared_origin_edges = 0

        for clm in evaluated_claims:
            clm_id = f"claim_{clm['claim_index']}"
            clm_text = clm["text"]
            _add_node(
                clm_id,
                clm_text[:72] + ("..." if len(clm_text) > 72 else ""),
                "claim",
                {"verdict": clm["verdict"], "language": clm.get("language", "en")},
            )

            # Entities mentioned by the claim
            ents = clm.get("entities") or {}
            for ent_type, key in (("organization", "organizations"), ("location", "locations"), ("event", "events"), ("person", "people")):
                for ent_name in (ents.get(key) or [])[:4]:
                    ent_id = f"ent_{ent_type}_{ent_name.lower().replace(' ', '_')}"
                    _add_node(ent_id, ent_name, ent_type, {"entity_type": ent_type})
                    G.add_edge(clm_id, ent_id, relation="MENTIONS", label="mentions")

            lineage_roots: Dict[str, str] = {}
            for ev in clm.get("evaluated_evidence") or []:
                ev_id = f"ev_{ev['passage_id']}"
                pub_name = ev.get("publisher") or "Unknown Publisher"
                pub_id = f"src_{pub_name.lower().replace(' ', '_')[:32]}"
                stance = ev.get("stance", "adds_context")
                temporal_status = (ev.get("temporal_check") or {}).get("temporal_status", "aligned")

                _add_node(
                    ev_id,
                    f"{ev['passage_id']} ({ev.get('publication_date') or 'undated'})",
                    "evidence",
                    {
                        "publisher": pub_name,
                        "source_category": ev.get("source_category"),
                        "source_url": ev.get("source_url"),
                        "stance": stance,
                        "relevance_score": (ev.get("scores") or {}).get("rerank_score"),
                        "is_independent": ev.get("is_independent_source", True),
                        "excerpt": (ev.get("excerpt") or "")[:200],
                    },
                )
                _add_node(
                    pub_id,
                    pub_name,
                    "source",
                    {
                        "source_category": ev.get("source_category"),
                        "category_label": ev.get("category_label"),
                        "source_url": ev.get("source_url"),
                    },
                )
                G.add_edge(ev_id, pub_id, relation="PUBLISHED_BY", label="published by")

                if temporal_status in ("outdated_or_recycled", "year_mismatch"):
                    G.add_edge(ev_id, clm_id, relation="OUTDATED_FOR", label="outdated / temporal mismatch")
                    outdated_edges += 1
                elif stance == "supports":
                    G.add_edge(ev_id, clm_id, relation="SUPPORTS", label="supports")
                    support_edges += 1
                elif stance == "contradicts":
                    G.add_edge(ev_id, clm_id, relation="CONTRADICTS", label="contradicts")
                    conflict_edges += 1
                else:
                    G.add_edge(ev_id, clm_id, relation="ADDS_CONTEXT", label="adds context")
                    context_edges += 1

                # Track shared origin / syndication lineage
                cluster_id = ev.get("lineage_cluster_id")
                if cluster_id:
                    if cluster_id not in lineage_roots:
                        lineage_roots[cluster_id] = ev_id
                    elif lineage_roots[cluster_id] != ev_id:
                        G.add_edge(
                            ev_id,
                            lineage_roots[cluster_id],
                            relation="CITES_SAME_ORIGIN",
                            label=ev.get("duplication_reason") or "same origin",
                        )
                        shared_origin_edges += 1

        nodes = [dict(data) for _, data in G.nodes(data=True)]
        edges = [
            {
                "source": u,
                "target": v,
                "relation": d.get("relation", "RELATED"),
                "label": d.get("label", ""),
            }
            for u, v, d in G.edges(data=True)
        ]

        has_conflict = support_edges > 0 and conflict_edges > 0
        meaningful_for_visual = len([n for n in nodes if n["node_type"] == "evidence"]) >= 1

        return {
            "investigation_id": investigation_id,
            "has_meaningful_graph": meaningful_for_visual,
            "summary": {
                "total_nodes": len(nodes),
                "total_edges": len(edges),
                "supporting_links": support_edges,
                "contradicting_links": conflict_edges,
                "context_links": context_edges,
                "outdated_links": outdated_edges,
                "shared_origin_links": shared_origin_edges,
                "evidence_conflict_detected": has_conflict,
            },
            "nodes": nodes,
            "edges": edges,
        }


conflict_graph_service = ConflictGraphService()
