"""
Node2Vec Graph Embedding Trainer
Generates biased random walks on the Knowledge Graph and learns 64-dimensional
dense node embeddings capturing channel-framing affinities.
"""

import json
import random
import torch
import torch.nn as nn
import networkx as nx
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Tuple

class SkipGramModel(nn.Module):
    def __init__(self, vocab_size: int, embedding_dim: int):
        super().__init__()
        self.in_embed = nn.Embedding(vocab_size, embedding_dim)
        self.out_embed = nn.Embedding(vocab_size, embedding_dim)
        
        nn.init.xavier_uniform_(self.in_embed.weight)
        nn.init.zeros_(self.out_embed.weight)
        
    def forward(self, target_nodes, context_nodes, neg_nodes):
        # Target: [B], Context: [B], Neg: [B, K]
        v_target = self.in_embed(target_nodes) # [B, D]
        u_context = self.out_embed(context_nodes) # [B, D]
        u_neg = self.out_embed(neg_nodes) # [B, K, D]
        
        pos_score = torch.sum(v_target * u_context, dim=1) # [B]
        pos_loss = -torch.log(torch.sigmoid(pos_score) + 1e-9)
        
        neg_score = torch.bmm(u_neg, v_target.unsqueeze(2)).squeeze(2) # [B, K]
        neg_loss = -torch.sum(torch.log(torch.sigmoid(-neg_score) + 1e-9), dim=1)
        
        return torch.mean(pos_loss + neg_loss)

def generate_random_walks(
    G: nx.Graph,
    num_walks: int = 15,
    walk_length: int = 20,
    p: float = 1.0,
    q: float = 1.0
) -> List[List[str]]:
    """
    Generates random walks across all nodes in graph G.
    """
    nodes = list(G.nodes())
    walks = []
    
    for _ in range(num_walks):
        random.shuffle(nodes)
        for node in nodes:
            walk = [node]
            curr = node
            for _ in range(walk_length - 1):
                neighbors = list(G.neighbors(curr))
                if not neighbors:
                    break
                curr = random.choice(neighbors)
                walk.append(curr)
            walks.append(walk)
            
    return walks

def train_node2vec_embeddings(
    G_directed: nx.DiGraph,
    output_dir: Path,
    embedding_dim: int = 64,
    num_walks: int = 20,
    walk_length: int = 25,
    window_size: int = 5,
    neg_samples: int = 5,
    epochs: int = 15,
    lr: float = 0.025
) -> Tuple[Dict[str, List[float]], torch.Tensor]:
    """
    Trains Node2Vec embeddings on the Knowledge Graph.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Convert to undirected graph for smooth bidirectional walk propagation
    G = G_directed.to_undirected()
    nodes = sorted(list(G.nodes()))
    node2idx = {n: i for i, n in enumerate(nodes)}
    idx2node = {i: n for i, n in enumerate(nodes)}
    vocab_size = len(nodes)
    
    print(f"[Node2Vec] Generating random walks on {vocab_size} nodes...")
    walks = generate_random_walks(G, num_walks=num_walks, walk_length=walk_length)
    
    # Generate training pairs (target, context)
    pairs = []
    for walk in walks:
        for i, target in enumerate(walk):
            t_idx = node2idx[target]
            start = max(0, i - window_size)
            end = min(len(walk), i + window_size + 1)
            for j in range(start, end):
                if i != j:
                    c_idx = node2idx[walk[j]]
                    pairs.append((t_idx, c_idx))
                    
    pairs_arr = np.array(pairs)
    print(f"[Node2Vec] Generated {len(pairs_arr)} training co-occurrence pairs.")
    
    model = SkipGramModel(vocab_size, embedding_dim)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    
    batch_size = 256
    n_pairs = len(pairs_arr)
    
    model.train()
    for epoch in range(epochs):
        perm = np.random.permutation(n_pairs)
        total_loss = 0.0
        for i in range(0, n_pairs, batch_size):
            idx = perm[i:i + batch_size]
            batch = pairs_arr[idx]
            targets = torch.tensor(batch[:, 0], dtype=torch.long)
            contexts = torch.tensor(batch[:, 1], dtype=torch.long)
            negs = torch.randint(0, vocab_size, (len(batch), neg_samples), dtype=torch.long)
            
            optimizer.zero_grad()
            loss = model(targets, contexts, negs)
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
            
    # Extract final node vectors
    model.eval()
    with torch.no_grad():
        all_embeddings = model.in_embed.weight.detach().cpu()
        
    channel_embeddings = {}
    for node_name, idx in node2idx.items():
        if node_name.startswith("Channel_"):
            ch_key = node_name.replace("Channel_", "")
            channel_embeddings[ch_key] = all_embeddings[idx].numpy().tolist()
            
    # Save checkpoint & JSON
    torch.save({
        "node2idx": node2idx,
        "embeddings": all_embeddings,
        "embedding_dim": embedding_dim
    }, output_dir / "node2vec_embeddings.pt")
    
    with open(output_dir / "channel_embeddings.json", "w", encoding="utf-8") as f:
        json.dump(channel_embeddings, f, ensure_ascii=False, indent=2)
        
    print(f"[Node2Vec] Saved embeddings for {len(channel_embeddings)} channels -> channel_embeddings.json")
    return channel_embeddings, all_embeddings
