from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import os

from database import engine, Base
from routes import auth, machines, sensors, predictions, alerts, reports, analytics

# Create all tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="EdgeGen Predict API",
    description="Industrial Predictive Maintenance Copilot",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(machines.router, prefix="/api/machines", tags=["Machines"])
app.include_router(sensors.router, prefix="/api/sensors", tags=["Sensors"])
app.include_router(predictions.router, prefix="/api/predictions", tags=["Predictions"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["Alerts"])
app.include_router(reports.router, prefix="/api/reports", tags=["Reports"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "EdgeGen Predict"}
