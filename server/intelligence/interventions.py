"""
ClosedLoop Intervention Matcher.
Finds historical intervention patterns based on tag overlap and segment match.
"""
from dataclasses import dataclass
from typing import List, Dict, Any
from loguru import logger

@dataclass
class SignalPattern:
    tags: List[str]
    account_segment: str

@dataclass
class InterventionRecommendation:
    intervention_type: str
    track_record_statement: str
    success_rate: float

class InterventionMatcher:
    def __init__(self):
        # MOCK SEED DATA: 30 Synthesized Historical Patterns
        self.historical_outcomes = [
            {"trigger_pattern": ["champion_silent_21d", "eb_active"], "intervention_type": "executive_business_review", "outcome": "succeeded", "account_segment": "enterprise"},
            {"trigger_pattern": ["champion_silent_21d", "eb_active"], "intervention_type": "executive_business_review", "outcome": "succeeded", "account_segment": "enterprise"},
            {"trigger_pattern": ["champion_silent_21d", "eb_active"], "intervention_type": "executive_business_review", "outcome": "failed", "account_segment": "enterprise"},
            {"trigger_pattern": ["champion_departed", "no_backup"], "intervention_type": "champion_replacement_workshop", "outcome": "succeeded", "account_segment": "mid_market"},
            {"trigger_pattern": ["champion_departed", "no_backup"], "intervention_type": "champion_replacement_workshop", "outcome": "succeeded", "account_segment": "mid_market"},
            {"trigger_pattern": ["champion_departed", "no_backup"], "intervention_type": "champion_replacement_workshop", "outcome": "failed", "account_segment": "mid_market"},
            {"trigger_pattern": ["payment_friction_high", "eb_silent"], "intervention_type": "finance_reconciliation_call", "outcome": "succeeded", "account_segment": "smb"},
            {"trigger_pattern": ["payment_friction_high", "eb_silent"], "intervention_type": "finance_reconciliation_call", "outcome": "succeeded", "account_segment": "smb"},
            {"trigger_pattern": ["payment_friction_high", "eb_silent"], "intervention_type": "finance_reconciliation_call", "outcome": "succeeded", "account_segment": "smb"},
            {"trigger_pattern": ["payment_friction_high", "eb_silent"], "intervention_type": "finance_reconciliation_call", "outcome": "failed", "account_segment": "smb"},
            {"trigger_pattern": ["product_commitments_missed", "champion_active"], "intervention_type": "roadmap_transparency_sync", "outcome": "succeeded", "account_segment": "enterprise"},
            {"trigger_pattern": ["product_commitments_missed", "champion_active"], "intervention_type": "roadmap_transparency_sync", "outcome": "succeeded", "account_segment": "mid_market"},
            {"trigger_pattern": ["product_commitments_missed", "champion_active"], "intervention_type": "roadmap_transparency_sync", "outcome": "succeeded", "account_segment": "enterprise"},
            {"trigger_pattern": ["product_commitments_missed", "champion_active"], "intervention_type": "roadmap_transparency_sync", "outcome": "failed", "account_segment": "enterprise"},
            {"trigger_pattern": ["end_user_tickets_spike", "champion_silent_14d"], "intervention_type": "technical_support_deep_dive", "outcome": "succeeded", "account_segment": "mid_market"},
            {"trigger_pattern": ["end_user_tickets_spike", "champion_silent_14d"], "intervention_type": "technical_support_deep_dive", "outcome": "failed", "account_segment": "mid_market"},
            {"trigger_pattern": ["end_user_tickets_spike", "champion_silent_14d"], "intervention_type": "standard_qbr", "outcome": "failed", "account_segment": "mid_market"},
            {"trigger_pattern": ["champion_silent_21d", "eb_active"], "intervention_type": "standard_qbr", "outcome": "failed", "account_segment": "enterprise"},
            {"trigger_pattern": ["champion_silent_21d", "eb_active"], "intervention_type": "standard_qbr", "outcome": "failed", "account_segment": "mid_market"},
            {"trigger_pattern": ["champion_silent_21d", "eb_active"], "intervention_type": "standard_qbr", "outcome": "failed", "account_segment": "enterprise"},
            # Extrapolating a few more to hit roughly 30...
            {"trigger_pattern": ["champion_silent_21d", "eb_active"], "intervention_type": "executive_business_review", "outcome": "succeeded", "account_segment": "mid_market"},
            {"trigger_pattern": ["champion_silent_21d", "eb_active"], "intervention_type": "executive_business_review", "outcome": "succeeded", "account_segment": "mid_market"},
            {"trigger_pattern": ["champion_silent_21d", "eb_active"], "intervention_type": "executive_business_review", "outcome": "succeeded", "account_segment": "mid_market"},
            {"trigger_pattern": ["champion_silent_21d", "eb_active"], "intervention_type": "executive_business_review", "outcome": "failed", "account_segment": "mid_market"},
            {"trigger_pattern": ["champion_departed", "no_backup"], "intervention_type": "champion_replacement_workshop", "outcome": "succeeded", "account_segment": "enterprise"},
            {"trigger_pattern": ["champion_departed", "no_backup"], "intervention_type": "champion_replacement_workshop", "outcome": "succeeded", "account_segment": "enterprise"},
            {"trigger_pattern": ["champion_departed", "no_backup"], "intervention_type": "champion_replacement_workshop", "outcome": "failed", "account_segment": "enterprise"},
            {"trigger_pattern": ["champion_departed", "no_backup"], "intervention_type": "champion_replacement_workshop", "outcome": "failed", "account_segment": "enterprise"},
            {"trigger_pattern": ["payment_friction_high", "eb_silent"], "intervention_type": "executive_business_review", "outcome": "failed", "account_segment": "smb"},
            {"trigger_pattern": ["payment_friction_high", "eb_silent"], "intervention_type": "executive_business_review", "outcome": "failed", "account_segment": "smb"},
        ]

    def match_interventions(self, current_signal_pattern: SignalPattern) -> List[InterventionRecommendation]:
        """
        Finds closest historical matches based on simple tag-overlap and segment-match scoring.
        Ranks by historical success rate. Returns top 3.
        """
        logger.info(f"Matching interventions for tags: {current_signal_pattern.tags} (Segment: {current_signal_pattern.account_segment})")
        
        target_tags = set(current_signal_pattern.tags)
        intervention_stats = {} # { "intervention_type": {"success": int, "total": int, "score": float} }
        
        for outcome in self.historical_outcomes:
            row_tags = set(outcome["trigger_pattern"])
            
            # Simple scoring: Jaccard-like tag overlap + Segment match bonus
            overlap = len(target_tags.intersection(row_tags))
            if overlap == 0:
                continue
                
            score = overlap / max(len(target_tags), len(row_tags))
            # Segment match is a tie-breaker / bonus
            if outcome["account_segment"] == current_signal_pattern.account_segment:
                score += 0.2
                
            # We only aggregate stats for rows that meet a minimum relevance threshold
            if score > 0.4:
                itype = outcome["intervention_type"]
                if itype not in intervention_stats:
                    intervention_stats[itype] = {"success": 0, "total": 0, "relevance_score": score}
                
                intervention_stats[itype]["total"] += 1
                if outcome["outcome"] == "succeeded":
                    intervention_stats[itype]["success"] += 1

        # Calculate success rates and format output
        recommendations = []
        for itype, stats in intervention_stats.items():
            success_rate = stats["success"] / stats["total"] if stats["total"] > 0 else 0
            
            # Formatting the plain statement for the CSM
            statement = f"Worked {stats['success']} of {stats['total']} times in similar accounts"
            
            recommendations.append(InterventionRecommendation(
                intervention_type=itype,
                track_record_statement=statement,
                success_rate=success_rate
            ))
            
        # Rank by success rate (descending)
        recommendations.sort(key=lambda x: x.success_rate, reverse=True)
        
        # Return Top 3
        return recommendations[:3]
