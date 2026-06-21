"""
ClosedLoop Ingestion API endpoints.
Provides normalized webhooks for Product Telemetry, Email Engagement, and Calendar Syncs.
"""
from fastapi import APIRouter, Request, BackgroundTasks, HTTPException
from pydantic import BaseModel, validator
from typing import Optional, Dict, Any
from loguru import logger
from ..worker.tasks import process_normalized_event, sync_calendar_events
from .validators import validate_data_minimization

router = APIRouter(prefix="/api/v1/closedloop", tags=["Ingestion"])

class ProductEventPayload(BaseModel):
    account_id: str
    contact_email: str
    event_type: str # e.g. "feature_used", "login"
    timestamp: str
    metadata: Optional[Dict[str, Any]] = None

    @validator('metadata')
    def check_metadata(cls, v):
        try:
            return validate_data_minimization(v)
        except ValueError as e:
            raise ValueError(str(e))

class EmailWebhookPayload(BaseModel):
    # Matches typical SendGrid/Mailgun webhook schema
    event: str # "open", "click", "bounce"
    email: str
    timestamp: int
    sg_message_id: str
    # metadata can carry account_id
    account_id: str

@router.post("/events/product")
async def ingest_product_usage(payload: ProductEventPayload):
    """
    Webhook for the customer's own product to send telemetry.
    """
    logger.info(f"Received product event: {payload.event_type} for {payload.contact_email}")
    
    # Hand off to Celery for normalization and deduplication
    process_normalized_event.delay(
        account_id=payload.account_id,
        contact_email=payload.contact_email,
        source="product",
        event_type=payload.event_type,
        timestamp=payload.timestamp,
        metadata=payload.metadata
    )
    return {"status": "accepted"}

@router.post("/events/email")
async def ingest_email_engagement(payload: EmailWebhookPayload):
    """
    Webhook for SendGrid/Mailgun on CS-sent communications.
    Does NOT read email body. Only tracks 'open' or 'click' engagement metadata.
    """
    logger.info(f"Received email webhook: {payload.event} for {payload.email}")
    
    process_normalized_event.delay(
        account_id=payload.account_id,
        contact_email=payload.email,
        source="email",
        event_type=f"email_{payload.event}", # e.g. "email_open"
        timestamp=str(payload.timestamp),
        metadata={"message_id": payload.sg_message_id}
    )
    return {"status": "accepted"}

@router.post("/sync/calendar")
async def trigger_calendar_sync(account_id: str, contact_email: str, provider: str = "google"):
    """
    Triggers an async calendar sync via the CalendarConnector with exponential backoff.
    """
    logger.info(f"Triggering {provider} calendar sync for {contact_email}")
    sync_calendar_events.delay(account_id, contact_email, provider)
    return {"status": "sync_queued"}
