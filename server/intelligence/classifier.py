"""
ClosedLoop Role Inference Engine (Part A).
Uses behavioral heuristics and engagement metadata to infer the role of a contact.
"""
from dataclasses import dataclass
from typing import List, Dict, Any
import re

@dataclass
class RoleInference:
    role: str
    influence_weight: float
    champion_confidence: float

def infer_contact_role(contact: Dict[str, Any], events: List[Dict[str, Any]]) -> RoleInference:
    """
    Infers a contact's CRM role based strictly on their behavioral footprint.
    
    Args:
        contact: dict with keys like 'email', 'title', 'created_at'
        events: list of event dicts with keys 'event_type', 'is_to', 'is_cc', etc.
        
    Returns:
        RoleInference dataclass.
    """
    
    # Base stats
    title = str(contact.get("title", "")).lower()
    email = str(contact.get("email", "")).lower()
    
    # Event counters
    qbr_attendance = 0
    onboarding_attendance = 0
    support_tickets_submitted = 0
    billing_emails_received = 0
    
    for event in events:
        etype = event.get("event_type")
        if etype == "meeting_attended":
            meeting_name = str(event.get("metadata", {}).get("meeting_name", "")).lower()
            if "qbr" in meeting_name or "business review" in meeting_name:
                qbr_attendance += 1
            if "onboard" in meeting_name or "kickoff" in meeting_name:
                onboarding_attendance += 1
        elif etype == "support_ticket_submitted":
            support_tickets_submitted += 1
        elif etype == "email_received":
            subject = str(event.get("metadata", {}).get("subject", "")).lower()
            if "invoice" in subject or "billing" in subject or "renewal" in subject:
                billing_emails_received += 1

    # Heuristic 1: Economic Buyer
    # Why: EBs show up for the money conversations (QBRs, Renewals) but skip the weeds (Onboarding, Support).
    # Titles usually include VP, Director, or C-level.
    is_senior = bool(re.search(r'\b(vp|director|cfo|ceo|cro|chief)\b', title))
    if is_senior and qbr_attendance > 0 and onboarding_attendance == 0 and support_tickets_submitted == 0:
        return RoleInference(role="economic_buyer", influence_weight=1.0, champion_confidence=0.1)
        
    # Heuristic 2: Champion
    # Why: Champions drive adoption. They are present from day 1 (onboarding) and stick around for strategy (QBRs).
    # They rarely submit frontline support tickets themselves, but they are heavily involved in meetings.
    if onboarding_attendance > 0 and qbr_attendance > 0:
        # If they also have a senior/mid-level title, confidence is very high.
        conf = 0.9 if bool(re.search(r'\b(manager|head|lead|vp)\b', title)) else 0.6
        return RoleInference(role="champion", influence_weight=0.9, champion_confidence=conf)
        
    # Heuristic 3: End User
    # Why: End users live in the product. They submit support tickets and don't attend QBRs.
    if support_tickets_submitted > 0 and qbr_attendance == 0:
        return RoleInference(role="end_user", influence_weight=0.2, champion_confidence=0.0)
        
    # Heuristic 4: Blocker
    # Why: Blockers are often IT/Security or disjointed ops folks who appear once to halt a process,
    # or they only receive technical emails but don't engage.
    if "security" in title or "compliance" in title:
        return RoleInference(role="blocker", influence_weight=0.7, champion_confidence=0.0)

    # Fallback
    return RoleInference(role="unknown", influence_weight=0.1, champion_confidence=0.0)

# --- Example Invocation ---
if __name__ == "__main__":
    contact = {"email": "priya@acme.com", "title": "VP Engineering"}
    events = [
        {"event_type": "meeting_attended", "metadata": {"meeting_name": "QBR Q3"}},
        {"event_type": "meeting_attended", "metadata": {"meeting_name": "Onboarding Kickoff"}}
    ]
    inference = infer_contact_role(contact, events)
    print(f"Role: {inference.role}, Influence: {inference.influence_weight}, Champion Conf: {inference.champion_confidence}")
    # Output: Role: champion, Influence: 0.9, Champion Conf: 0.9
