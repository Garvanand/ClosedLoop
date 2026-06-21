"""
Unit tests for the Role Inference Engine.
"""
import pytest
from server.intelligence.classifier import infer_contact_role, RoleInference

def test_champion_role():
    contact = {"email": "priya@acme.com", "title": "VP Engineering"}
    events = [
        {"event_type": "meeting_attended", "metadata": {"meeting_name": "Onboarding Kickoff"}},
        {"event_type": "meeting_attended", "metadata": {"meeting_name": "Q3 QBR Sync"}},
    ]
    inference = infer_contact_role(contact, events)
    assert inference.role == "champion"
    assert inference.influence_weight == 0.9

def test_economic_buyer_role():
    contact = {"email": "boss@acme.com", "title": "Chief Financial Officer"}
    events = [
        {"event_type": "meeting_attended", "metadata": {"meeting_name": "Q3 QBR Sync"}},
        {"event_type": "email_received", "metadata": {"subject": "Invoice Overdue"}},
    ]
    inference = infer_contact_role(contact, events)
    assert inference.role == "economic_buyer"
    assert inference.influence_weight == 1.0

def test_end_user_role():
    contact = {"email": "user@acme.com", "title": "Developer"}
    events = [
        {"event_type": "support_ticket_submitted", "metadata": {"issue": "Bug"}},
    ]
    inference = infer_contact_role(contact, events)
    assert inference.role == "end_user"
    assert inference.influence_weight == 0.2

def test_blocker_role():
    contact = {"email": "sec@acme.com", "title": "Director of Security"}
    events = [{"event_type": "email_received", "metadata": {"subject": "SOC2 Report"}}]
    inference = infer_contact_role(contact, events)
    assert inference.role == "blocker"

def test_no_events():
    contact = {"email": "ghost@acme.com", "title": "Manager"}
    events = []
    inference = infer_contact_role(contact, events)
    assert inference.role == "unknown"

def test_conflicting_roles():
    # Looks like EB (VP title, QBR) but also End User (Support Tickets) -> EB takes precedence in heuristics if written sequentially, or Champion if they did onboarding
    contact = {"email": "confused@acme.com", "title": "VP"}
    events = [
        {"event_type": "meeting_attended", "metadata": {"meeting_name": "QBR"}},
        {"event_type": "support_ticket_submitted"},
        {"event_type": "meeting_attended", "metadata": {"meeting_name": "Onboarding"}},
    ]
    inference = infer_contact_role(contact, events)
    # Based on my implementation, Heuristic 2 (Champion) fires if Onboarding > 0 and QBR > 0
    assert inference.role == "champion"
