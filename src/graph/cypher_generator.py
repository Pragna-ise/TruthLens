"""
Neo4j Cypher Import Script Generator
Generates clean, production-ready Cypher script (.cql) for loading the NarrativeFlux
Knowledge Graph into Neo4j with indices, constraints, nodes, and relationships.
"""

from pathlib import Path
from typing import Dict, Any

def export_neo4j_cypher(graph_data: Dict[str, Any], output_cql_path: Path):
    """
    Generates data/processed/neo4j_cypher_import.cql.
    """
    output_cql_path.parent.mkdir(parents=True, exist_ok=True)
    
    lines = [
        "// ====================================================================",
        "// NarrativeFlux Neo4j Knowledge Graph Import Script",
        "// Schema: (:Channel)-[:COVERED]->(:Event)-[:FRAMED_AS]->(:FrameType)",
        "//         (:Channel)-[:ATTRIBUTES_BLAME]->(:TargetEntity)",
        "//         (:Channel)-[:EXPRESSES_SYMPATHY]->(:TargetEntity)",
        "// ====================================================================\n",
        "// 1. Constraints & Unique Indexes",
        "CREATE CONSTRAINT channel_id_unique IF NOT EXISTS FOR (c:Channel) REQUIRE c.id IS UNIQUE;",
        "CREATE CONSTRAINT event_id_unique IF NOT EXISTS FOR (e:Event) REQUIRE e.id IS UNIQUE;",
        "CREATE CONSTRAINT frametype_id_unique IF NOT EXISTS FOR (f:FrameType) REQUIRE f.id IS UNIQUE;",
        "CREATE CONSTRAINT entity_id_unique IF NOT EXISTS FOR (en:TargetEntity) REQUIRE en.id IS UNIQUE;\n",
        "// 2. Create Channel Nodes"
    ]
    
    nodes = graph_data["nodes"]
    for ch_name, data in nodes["channels"].items():
        lines.append(
            f"MERGE (c:Channel {{id: '{data['id']}', name: '{data['name']}', language: '{data['language']}', country: '{data['country']}'}});"
        )
        
    lines.append("\n// 3. Create Event Nodes")
    for ev_name, data in nodes["events"].items():
        clean_ev = ev_name.replace("'", "\\'")
        lines.append(
            f"MERGE (e:Event {{id: '{data['id']}', name: '{clean_ev}'}});"
        )
        
    lines.append("\n// 4. Create FrameType Nodes")
    for ft_name, data in nodes["frametypes"].items():
        clean_ft = ft_name.replace("'", "\\'")
        clean_p = data["problem"].replace("'", "\\'")
        clean_c = data["cause"].replace("'", "\\'")
        clean_m = data["moral"].replace("'", "\\'")
        clean_t = data["treatment"].replace("'", "\\'")
        lines.append(
            f"MERGE (f:FrameType {{id: '{data['id']}', name: '{clean_ft}', problem: '{clean_p}', cause: '{clean_c}', moral: '{clean_m}', treatment: '{clean_t}'}});"
        )
        
    lines.append("\n// 5. Create TargetEntity Nodes")
    for ent_name, data in nodes["entities"].items():
        clean_ent = ent_name.replace("'", "\\'")
        lines.append(
            f"MERGE (en:TargetEntity {{id: '{data['id']}', name: '{clean_ent}', role: '{data['role']}'}});"
        )
        
    lines.append("\n// 6. Create Relationships")
    for edge in graph_data["edges"]:
        src = edge["source"]
        tgt = edge["target"]
        rel = edge["type"]
        props = edge.get("properties", {})
        
        prop_str_parts = []
        for k, v in props.items():
            if isinstance(v, str):
                clean_v = v.replace("'", "\\'")
                prop_str_parts.append(f"{k}: '{clean_v}'")
            else:
                prop_str_parts.append(f"{k}: {v}")
        prop_str = f" {{{', '.join(prop_str_parts)}}}" if prop_str_parts else ""
        
        lines.append(
            f"MATCH (s {{id: '{src}'}}), (t {{id: '{tgt}'}}) CREATE (s)-[:{rel}{prop_str}]->(t);"
        )
        
    with open(output_cql_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
        
    print(f"[Neo4j Cypher] Generated Cypher import script with {len(lines)} lines -> {output_cql_path.name}")
    return len(lines)
