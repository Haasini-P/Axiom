"""
AXIOM — Graph & Timeline Router
GET /api/v1/graph/contradictions
GET /api/v1/graph/equipment/{tag}
GET /api/v1/graph/stats
GET /api/v1/timeline/{tag}
GET /api/v1/telemetry/latest
"""

from fastapi import APIRouter, HTTPException
from typing import Optional
import logging

logger = logging.getLogger("axiom.router.graph")
router = APIRouter(prefix="/api/v1", tags=["Graph"])


@router.get("/graph/contradictions")
async def get_contradictions():
    """Get all detected contradictions in the knowledge graph."""
    from backend.main import get_neo4j_driver

    neo4j = get_neo4j_driver()
    if not neo4j:
        raise HTTPException(status_code=503, detail="Neo4j not initialized")

    contradictions = neo4j.get_contradictions()
    return {"contradictions": contradictions, "count": len(contradictions)}


@router.get("/graph/equipment/{tag}")
async def get_equipment(tag: str):
    """Get equipment details with connected topology."""
    from backend.main import get_neo4j_driver

    neo4j = get_neo4j_driver()
    if not neo4j:
        raise HTTPException(status_code=503, detail="Neo4j not initialized")

    topology = neo4j.get_equipment_topology(tag)
    if not topology.get("equipment"):
        raise HTTPException(status_code=404, detail=f"Equipment '{tag}' not found")

    # Also get related docs and parameters
    docs = neo4j.get_related_documents(tag)
    params = neo4j.get_equipment_parameters(tag)
    failure_modes = neo4j.get_equipment_failure_modes(tag)

    return {
        "equipment": topology["equipment"],
        "connections": topology["connections"],
        "documents": docs,
        "parameters": params,
        "failure_modes": failure_modes,
    }


@router.get("/graph/equipment")
async def list_equipment():
    """List all equipment in the knowledge graph."""
    from backend.main import get_neo4j_driver

    neo4j = get_neo4j_driver()
    if not neo4j:
        raise HTTPException(status_code=503, detail="Neo4j not initialized")

    equipment = neo4j.get_all_equipment()
    return {"equipment": equipment, "count": len(equipment)}


@router.get("/graph/stats")
async def get_graph_stats():
    """Get knowledge graph statistics."""
    from backend.main import get_neo4j_driver

    neo4j = get_neo4j_driver()
    if not neo4j:
        raise HTTPException(status_code=503, detail="Neo4j not initialized")

    stats = neo4j.get_graph_stats()
    return {"stats": stats}


@router.get("/timeline/{tag}")
async def get_timeline(tag: str, limit: int = 50):
    """Get the Dynamic Equipment Timeline for an asset."""
    from backend.main import get_neo4j_driver

    neo4j = get_neo4j_driver()
    if not neo4j:
        raise HTTPException(status_code=503, detail="Neo4j not initialized")

    events = neo4j.get_equipment_timeline(tag, limit=limit)
    equipment = neo4j.get_equipment(tag)

    if not equipment:
        raise HTTPException(status_code=404, detail=f"Equipment '{tag}' not found")

    return {
        "equipment_tag": tag,
        "equipment_name": equipment.get("name", ""),
        "events": events,
        "count": len(events),
    }


@router.get("/telemetry/latest")
async def get_latest_telemetry():
    """Get the latest telemetry readings from all sensors."""
    from backend.main import get_telemetry

    telemetry = get_telemetry()
    if not telemetry:
        return {"readings": [], "count": 0}

    readings = telemetry.get_latest_readings()
    return {"readings": readings, "count": len(readings)}
