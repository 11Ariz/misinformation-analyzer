"""
Graph construction and analytics for claim propagation networks using NetworkX.
"""
import networkx as nx
from typing import List, Dict, Any, Optional


def build_propagation_graph(nodes: List[Dict], edges: List[Dict]) -> nx.DiGraph:
    G = nx.DiGraph()
    for node in nodes:
        G.add_node(node["id"], **{k: v for k, v in node.items() if k != "id"})
    for edge in edges:
        G.add_edge(edge["source"], edge["target"], **{k: v for k, v in edge.items() if k not in ("source", "target")})
    return G


def compute_centrality_metrics(G: nx.DiGraph) -> Dict[str, Any]:
    if G.number_of_nodes() == 0:
        return {}
    degree = nx.degree_centrality(G)
    try:
        betweenness = nx.betweenness_centrality(G)
    except Exception:
        betweenness = {}
    try:
        pagerank = nx.pagerank(G, max_iter=100)
    except Exception:
        pagerank = {}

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


def detect_communities(G: nx.Graph) -> Dict[str, int]:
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


def graph_to_cytoscape(G: nx.DiGraph, communities: Optional[Dict] = None) -> Dict[str, Any]:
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
