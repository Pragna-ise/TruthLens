"""
Graph Service for Querying Knowledge Graph Entities & Relations
Supports filtering by channel, event, and date ranges.
"""

from typing import Dict, Any, List, Optional
from .data_service import data_service

class GraphService:
    def query_graph(
        self,
        channel: Optional[str] = None,
        event: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Filters the Knowledge Graph nodes and edges based on query parameters.
        """
        kg = data_service.get_knowledge_graph()
        if not kg:
            return {"total_nodes": 0, "total_edges": 0, "nodes": [], "edges": []}
            
        all_nodes_dict = kg.get("nodes", {})
        all_edges = kg.get("edges", [])
        
        filtered_edges = []
        node_ids_in_edges = set()
        
        for e in all_edges:
            src = e["source"]
            tgt = e["target"]
            props = e.get("properties", {})
            
            # Channel filter
            if channel:
                ch_clean = channel.lower().strip()
                if not (ch_clean in src.lower() or ch_clean in tgt.lower() or props.get("channel", "").lower() == ch_clean):
                    continue
                    
            # Event filter
            if event:
                ev_clean = event.lower().strip()
                if not (ev_clean in src.lower() or ev_clean in tgt.lower() or props.get("event", "").lower() == ev_clean):
                    continue
                    
            # Date filter
            ts = props.get("timestamp")
            if ts:
                if date_from and ts < date_from:
                    continue
                if date_to and ts > date_to:
                    continue
                    
            filtered_edges.append(e)
            node_ids_in_edges.add(src)
            node_ids_in_edges.add(tgt)
            
        # Collect matched nodes
        flattened_nodes = []
        for cat, ndict in all_nodes_dict.items():
            for name, nprops in ndict.items():
                n_id = nprops.get("id")
                if not filtered_edges or n_id in node_ids_in_edges:
                    flattened_nodes.append({
                        "id": n_id,
                        "category": cat,
                        "label": name,
                        "properties": nprops
                    })
                    
        return {
            "total_nodes": len(flattened_nodes),
            "total_edges": len(filtered_edges),
            "nodes": flattened_nodes,
            "edges": filtered_edges
        }

graph_service = GraphService()
