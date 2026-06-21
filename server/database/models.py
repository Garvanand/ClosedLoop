"""
ClosedLoop Postgres Database Models.
Stores the transactional engagement events and learned graph weights for the Cox PH model.
"""
from sqlalchemy import Column, String, Float, Integer, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import declarative_base
from datetime import datetime

Base = declarative_base()

class Account(Base):
    """B2B SaaS Accounts."""
    __tablename__ = "accounts"
    
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    arr = Column(Float, nullable=False)
    signup_date = Column(DateTime, nullable=False)
    churn_date = Column(DateTime, nullable=True) # Defines survival censorship
    status = Column(String, default="active") # 'active' or 'churned'

class AccountContact(Base):
    """Key individuals within the account, scored by influence."""
    __tablename__ = "account_contacts"
    
    id = Column(String, primary_key=True)
    account_id = Column(String, ForeignKey("accounts.id"))
    email = Column(String, nullable=False)
    inferred_role = Column(String, nullable=False) # 'champion', 'economic_buyer', 'blocker', 'end_user'
    influence_weight = Column(Float, default=1.0)
    champion_confidence_score = Column(Float, nullable=True) # Set by Groq classifier

class EngagementEvent(Base):
    """High-volume transactional metadata (e.g. attended QBR, ignored Slack). No content."""
    __tablename__ = "engagement_events"
    
    id = Column(String, primary_key=True)
    account_id = Column(String, ForeignKey("accounts.id"))
    contact_id = Column(String, ForeignKey("account_contacts.id"))
    event_type = Column(String, nullable=False) # 'meeting_attended', 'meeting_skipped', 'slack_message_sent'
    timestamp = Column(DateTime, default=datetime.utcnow)
    decay_half_life_days = Column(Integer, nullable=False)

class SignalGraphEdge(Base):
    """The Learned Causal Graph Weights from Lifelines."""
    __tablename__ = "signal_graph_edges"
    
    id = Column(String, primary_key=True)
    signal_type = Column(String, nullable=False)
    role = Column(String, nullable=False)
    hazard_ratio = Column(Float, nullable=False) # Lifelines exp(coef)
    baseline_churn_days = Column(Integer, nullable=True)

class InterventionOutcome(Base):
    """Tracks what worked to save an account with a specific defecting pattern."""
    __tablename__ = "intervention_outcomes"
    
    id = Column(String, primary_key=True)
    account_id = Column(String, ForeignKey("accounts.id"))
    trigger_pattern = Column(String, nullable=False) # e.g., "champion_silent_21d,economic_buyer_active" (comma-separated tags)
    intervention_type = Column(String, nullable=False) # e.g., "executive_business_review"
    outcome = Column(String, nullable=False) # 'succeeded', 'failed', 'unknown'
    days_to_resolution = Column(Integer, nullable=True)
    account_segment = Column(String, nullable=False) # 'smb', 'mid_market', 'enterprise'

class ModelMetadata(Base):
    """Stores versions of the trained Cox Time Varying Fitter."""
    __tablename__ = "model_metadata"
    
    id = Column(String, primary_key=True)
    training_date = Column(DateTime, default=datetime.utcnow)
    concordance_index = Column(Float, nullable=False)
    historical_account_count = Column(Integer, nullable=False)
    coefficients_json = Column(String, nullable=False) # JSON dumped dict of hazard ratios
    is_active = Column(Boolean, default=True)
