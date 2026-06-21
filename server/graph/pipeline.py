"""
ClosedLoop LangGraph Pipeline.
Stitches ingestion, role classification, survival scoring, and intervention matching.
"""
from typing import TypedDict, Dict, Any
from loguru import logger
from langgraph.graph import StateGraph, END
from ..intelligence.classifier import GroqRoleClassifierNode
from ..intelligence.survival_model import SurvivalScorer
from ..intelligence.narrative import ClaudeNarrativeGenerator
from ..agentos.mesh_api import AgentOSMeshReader

class SignalState(TypedDict):
    account_id: str
    contact_email: str
    event_type: str
    metadata: Dict[str, Any]
    
    # State accumulated across nodes
    inferred_role: str
    mesh_context: Dict[str, Any]
    survival_prediction: Dict[str, Any]
    intervention_plan: str

async def ingest_signal_node(state: SignalState) -> SignalState:
    logger.info(f"[Graph] Ingesting {state['event_type']} for {state['account_id']}")
    return state

async def classify_role_node(state: SignalState) -> SignalState:
    classifier = GroqRoleClassifierNode()
    state["inferred_role"] = await classifier.classify_role(state["metadata"])
    logger.info(f"[Graph] Inferred Role: {state['inferred_role']}")
    return state

async def enrich_mesh_context_node(state: SignalState) -> SignalState:
    mesh = AgentOSMeshReader()
    ghostcfo = await mesh.get_ghostcfo_payment_health(state['account_id'])
    nexusops = await mesh.get_nexusops_commitment_status(state['account_id'])
    state["mesh_context"] = {"ghostcfo": ghostcfo, "nexusops": nexusops}
    return state

async def survival_scorer_node(state: SignalState) -> SignalState:
    scorer = SurvivalScorer()
    # Mocking aggregated features
    features = {
        "account_id": state['account_id'],
        "champion_missed_meeting_decayed": 3 if state['event_type'] == 'meeting_skipped' else 0,
        "ghostcfo_payment_friction": state["mesh_context"]["ghostcfo"]["payment_friction_score"]
    }
    state["survival_prediction"] = scorer.predict_survival(features)
    return state

async def pattern_match_intervention_node(state: SignalState) -> SignalState:
    """Claude Opus narrative generation based on survival output."""
    if state["survival_prediction"].get("high_risk"):
        logger.info("[Graph] High risk detected. Claude Opus matching intervention pattern...")
        generator = ClaudeNarrativeGenerator()
        narrative = await generator.generate_causal_narrative(
            state["account_id"], 
            state["survival_prediction"], 
            state["mesh_context"]
        )
        intervention = await generator.match_intervention(state["account_id"], narrative)
        state["intervention_plan"] = f"{narrative}\n\nRecommended Action: {intervention}"
    else:
        state["intervention_plan"] = "Monitor. No immediate action required."
    return state

# --- Build the Pipeline ---
builder = StateGraph(SignalState)
builder.add_node("ingest", ingest_signal_node)
builder.add_node("classify", classify_role_node)
builder.add_node("enrich", enrich_mesh_context_node)
builder.add_node("score", survival_scorer_node)
builder.add_node("intervene", pattern_match_intervention_node)

builder.set_entry_point("ingest")
builder.add_edge("ingest", "classify")
builder.add_edge("classify", "enrich")
builder.add_edge("enrich", "score")
builder.add_edge("score", "intervene")
builder.add_edge("intervene", END)

closedloop_pipeline = builder.compile()
