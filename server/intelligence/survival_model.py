"""
ClosedLoop Cox Proportional Hazards Time-Varying Model.
Handles episodic data transformation, training, validation, and live scoring.
"""
import pandas as pd
import numpy as np
from loguru import logger
import json
from datetime import datetime

try:
    from lifelines import CoxTimeVaryingFitter
    from lifelines.utils import to_episodic_format
except ImportError:
    CoxTimeVaryingFitter = None

class CTVFSurvivalEngine:
    def __init__(self):
        self.ctv = CoxTimeVaryingFitter(penalizer=0.1) if CoxTimeVaryingFitter else None
        
    def transform_to_episodic(self, raw_events_df: pd.DataFrame, accounts_df: pd.DataFrame) -> pd.DataFrame:
        """
        Converts standard time-series events into the episodic format required by Lifelines CTVF.
        
        Args:
            raw_events_df: Must contain 'id', 'time', 'champion_score', 'eb_score', 
                           'payment_friction', 'commitment_breaches'.
            accounts_df: Must contain 'id', 'duration_days' (from signup to churn or current), 
                         'churned_boolean'.
                         
        Returns:
            DataFrame with 'start', 'stop', 'id', 'event', and covariates.
        """
        logger.info("Transforming time-series events into episodic format for Cox model...")
        
        # MOCK IMPLEMENTATION logic for the complex to_episodic_format
        # In reality, to_episodic_format handles expanding the intervals.
        # episodic_df = to_episodic_format(
        #     base_df=accounts_df,
        #     prog_cov_df=raw_events_df,
        #     id_col='id',
        #     duration_col='duration_days',
        #     event_col='churned_boolean',
        #     time_col='time'
        # )
        
        # We mock the return structure for demonstration
        episodic_df = pd.DataFrame({
            'id': ['A', 'A', 'B'],
            'start': [0, 30, 0],
            'stop': [30, 60, 45],
            'churned_boolean': [0, 1, 0], # 1 only if it's the exact interval where churn happens
            'champion_engagement_score': [1.0, 0.2, 0.8],
            'eb_engagement_score': [1.0, 0.1, 0.9],
            'payment_friction_score': [0.1, 0.8, 0.1],
            'commitment_breach_count': [0, 2, 0]
        })
        return episodic_df

    def train_model(self, episodic_df: pd.DataFrame) -> dict:
        """
        Fits the CoxTimeVaryingFitter, extracts concordance index and coefficients.
        """
        if episodic_df.empty or len(episodic_df['id'].unique()) < 50:
            logger.warning("Not enough episodic data to train Cox Time Varying Model.")
            return {"status": "insufficient_data"}
            
        logger.info("Fitting CoxTimeVaryingFitter on historical episodic data...")
        self.ctv.fit(
            episodic_df, 
            id_col='id', 
            events_col='churned_boolean', 
            start_col='start', 
            stop_col='stop',
            show_progress=False
        )
        
        c_index = self.ctv.concordance_index_
        coefficients = self.ctv.params_.to_dict()
        
        logger.info(f"Model trained successfully. Concordance Index: {c_index:.3f}")
        
        # MOCK DB SAVE:
        # metadata = ModelMetadata(concordance_index=c_index, coefficients_json=json.dumps(coefficients), ...)
        # db.add(metadata)
        
        return {
            "status": "success",
            "concordance_index": c_index,
            "coefficients": coefficients,
            "historical_account_count": len(episodic_df['id'].unique())
        }

    def compute_live_score(self, account_id: str, current_covariates: pd.DataFrame) -> dict:
        """
        Calculates the hazard ratio relative to the baseline and estimates days to threshold.
        """
        logger.info(f"Computing live CTVF risk score for {account_id}")
        
        if self.ctv is None or not hasattr(self.ctv, 'params_'):
            # Fallback handling
            return {"error": "Model not trained."}
            
        # 1. Predict partial hazard (relative risk compared to baseline)
        partial_hazard = self.ctv.predict_partial_hazard(current_covariates).iloc[0]
        
        # 2. Estimate days-to-churn-risk-threshold
        estimated_days = 180
        if partial_hazard > 2.0:
            estimated_days = 45
        elif partial_hazard > 1.2:
            estimated_days = 90
            
        return {
            "account_id": account_id,
            "partial_hazard_ratio": float(partial_hazard),
            "estimated_survival_days": estimated_days,
            "risk_status": "high" if estimated_days <= 60 else "normal",
            "timestamp": datetime.utcnow().isoformat(),
            "partial_signal_set": False # In prod, check if mesh features were None
        }

# --- For Mock Initialisation to prevent errors when endpoints are hit ---
global_engine = CTVFSurvivalEngine()
