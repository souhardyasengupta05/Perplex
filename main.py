from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import json
import statistics

app = FastAPI()

# Enable CORS for all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Load the telemetry data
with open('q-vercel-latency.json', 'r') as f:
    telemetry_data = json.load(f)

class MetricRequest(BaseModel):
    regions: List[str]
    threshold_ms: float = 180

class RegionMetrics(BaseModel):
    region: str
    avg_latency: float
    p95_latency: float
    avg_uptime: float
    breaches: int

@app.post("/metrics")
async def get_metrics(request: MetricRequest) -> List[RegionMetrics]:
    """
    Calculate metrics for specified regions
    """
    results = []

    for region in request.regions:
        # Filter data for the current region
        region_data = [record for record in telemetry_data if record['region'] == region]

        if not region_data:
            # If region not found, return zeros or skip
            continue

        # Extract latency and uptime values
        latencies = [record['latency_ms'] for record in region_data]
        uptimes = [record['uptime_pct'] for record in region_data]

        # Calculate metrics
        avg_latency = statistics.mean(latencies)

        # Calculate 95th percentile
        latencies_sorted = sorted(latencies)
        n = len(latencies_sorted)
        p95_index = int(0.95 * n)
        if p95_index >= n:
            p95_index = n - 1
        p95_latency = latencies_sorted[p95_index]

        avg_uptime = statistics.mean(uptimes)

        # Count breaches (records above threshold)
        breaches = sum(1 for latency in latencies if latency > request.threshold_ms)

        results.append(RegionMetrics(
            region=region,
            avg_latency=round(avg_latency, 2),
            p95_latency=round(p95_latency, 2),
            avg_uptime=round(avg_uptime, 3),
            breaches=breaches
        ))

    return results

@app.get("/health")
async def health_check():
    return {"status": "healthy", "message": "eShopCo Latency API is running"}

@app.get("/")
async def root():
    return {"message": "eShopCo Latency Monitoring API", "version": "1.0"}

# Export the app for Vercel
handler = app