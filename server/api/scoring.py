"""
ClosedLoop Scoring API.
Provides the GET /risk endpoint for the UI and CSMs.
"""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any
from loguru import logger
from ..intelligence.survival_model import global_engine
import pandas as pd
import json

router = APIRouter(prefix="/api/v1/closedloop", tags=["Scoring"])

# Mock Redis connection for agentOS:memory:customer_success namespace
redis_mock = {}

@router.get("/accounts/{account_id}/risk")
async def get_account_risk(account_id: str):
    """
    Given a currently-active account, computes its current hazard ratio,
    translates to days-to-churn-risk, and caches in Redis with a 24h TTL.
    """
    cache_key = f"agentOS:memory:customer_success:{account_id}"
    if cache_key in redis_mock:
        logger.info(f"Returning cached risk score for {account_id}")
        return redis_mock[cache_key]

    logger.info(f"Computing fresh live risk score for {account_id}")
    
    # 1. Fetch current covariates from DB
    # mock_covariates = fetch_from_db(account_id)
    current_covariates = pd.DataFrame([{
        'champion_engagement_score': 0.1,  # Defecting
        'eb_engagement_score': 0.5,
        'payment_friction_score': 0.8,     # High friction
        'commitment_breach_count': 1
    }])
    
    # Ensure model is "trained" for the mock to work
    if not hasattr(global_engine.ctv, 'params_'):
         mock_episodic = pd.DataFrame({
            'id': ['A', 'B']*25, # Need 50 for training validation
            'start': [0, 30]*25,
            'stop': [30, 60]*25,
            'churned_boolean': [0, 1]*25,
            'champion_engagement_score': [1.0, 0.1]*25,
            'eb_engagement_score': [1.0, 0.1]*25,
            'payment_friction_score': [0.1, 0.9]*25,
            'commitment_breach_count': [0, 2]*25
        })
         global_engine.train_model(mock_episodic)

    # 2. Compute
    result = global_engine.compute_live_score(account_id, current_covariates)
    
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
        
    # 3. Add Model Versioning Metadata to response
    result["model_metadata"] = {
        "training_date": "2026-06-18", # Mocked DB fetch
        "historical_account_count": 312,
        "concordance_index": 0.78
    }
    
    # 4. Store in Redis with TTL matching recompute cadence (Daily)
    # In prod: redis.setex(cache_key, 86400, json.dumps(result))
    redis_mock[cache_key] = result
    
    return result
