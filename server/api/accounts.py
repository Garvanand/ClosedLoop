"""
ClosedLoop Accounts API for Dashboard.
Provides endpoints for the CSM React Dashboard.
"""
from fastapi import APIRouter, Request, Header, HTTPException
from typing import Optional, List, Dict, Any
from loguru import logger

router = APIRouter(prefix="/api/v1/closedloop", tags=["Accounts"])

@router.get("/accounts")
async def list_at_risk_accounts(x_agentos_service_token: Optional[str] = Header(None)):
    """Returns at-risk accounts sorted by hazard score."""
    if not x_agentos_service_token:
        # MOCK AUTH: In prod, validate token
        pass

    return [
        {
            "id": "acc_123",
            "name": "Acme Corp",
            "hazard_score": 3.2,
            "survival_days": 45,
            "causal_summary": "Champion missed 2 QBRs; Payment friction high."
        },
        {
            "id": "acc_456",
            "name": "Globex Inc",
            "hazard_score": 1.8,
            "survival_days": 82,
            "causal_summary": "Economic Buyer stopped opening product updates."
        }
    ]

@router.get("/accounts/{account_id}/events")
async def get_account_events(account_id: str, x_agentos_service_token: Optional[str] = Header(None)):
    """Returns chronologically sorted signal events for the timeline."""
    return [
        {"date": "2026-06-10", "role": "champion", "contact": "Priya", "event_type": "meeting_skipped"},
        {"date": "2026-06-12", "role": "economic_buyer", "contact": "David", "event_type": "email_ignored"},
        {"date": "2026-06-15", "role": "champion", "contact": "Priya", "event_type": "meeting_skipped"},
    ]

@router.get("/accounts/{account_id}/curve")
async def get_survival_curve(account_id: str, x_agentos_service_token: Optional[str] = Header(None)):
    """Returns the survival curve data points for Recharts."""
    # MOCK CURVE DATA
    return [
        {"day": 0, "probability": 1.0},
        {"day": 15, "probability": 0.95},
        {"day": 30, "probability": 0.82},
        {"day": 45, "probability": 0.48}, # < 50% drops here
        {"day": 60, "probability": 0.20},
        {"day": 90, "probability": 0.05},
    ]

@router.post("/accounts/{account_id}/interventions/attempt")
async def mark_intervention_attempted(account_id: str, payload: Dict[str, Any], x_agentos_service_token: Optional[str] = Header(None)):
    """Writes to intervention_outcomes table."""
    intervention_type = payload.get("intervention_type")
    logger.info(f"Marking intervention {intervention_type} attempted for {account_id}")
    # In Prod: db.add(InterventionOutcome(account_id=..., intervention_type=..., outcome="unknown"))
    return {"status": "success", "recorded": True}
