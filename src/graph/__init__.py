"""
NarrativeFlux Knowledge Graph Package (Phase 5)
Constructs multi-relational broadcast graphs:
(:Channel)-[:COVERED]->(:Event)-[:FRAMED_AS]->(:FrameType)
With timestamps, airtime metrics, blame/sympathy targets, and Neo4j Cypher exports.
"""

from .graph_builder import build_knowledge_graph
from .cypher_generator import export_neo4j_cypher

__all__ = [
    "build_knowledge_graph",
    "export_neo4j_cypher"
]
