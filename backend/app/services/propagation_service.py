import uuid
import os
import importlib.util
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from app.models.propagation import PropagationEvent, NetworkEdge
from app.models.claim import Claim

try:
    import networkx as nx
except ImportError:
    nx = None

ML_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../ml-engine"))
_spec = importlib.util.spec_from_file_location("ml_graph", os.path.join(ML_ROOT, "graph_analytics/graph_builder.py"))
_graph_builder = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_graph_builder)


def _safe_uuid(val: str):
    try:
        return uuid.UUID(val)
    except (ValueError, TypeError):
        return None


def _node_type(node_id: str) -> str:
    if node_id.startswith("claim:"):
        return "claim"
    if node_id.startswith("source:"):
        return "source"
    if node_id.startswith("topic:"):
        return "topic"
    if node_id.startswith("account:"):
        return "account"
    return "node"


def _node_label(node_id: str) -> str:
    if ":" in node_id:
        return node_id.split(":", 1)[1]
    return node_id


def get_propagation_data(db: Session, claim_id: str) -> Dict[str, Any]:
    cid = _safe_uuid(claim_id)
    events = db.query(PropagationEvent).filter(PropagationEvent.claim_id == cid).all() if cid else []
    if not events:
        return {
            "claim_id": claim_id,
            "total_events": 0,
            "unique_sources": 0,
            "events": [],
            "is_simulated": False,
        }
    return {
        "claim_id": claim_id,
        "total_events": len(events),
        "unique_sources": len(set(str(e.source_id) for e in events if e.source_id)),
        "events": [
            {"event_type": e.event_type, "observed_at": e.observed_at.isoformat(), "node": e.anonymized_node_id}
            for e in events
        ],
        "is_simulated": False,
    }


def get_graph_data(db: Session, claim_id: str) -> Dict[str, Any]:
    cid = _safe_uuid(claim_id)
    if claim_id in ("all", "demo", "overview"):
        edges = db.query(NetworkEdge).limit(250).all()
    elif cid:
        edges = db.query(NetworkEdge).filter(NetworkEdge.claim_id == cid).all()
    else:
        edges = []

    if not edges:
        claims = db.query(Claim).limit(10).all()
        if not claims:
            return {"nodes": [], "edges": [], "is_simulated": False}
        nodes = [{"id": f"claim:{str(c.claim_id)[:8]}", "type": "claim", "label": c.claim_text[:28] + "..."} for c in claims]
        return {"nodes": nodes, "edges": [], "is_simulated": False}

    nodes_map: Dict[str, Dict[str, Any]] = {}
    edge_list: List[Dict[str, Any]] = []

    for e in edges:
        for nid in (e.source_node, e.target_node):
            if nid not in nodes_map:
                nodes_map[nid] = {
                    "id": nid,
                    "type": _node_type(nid),
                    "label": _node_label(nid),
                }
        edge_list.append({
            "source": e.source_node,
            "target": e.target_node,
            "type": e.relationship_type or "references",
            "weight": e.weight or 1.0,
        })

    if nx is not None:
        G = nx.DiGraph()
        for ed in edge_list:
            G.add_edge(ed["source"], ed["target"], weight=ed["weight"])
        communities = _graph_builder.detect_communities(G)
        for nid, nobj in nodes_map.items():
            nobj["community"] = communities.get(nid, 0)

    return {"nodes": list(nodes_map.values()), "edges": edge_list, "is_simulated": False}


def get_graph_metrics(db: Session, claim_id: str) -> Dict[str, Any]:
    cid = _safe_uuid(claim_id)
    if claim_id in ("all", "demo", "overview"):
        edges = db.query(NetworkEdge).limit(250).all()
    elif cid:
        edges = db.query(NetworkEdge).filter(NetworkEdge.claim_id == cid).all()
    else:
        edges = []

    if not edges:
        return {
            "node_count": 0,
            "edge_count": 0,
            "density": 0.0,
            "top_degree_nodes": [],
            "top_betweenness_nodes": [],
            "top_pagerank_nodes": [],
            "is_simulated": False,
        }

    if nx is not None:
        G = nx.DiGraph()
        for e in edges:
            G.add_edge(e.source_node, e.target_node, weight=e.weight or 1.0)
        metrics = _graph_builder.compute_centrality_metrics(G)
    else:
        node_ids = list({n for e in edges for n in (e.source_node, e.target_node)})
        edge_dicts = [{"source": e.source_node, "target": e.target_node} for e in edges]
        metrics = _graph_builder.compute_pure_graph_metrics(node_ids, edge_dicts)

    return {
        "node_count": metrics.get("node_count", 0),
        "edge_count": metrics.get("edge_count", 0),
        "density": metrics.get("density", 0.0),
        "num_components": metrics.get("num_components", 0),
        "top_degree_nodes": [[d["node"], d["score"]] for d in metrics.get("degree_centrality", [])],
        "top_betweenness_nodes": [[d["node"], d["score"]] for d in metrics.get("betweenness_centrality", [])],
        "top_pagerank_nodes": [[d["node"], d["score"]] for d in metrics.get("pagerank", [])],
        "is_simulated": False,
    }
