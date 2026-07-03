"""
AXIOM — Reasoning Query Router
POST /api/v1/reasoning/query
"""

from fastapi import APIRouter, HTTPException
from backend.models.query import QueryRequest, QueryResponse
from backend.models.reasoning import EvidenceBundle
from backend.retrieval.intent_classifier import classify_intent, extract_equipment_tags
import logging

logger = logging.getLogger("axiom.router.reasoning")
router = APIRouter(prefix="/api/v1/reasoning", tags=["Reasoning"])


@router.post("/query", response_model=QueryResponse)
async def reasoning_query(request: QueryRequest):
    """
    Submit a natural language query to the AXIOM reasoning engine.
    Returns a fully traced, confidence-scored recommendation.
    """
    from backend.main import get_neo4j_driver, get_vector_store, get_ore_engine, get_telemetry

    try:
        neo4j = get_neo4j_driver()
        vector_store = get_vector_store()
        ore = get_ore_engine()

        if not neo4j or not ore:
            raise HTTPException(status_code=503, detail="Services not initialized")

        # Step 1: Classify intent
        intent, intent_confidence = classify_intent(request.query)

        # Step 2: Extract equipment tags
        tags = extract_equipment_tags(request.query)
        if request.equipment_tag:
            tags = [request.equipment_tag] + [t for t in tags if t != request.equipment_tag]

        # Step 3: Hybrid retrieval
        from backend.retrieval.hybrid_retriever import HybridRetriever
        from backend.retrieval.context_reranker import ContextReranker
        from backend.reasoning.evidence_aggregator import EvidenceAggregator

        retriever = HybridRetriever(neo4j, vector_store)
        reranker = ContextReranker()
        aggregator = EvidenceAggregator()

        retrieval_results = retriever.retrieve(
            request.query,
            equipment_tag=tags[0] if tags else None,
        )

        # Step 4: Re-rank
        reranked_docs, reranked_events = reranker.rerank(
            documents=retrieval_results.get("related_documents", []),
            events=retrieval_results.get("related_events", []),
            user_role=request.user_context.role,
            user_location=request.user_context.location_gps,
            query_intent=intent,
        )
        retrieval_results["related_documents"] = reranked_docs
        retrieval_results["related_events"] = reranked_events

        # Step 5: Add telemetry data
        telemetry = get_telemetry()
        if telemetry:
            readings = telemetry.get_latest_readings()
            retrieval_results["telemetry_readings"] = readings

        # Step 6: Aggregate evidence
        evidence = aggregator.aggregate(
            retrieval_results, request.query, intent,
            user_role=request.user_context.role,
            user_location=request.user_context.location_gps,
        )

        # Step 7: Run ORE reasoning
        response = ore.reason(
            evidence,
            graph_contradictions=retrieval_results.get("graph_contradictions", []),
            enable_debate=request.enable_agent_debate,
        )

        # Step 8: Audit log
        if vector_store:
            try:
                vector_store.log_audit(
                    event_type="query",
                    user_id=request.user_context.user_id,
                    query_text=request.query,
                    response_summary=response.summary,
                    confidence=response.confidence_score,
                    agent_opinions={k: v.model_dump() for k, v in response.agent_opinions.items()},
                )
            except Exception:
                pass

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Reasoning query failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Reasoning failed: {str(e)}")
