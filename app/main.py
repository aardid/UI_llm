"""Fire Risk Intelligence — Prototype API."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.data_loader import get_grid_data, get_region_stats, get_filters
from app.llm import generate_risk_report

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Fire Risk Intelligence", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/filters")
async def filters():
    return get_filters()


class GridRequest(BaseModel):
    ssp: str = "SSP2-4.5"
    period: str = "Mid-century"
    season: str = "Annual"
    threshold: str = ">=100 ha"
    driver: str = "Total"


@app.post("/api/grid")
async def grid(req: GridRequest):
    data = get_grid_data(req.ssp, req.period, req.season, req.threshold, req.driver)
    return {"cells": data, "count": len(data)}


class ReportRequest(BaseModel):
    region: str = "Canterbury"
    ssp: str = "SSP2-4.5"
    period: str = "Mid-century"
    season: str = "Annual"
    threshold: str = ">=100 ha"


@app.post("/api/report")
async def report(req: ReportRequest):
    stats = get_region_stats(req.region, req.ssp, req.period, req.season, req.threshold)
    narrative = await generate_risk_report(stats)
    return {"stats": stats, "narrative": narrative}


@app.post("/api/stats")
async def stats(req: ReportRequest):
    return get_region_stats(req.region, req.ssp, req.period, req.season, req.threshold)


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
