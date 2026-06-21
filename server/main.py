"""
ClosedLoop Core API.
Provides endpoints for engagement ingestion and the CSM Dashboard.
"""
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from loguru import logger
from .api.ingestion import router as ingestion_router
from .api.scoring import router as scoring_router
from .api.interventions import router as intervention_router
from .api.accounts import router as accounts_router

app = FastAPI(title="ClosedLoop API", version="1.0.0")
app.include_router(ingestion_router)
app.include_router(scoring_router)
app.include_router(intervention_router)
app.include_router(accounts_router)

templates = Jinja2Templates(directory="Day17_ClosedLoop/server/templates")

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "closedloop"}

@app.get("/dashboard")
async def get_dashboard(request: Request):
    """
    Renders the React CSM Dashboard.
    """
    logger.info("Rendering ClosedLoop React CSM Dashboard")
    return templates.TemplateResponse("react_dashboard.html", {"request": request})
    

