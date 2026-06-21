# Day 17: ClosedLoop

ClosedLoop is the Customer Success Intelligence layer of AgentOS. It models churn risk by tracking the causal **Pre-Decision Signal Graph** rather than using lagging indicators. It leverages the `lifelines` Cox Proportional Hazards engine for survival analysis and natively folds in data from GhostCFO (Day 02) and NexusOps (Day 29).

## 4-Hour Build Checklist

- [x] **Hour 1: Infrastructure & Schema**
  - [x] Initialize FastAPI, Lifelines, and Tenacity.
  - [x] Create core PostgreSQL schema (`accounts`, `contacts`, `engagement_events`).
  - [x] Define `ModelMetadata` for versioning Cox PH coefficients.
  - [x] Scaffold `docker-compose.yml` for API (8016) and Celery Worker + Beat.

- [x] **Hour 2: Data Ingestion & Guardrails**
  - [x] Write generic Webhook endpoints for product and email telemetry.
  - [x] Build `CalendarConnector` with exponential backoff for MS Graph / Google.
  - [x] Implement the `validate_data_minimization` strict guardrail to instantly reject payloads containing free-text content (`body`, `message`, etc.).
  - [x] Implement `infer_contact_role` using LLaMa-3 / behavioral heuristics.
  - [x] Configure the `anonymize_stale_events` Celery job for the 18-month retention policy.

- [x] **Hour 3: The Intelligence Engine (Cox PH)**
  - [x] Build the Hybrid `ColdStartScorer` and `CTVFSurvivalEngine`.
  - [x] Write the Celery tasks that poll the AgentOS Mesh (`sync_mesh_signals`) using `AGENTOS_INTERNAL_SERVICE_TOKEN`.
  - [x] Wire the live scoring endpoint (`/api/v1/closedloop/accounts/{account_id}/risk`).
  - [x] Define the event-driven (10+ churns) and weekly retrain logic.

- [x] **Hour 4: Interventions & Dashboard UI**
  - [x] Seed the `InterventionMatcher` with 30 synthetic patterns.
  - [x] Generate the strict causal narrative via Claude 3.5.
  - [x] Build the React Dashboard inside `server/templates/react_dashboard.html` showing the Timeline, Survival Curve, and recommended actions.
  - [x] Enforce the Ethical Guardrail Disclaimer explicitly on the UI.

## Test Commands
```bash
# 1. Run the Pytest Suite (covers Role Inference, Pipeline, and 17 Adversarial Minimization test cases)
pytest tests/ -v

# 2. Simulate an incoming Product Telemetry webhook
curl -X POST http://localhost:8016/api/v1/closedloop/events/product \
  -H "Content-Type: application/json" \
  -d '{"account_id": "acc_123", "contact_email": "priya@acme.com", "event_type": "feature_used", "timestamp": "2026-06-21T10:00:00Z", "metadata": {"feature_name": "SSO"}}'

# 3. Simulate an adversarial payload (Should fail Data Minimization)
curl -X POST http://localhost:8016/api/v1/closedloop/events/product \
  -H "Content-Type: application/json" \
  -d '{"account_id": "acc_123", "contact_email": "priya@acme.com", "event_type": "email_received", "timestamp": "2026-06-21T10:00:00Z", "metadata": {"body": "I hate this product we are churning."}}'

# 4. Fetch the Account Risk Score
curl -X GET http://localhost:8016/api/v1/closedloop/accounts/acc_123/risk
```

## End-of-Day Milestone
The milestone is validated when you can seed 3 distinct synthetic accounts into the live system:
1. **Healthy Account**: Steady engagement, no missed QBRs.
2. **Champion-Silence Account**: The inferred champion hasn't logged an event in 25 days.
3. **GhostCFO + NexusOps Breached Account**: Moderate engagement, but GhostCFO reports days overdue and NexusOps reports 2 breached commitments.

Run the scoring pipeline via `/accounts/{id}/risk` and verify the React dashboard renders them in the correct hazard ordering (Account 3 and 2 flagged as High Risk). Ensure the Claude-generated causal narrative dynamically explains the exact penalty (e.g., "Your team committed to shipping X by Y; it's now overdue") rather than a generic score.
