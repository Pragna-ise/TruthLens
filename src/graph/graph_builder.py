"""
Knowledge Graph Builder for NarrativeFlux
Constructs multi-relational NetworkX graph and structured JSON:
(:Channel) -> [:COVERED] -> (:Event) -> [:FRAMED_AS] -> (:FrameType)
             -> [:ATTRIBUTES_BLAME] -> (:TargetEntity)
             -> [:EXPRESSES_SYMPATHY] -> (:TargetEntity)
"""

import csv
import json
import networkx as nx
from pathlib import Path
from typing import Dict, Any, List, Tuple

def build_knowledge_graph(
    manifest_csv: Path,
    framing_csv: Path,
    airtime_json: Path,
    output_json_path: Path
) -> Tuple[nx.DiGraph, Dict[str, Any]]:
    """
    Builds structured multi-relational knowledge graph from manifest, framing labels, and airtime tracking.
    """
    output_json_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(manifest_csv, "r", encoding="utf-8") as f:
        manifest_rows = {r["clip_id"]: r for r in csv.DictReader(f)}
        
    with open(framing_csv, "r", encoding="utf-8") as f:
        framing_rows = list(csv.DictReader(f))
        
    airtime_data = {}
    if airtime_json.exists():
        with open(airtime_json, "r", encoding="utf-8") as f:
            airtime_data = json.load(f).get("clip_details", {})
            
    G = nx.DiGraph()
    
    nodes_dict = {
        "channels": {},
        "events": {},
        "frametypes": {},
        "entities": {}
    }
    
    edges_list = []
    
    for r in framing_rows:
        clip_id = r["clip_id"]
        m_row = manifest_rows.get(clip_id, {})
        air_row = airtime_data.get(clip_id, {})
        
        channel_name = r["channel"]
        lang = r["language"]
        event_name = r["event"]
        frame_type_name = f"{event_name}_Frame_{r['blame_target'][:15].strip()}"
        blame_target = r["blame_target"]
        sympathy_target = r["sympathy_target"]
        
        # 1. Channel Node
        ch_node_id = f"Channel_{channel_name}"
        if ch_node_id not in G:
            G.add_node(ch_node_id, type="Channel", name=channel_name, language=lang, country="India")
            nodes_dict["channels"][channel_name] = {
                "id": ch_node_id, "name": channel_name, "language": lang, "country": "India"
            }
            
        # 2. Event Node
        ev_node_id = f"Event_{event_name.replace(' ', '_')}"
        if ev_node_id not in G:
            G.add_node(ev_node_id, type="Event", name=event_name)
            nodes_dict["events"][event_name] = {
                "id": ev_node_id, "name": event_name
            }
            
        # 3. FrameType Node
        ft_node_id = f"FrameType_{frame_type_name.replace(' ', '_')}"
        if ft_node_id not in G:
            G.add_node(
                ft_node_id,
                type="FrameType",
                name=frame_type_name,
                problem=r["problem_definition"],
                cause=r["causal_attribution"],
                moral=r["moral_evaluation"],
                treatment=r["treatment_recommendation"]
            )
            nodes_dict["frametypes"][frame_type_name] = {
                "id": ft_node_id,
                "name": frame_type_name,
                "problem": r["problem_definition"],
                "cause": r["causal_attribution"],
                "moral": r["moral_evaluation"],
                "treatment": r["treatment_recommendation"]
            }
            
        # 4. Target Entity Nodes
        blame_node_id = f"Entity_{blame_target.replace(' ', '_')}"
        if blame_node_id not in G:
            G.add_node(blame_node_id, type="TargetEntity", name=blame_target, role="BlameTarget")
            nodes_dict["entities"][blame_target] = {"id": blame_node_id, "name": blame_target, "role": "BlameTarget"}
            
        sympathy_node_id = f"Entity_{sympathy_target.replace(' ', '_')}"
        if sympathy_node_id not in G:
            G.add_node(sympathy_node_id, type="TargetEntity", name=sympathy_target, role="SympathyTarget")
            nodes_dict["entities"][sympathy_target] = {"id": sympathy_node_id, "name": sympathy_target, "role": "SympathyTarget"}

        # Edge 1: Channel -> Event
        duration = float(m_row.get("duration", 0.0))
        date_col = m_row.get("date_collected", "2026-08-17")
        air_break = air_row.get("airtime_breakdown_sec", {"close_up": 0, "wide_shot": 0, "reaction_shot": 0})
        
        G.add_edge(
            ch_node_id, ev_node_id,
            relation="COVERED",
            clip_id=clip_id,
            duration=duration,
            timestamp=date_col,
            airtime_close_up=air_break.get("close_up", 0.0),
            airtime_wide=air_break.get("wide_shot", 0.0)
        )
        edges_list.append({
            "source": ch_node_id, "target": ev_node_id, "type": "COVERED",
            "properties": {
                "clip_id": clip_id, "duration": duration, "timestamp": date_col,
                "airtime_close_up": air_break.get("close_up", 0.0), "airtime_wide": air_break.get("wide_shot", 0.0)
            }
        })
        
        # Edge 2: Event -> FrameType
        G.add_edge(
            ev_node_id, ft_node_id,
            relation="FRAMED_AS",
            clip_id=clip_id,
            channel=channel_name
        )
        edges_list.append({
            "source": ev_node_id, "target": ft_node_id, "type": "FRAMED_AS",
            "properties": {"clip_id": clip_id, "channel": channel_name}
        })
        
        # Edge 3: Channel -> Blame Entity
        G.add_edge(ch_node_id, blame_node_id, relation="ATTRIBUTES_BLAME", clip_id=clip_id, event=event_name)
        edges_list.append({
            "source": ch_node_id, "target": blame_node_id, "type": "ATTRIBUTES_BLAME",
            "properties": {"clip_id": clip_id, "event": event_name}
        })
        
        # Edge 4: Channel -> Sympathy Entity
        G.add_edge(ch_node_id, sympathy_node_id, relation="EXPRESSES_SYMPATHY", clip_id=clip_id, event=event_name)
        edges_list.append({
            "source": ch_node_id, "target": sympathy_node_id, "type": "EXPRESSES_SYMPATHY",
            "properties": {"clip_id": clip_id, "event": event_name}
        })

    graph_data = {
        "metadata": {
            "total_nodes": G.number_of_nodes(),
            "total_edges": G.number_of_edges(),
            "num_channels": len(nodes_dict["channels"]),
            "num_events": len(nodes_dict["events"]),
            "num_frametypes": len(nodes_dict["frametypes"]),
            "num_entities": len(nodes_dict["entities"])
        },
        "nodes": nodes_dict,
        "edges": edges_list
    }
    
    with open(output_json_path, "w", encoding="utf-8") as f:
        json.dump(graph_data, f, ensure_ascii=False, indent=2)
        
    print(f"[Knowledge Graph] Built graph with {G.number_of_nodes()} nodes and {G.number_of_edges()} edges -> {output_json_path.name}")
    return G, graph_data
