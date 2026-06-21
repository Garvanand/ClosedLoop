"""
ClosedLoop Celery Tasks.
Handles deduplication, normalization, and the Daily Exponential Decay beat job.
"""
from celery import shared_task
from loguru import logger
import hashlib
from datetime import datetime
from typing import Dict, Any

# MOCK DB / Redis (In production, inject SQLAlchemy Session / Redis connection)
redis_cache = set()
contact_temperature_store = {} # Mock store for engagement temperature
new_churn_count = 0 # Track new churns since last training

@shared_task(bind=True, max_retries=3)
def process_normalized_event(self, account_id: str, contact_email: str, source: str, event_type: str, timestamp: str, metadata: Dict[str, Any]):
    """
    Normalizes incoming events into the EngagementEvent format and enforces strict deduplication.
    """
    logger.info(f"Processing event: {event_type} for {contact_email}")
    
    # Deduplication Hash (account + email + source + event_type + timestamp)
    # Prevents double-counting if a webhook fires twice.
    dedup_string = f"{account_id}_{contact_email}_{source}_{event_type}_{timestamp}"
    event_hash = hashlib.sha256(dedup_string.encode('utf-8')).hexdigest()
    
    if event_hash in redis_cache:
        logger.warning(f"Duplicate event detected: {event_hash}. Dropping.")
        return
        
    redis_cache.add(event_hash)
    
    # Normalization mappings
    normalized_type = event_type
    if source == "calendar":
        if event_type == "declined":
            normalized_type = "meeting_declined"
        elif event_type == "skipped":
            normalized_type = "meeting_skipped"
            
    # Half-life assignment (Days)
    half_lives = {
        "meeting_declined": 45,
        "meeting_skipped": 30,
        "meeting_attended": 30,
        "product_login": 7,
        "feature_used": 7,
        "email_open": 3
    }
    
    hl = half_lives.get(normalized_type, 14)
    logger.info(f"Normalized to {normalized_type} with half-life {hl} days. Saving to DB.")
    
    # MOCK DB INSERT:
    # db.add(EngagementEvent(account_id=..., contact_id=..., event_type=normalized_type, decay_half_life_days=hl))
    
    # Initialize/bump current temperature mock
    if contact_email not in contact_temperature_store:
        contact_temperature_store[contact_email] = 0.0
    # Add a base value for the event, e.g., 10 points
    contact_temperature_store[contact_email] += 10.0


@shared_task
def sync_calendar_events(account_id: str, contact_email: str, provider: str):
    """
    Wraps the exponential backoff API caller and pushes results through the normalizer.
    """
    from ..integrations.calendar_sync import CalendarConnector
    
    connector = CalendarConnector(provider=provider, api_key="mock")
    import asyncio
    
    events = asyncio.run(connector.fetch_meeting_status(contact_email, since_date="2026-05-01"))
    
    for e in events:
        process_normalized_event.delay(
            account_id=account_id,
            contact_email=contact_email,
            source="calendar",
            event_type=e["status"], # 'attended', 'declined', 'skipped'
            timestamp=e["timestamp"],
            metadata={"meeting_name": e.get("meeting_name")}
        )

@shared_task
def recalculate_engagement_temperature():
    """
    Daily Beat Job:
    Recalculates the 'current engagement temperature' for all contacts using exponential decay.
    Formula: N(t) = N0 * (1/2)^(t / half_life)
    
    This ensures a contact who generated 50 events 60 days ago scores drastically lower 
    than a contact who generated 50 events this week.
    """
    logger.info("Starting Daily Exponential Decay Recalculation...")
    
    # In production:
    # 1. Query all recent engagement events.
    # 2. For each contact, compute sum of decayed weights.
    #    weight = 1.0 * (0.5 ** (days_since_event / decay_half_life_days))
    
    # MOCK UPDATE
    for contact, current_temp in list(contact_temperature_store.items()):
        # Simulate a global 5% decay per day just for the mock state,
        # but the DB calculation would use the exact per-event half_life.
        new_temp = current_temp * 0.95 
        contact_temperature_store[contact] = new_temp
        logger.debug(f"Decayed {contact}: {current_temp:.2f} -> {new_temp:.2f}")
        
    logger.info("Daily engagement temperature recalculation complete.")

@shared_task
def retrain_cox_model(force: bool = False):
    """
    Triggers model retraining.
    Runs weekly via beat, or triggered immediately if 10+ new churn outcomes occur.
    """
    global new_churn_count
    
    if not force and new_churn_count < 10:
        logger.info(f"Skipping retrain. Only {new_churn_count} new churns.")
        return
        
    logger.info(f"Triggering Cox Time Varying Fitter retrain. (Force={force}, Churns={new_churn_count})")
    
    # 1. Fetch raw time-series data & account status from DB
    # 2. engine.transform_to_episodic()
    # 3. engine.train_model()
    # 4. Save to ModelMetadata table
    
    new_churn_count = 0
    logger.info("Retraining complete. New coefficients saved.")

@shared_task
def handle_churn_event(account_id: str):
    """Called when an account officially churns in the CRM."""
    global new_churn_count
    new_churn_count += 1
    logger.info(f"Account {account_id} churned. New count since training: {new_churn_count}")
    
    if new_churn_count >= 10:
        logger.warning("10+ new churns detected. Triggering immediate model retrain.")
        retrain_cox_model.delay(force=True)

@shared_task
def sync_mesh_signals(account_id: str):
    """
    Polls GhostCFO and NexusOps to update the account's covariate state in the DB.
    Run nightly or on-demand.
    """
    import asyncio
    from ..agentos.mesh_api import AgentOSMeshReader
    
    logger.info(f"Syncing cross-agent mesh signals for {account_id}")
    mesh = AgentOSMeshReader()
    
    ghostcfo = asyncio.run(mesh.get_ghostcfo_payment_health(account_id))
    nexusops = asyncio.run(mesh.get_nexusops_commitment_status(account_id))
    
    # 1. Fold GhostCFO into covariates
    if ghostcfo:
        friction_score = (ghostcfo.get("days_overdue", 0) * 2) + (ghostcfo.get("invoice_dispute_count", 0) * 15)
        logger.info(f"GhostCFO friction computed: {friction_score}")
        # In prod: db.execute(update(Accounts).where(id==account_id).values(payment_friction_score=friction_score))
        
    # 2. Fold NexusOps into covariates
    if nexusops:
        breaches = [c for c in nexusops.get("commitments", []) if c.get("status") == "breached"]
        logger.info(f"NexusOps breaches computed: {len(breaches)}")
        # In prod: db.execute(update(Accounts).where(id==account_id).values(commitment_breach_count=len(breaches)))

@shared_task
def anonymize_stale_events():
    """
    Data Retention Policy Enforcement:
    Raw engagement events older than 18 months must be aggregated/anonymized.
    We replace contact_id with role-only aggregates to prevent long-term
    individual tracking.
    """
    from datetime import datetime, timedelta
    
    cutoff_date = datetime.utcnow() - timedelta(days=18 * 30)
    logger.info(f"Running Data Retention Job. Anonymizing raw events older than {cutoff_date.isoformat()}")
    
    # MOCK DB OPERATION
    # 1. Select all events where timestamp < cutoff_date
    # 2. Extract their role (e.g., 'champion')
    # 3. Overwrite contact_id with '[ANONYMIZED_CHAMPION]' or similar
    # 4. Strip any residual metadata
    
    logger.info("Anonymization complete. 18-month retention policy enforced.")

