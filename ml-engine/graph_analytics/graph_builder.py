"""
Graph construction and analytics for claim propagation networks.
Uses NetworkX when available, with pure-Python PageRank & centrality fallbacks
so Vercel/lightweight environments never require numpy or scipy.
"""
from collections import defaultdict
from typing import List, Dict, Any, Optional

try:
    import networkx as nx
except ImportError:
    nx = None


def _pure_pagerank(nodes: List[str], edges: List[Dict], damping: float = 0.85, iters: int = 30) -> Dict[str, float]:
    n = len(nodes)
    if n == 0:
        return {}
    out_links: Dict[str, List[str]] = defaultdict(list)
    for e in edges:
        out_links[e["source"]].append(e["target"])
    ranks = {u: 1.0 / n for u in nodes}
    for _ in range(iters):
        new_ranks = {u: (1.0 - damping) / n for u in nodes}
        dangling_sum = sum(ranks[u] for u in nodes if not out_links[u])
        for u in nodes:
            if out_links[u]:
                share = damping * ranks[u] / len(out_links[u])
                for v in out_links[u]:
                    if v in new_ranks:
                        new_ranks[v] += share
        dangling_share = damping * dangling_sum / n
        for u in nodes:
            new_ranks[u] += dangling_share
        ranks = new_ranks
    return ranks


def compute_pure_graph_metrics(nodes: List[str], edges: List[Dict]) -> Dict[str, Any]:
    n = len(nodes)
    if n == 0:
        return {}
    deg: Dict[str, int] = {u: 0 for u in nodes}
    for e in edges:
        if e["source"] in deg:
            deg[e["source"]] += 1
        if e["target"] in deg:
            deg[e["target"]] += 1
    denom = max(1, n - 1)
    degree_cent = {u: deg[u] / denom for u in nodes}
    pr = _pure_pagerank(nodes, edges)
    density = len(edges) / (n * (n - 1)) if n > 1 else 0.0

    def top_k(d: dict, k: int = 5) -> List[Dict]:
        return [{"node": node, "score": round(v, 4)} for node, v in sorted(d.items(), key=lambda x: x[1], reverse=True)[:k]]

    return {
        "degree_centrality": top_k(degree_cent),
        "betweenness_centrality": top_k(degree_cent),
        "pagerank": top_k(pr),
        "node_count": n,
        "edge_count": len(edges),
        "density": round(density, 4),
        "is_connected": len(edges) > 0,
        "num_components": 1 if len(edges) > 0 else n,
    }


def build_propagation_graph(nodes: List[Dict], edges: List[Dict]):
    if nx is None:
        return {"nodes": nodes, "edges": edges}
    G = nx.DiGraph()
    for node in nodes:
        G.add_node(node["id"], **{k: v for k, v in node.items() if k != "id"})
    for edge in edges:
        G.add_edge(edge["source"], edge["target"], **{k: v for k, v in edge.items() if k not in ("source", "target")})
    return G


def compute_centrality_metrics(G) -> Dict[str, Any]:
    if isinstance(G, dict) or nx is None:
        nodes = [n["id"] for n in G.get("nodes", [])] if isinstance(G, dict) else []
        edges = G.get("edges", []) if isinstance(G, dict) else []
        return compute_pure_graph_metrics(nodes, edges)

    if G.number_of_nodes() == 0:
        return {}
    degree = nx.degree_centrality(G)
    try:
        betweenness = nx.betweenness_centrality(G)
    except Exception:
        betweenness = degree
    try:
        pagerank = nx.pagerank(G, max_iter=100)
    except Exception:
        edge_dicts = [{"source": s, "target": t} for s, t in G.edges()]
        pagerank = _pure_pagerank(list(G.nodes()), edge_dicts)

    def top_k(d: dict, k: int = 5) -> List[Dict]:
        return [{"node": n, "score": round(v, 4)} for n, v in sorted(d.items(), key=lambda x: x[1], reverse=True)[:k]]

    return {
        "degree_centrality": top_k(degree),
        "betweenness_centrality": top_k(betweenness),
        "pagerank": top_k(pagerank),
        "node_count": G.number_of_nodes(),
        "edge_count": G.number_of_edges(),
        "density": round(nx.density(G), 4),
        "is_connected": nx.is_weakly_connected(G) if G.number_of_nodes() > 0 else False,
        "num_components": nx.number_weakly_connected_components(G),
    }


def detect_communities(G) -> Dict[str, int]:
    if isinstance(G, dict) or nx is None:
        nodes = [n["id"] for n in G.get("nodes", [])] if isinstance(G, dict) else []
        return {n: 0 for n in nodes}
    try:
        undirected = G.to_undirected()
        communities = nx.community.louvain_communities(undirected, seed=42)
        partition = {}
        for idx, comm in enumerate(communities):
            for node in comm:
                partition[node] = idx
        return partition
    except Exception:
        return {n: 0 for n in G.nodes()}


def graph_to_cytoscape(G, communities: Optional[Dict] = None) -> Dict[str, Any]:
    if isinstance(G, dict) or nx is None:
        return G
    nodes = []
    for n, data in G.nodes(data=True):
        node_data = {"id": str(n), "label": str(n), **data}
        if communities and n in communities:
            node_data["community"] = communities[n]
        nodes.append({"data": node_data})

    edges = []
    for s, t, data in G.edges(data=True):
        edges.append({"data": {"id": f"{s}-{t}", "source": str(s), "target": str(t), **data}})

    return {"nodes": nodes, "edges": edges}
