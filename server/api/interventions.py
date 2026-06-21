"""
ClosedLoop Intervention API.
Ties the live risk score to recommended interventions.
"""
from fastapi import APIRouter, HTTPException
from loguru import logger
from ..intelligence.interventions import InterventionMatcher, SignalPattern

router = APIRouter(prefix="/api/v1/closedloop", tags=["Interventions"])
matcher = InterventionMatcher()

@router.get("/accounts/{account_id}/interventions")
async def get_interventions(account_id: str):
    """
    Ties the live risk score (mocked via current signals) to historical intervention recommendations.
    """
    logger.info(f"Fetching interventions for account {account_id}")
    
    # 1. MOCK: Fetch current risk profile and triggers for the account from DB/Redis
    # In production, this data comes from the SurvivalScorer and Ingestion logic
    current_segment = "mid_market"
    current_triggers = ["champion_silent_21d", "eb_active"]
    
    # 2. Construct the Signal Pattern
    pattern = SignalPattern(tags=current_triggers, account_segment=current_segment)
    
    # 3. Match Interventions
    recs = matcher.match_interventions(pattern)
    
    if not recs:
        return {
            "account_id": account_id,
            "status": "no_clear_pattern",
            "message": "No strong historical precedent found for this defection pattern.",
            "recommendations": []
        }
        
    response_data = []
    for idx, r in enumerate(recs, 1):
        response_data.append({
            "rank": idx,
            "action_name": r.intervention_type.replace('_', ' ').title(),
            "track_record": r.track_record_statement,
            "success_rate_percent": round(r.success_rate * 100, 1)
        })
        
    return {
        "account_id": account_id,
        "current_triggers": current_triggers,
        "segment": current_segment,
        "recommendations": response_data
    }
