from fastapi import FastAPI, Request, Depends, Header, BackgroundTasks, HTTPException
from contextlib import asynccontextmanager
from app.database import log_ai_commit, get_metrics, init_db
from fastapi.responses import JSONResponse
from fastapi import Response
from fastapi.responses import HTMLResponse

from dotenv import load_dotenv
import logging
import time
from typing import Optional

from pydantic import BaseModel, Field
from typing import Dict, Any

class HealthResponse(BaseModel):
    status: str = Field(..., json_schema_extra={"example": "ok"})

class MetricsData(BaseModel):
    total_prs_tracked: int = Field(..., ge=0)
    ai_types_breakdown: Dict[str, int]

class MetricsResponse(BaseModel):
    status: str = Field(..., json_schema_extra={"example": "success"})
    data: MetricsData


from app.security import validate_github_webhook
from app.parser import parse_pull_request_payload
from app.github_client import GitHubAppClient

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Disable OpenAPI docs (Swagger, ReDoc) as this is a headless internal microservice.
# This reduces memory footprint and minimizes attack surface.
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize the database
    init_db()
    yield
    # Shutdown: Clean up resources if needed

app = FastAPI(
    lifespan=lifespan,
    title="Agent-Commit Tracker",
    description="A microservice to track AI agent commits.",
    docs_url=None,
    redoc_url=None,
    openapi_url=None
)

github_client = GitHubAppClient()

import uuid

@app.middleware("http")
async def global_exception_and_security_middleware(request: Request, call_next):
    """
    Middleware to add security headers to all responses, log request timing,
    catch unhandled exceptions, and enforce payload size limits to prevent DoS.
    """
    start_time = time.perf_counter()
    delivery_id = request.headers.get("X-GitHub-Delivery")
    if not delivery_id:
        delivery_id = f"generated-{uuid.uuid4()}"
    # Enforce maximum payload size (e.g., 2MB) and require Content-Length
    if request.method in ["POST", "PUT", "PATCH"]:
        content_length = request.headers.get("Content-Length")
        if not content_length:
            logger.warning(f"[Delivery: {delivery_id}] Missing Content-Length header")
            return JSONResponse(
                status_code=411,
                content={"status": "error", "message": "Length Required"}
            )
        try:
            if int(content_length) > 2 * 1024 * 1024:
                logger.warning(f"[Delivery: {delivery_id}] Payload too large: {content_length} bytes")
                return JSONResponse(
                    status_code=413,
                    content={"status": "error", "message": "Payload too large"}
                )
        except ValueError:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "Invalid Content-Length"}
            )

    try:
        response = await call_next(request)
    except Exception as exc:
        logger.error(f"[Delivery: {delivery_id}] Unhandled exception during request {request.method} {request.url.path}: {exc}", exc_info=True)
        response = JSONResponse(
            status_code=500,
            content={"status": "error", "message": "Internal server error"}
        )

    process_time = time.perf_counter() - start_time
    if request.url.path != "/health":
        logger.info(f"[Delivery: {delivery_id}] Request: {request.method} {request.url.path} - Completed in {process_time:.4f}s")

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Content-Security-Policy"] = "default-src 'self'"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    response.headers["Cache-Control"] = "no-store"

    return response


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint for container orchestrators (e.g., Google Cloud Run, Kubernetes).
    """
    return {"status": "ok"}


@app.post("/webhook")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_github_event: Optional[str] = Header(None),
    x_github_delivery: Optional[str] = Header(None),
    is_valid: bool = Depends(validate_github_webhook)
):
    """
    Endpoint to receive GitHub webhooks.
    """
    delivery_id = x_github_delivery or f"generated-{uuid.uuid4()}"

    if x_github_event != "pull_request":
        logger.info(f"[Delivery: {delivery_id}] Ignoring non-pull_request event: {x_github_event}")
        return JSONResponse(content={"status": "success", "message": "Event ignored"})

    try:
        payload = await request.json()
    except Exception as e:
        logger.error(f"[Delivery: {delivery_id}] Failed to parse JSON body: {e}")
        return JSONResponse(status_code=400, content={"status": "error", "message": "Invalid JSON body"})

    if not isinstance(payload, dict):
        logger.error(f"[Delivery: {delivery_id}] JSON payload is not a dictionary")
        return JSONResponse(status_code=400, content={"status": "error", "message": "Invalid JSON body format"})

    action = payload.get("action", "").lower().strip()
    if action not in ["opened", "synchronize", "edited"]:
        logger.info(f"[Delivery: {delivery_id}] Ignoring pull_request action: {action}")
        return JSONResponse(content={"status": "success", "message": f"Action '{action}' ignored"})

    # Process the payload synchronously
    parsed_data = parse_pull_request_payload(payload, delivery_id)

    if parsed_data:
        pr_number, repo_full_name, installation_id, ai_context = parsed_data

        if not ai_context:
            logger.info(f"[Delivery: {delivery_id}] No AI Context found for PR #{pr_number}. Ignored.")
            return JSONResponse(content={"status": "success", "message": "No AI Context found. Ignored."})

        # Post the comment to the PR in a background task
        # This prevents blocking the webhook response while waiting for the GitHub API
        background_tasks.add_task(
            github_client.post_pr_comment,
            installation_id=installation_id,
            repo_full_name=repo_full_name,
            pr_number=pr_number,
            ai_contexts=ai_context,
            delivery_id=delivery_id
        )

        # Log to database asynchronously
        background_tasks.add_task(
            log_ai_commit,
            repo_full_name=repo_full_name,
            pr_number=pr_number,
            action=action,
            ai_contexts=ai_context
        )

        return JSONResponse(content={"status": "success", "message": f"Comment task queued for PR #{pr_number}"})
    else:
        return JSONResponse(status_code=400, content={"status": "error", "message": "Failed to parse PR payload"})

# Feature 5: Historical AI-Contribution Metrics (Headless Export)
import os
API_KEY = os.environ.get("METRICS_API_KEY", "default-secret-key")

def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API Key")

@app.get("/metrics", response_model=MetricsResponse)
async def metrics_export(api_key: str = Depends(verify_api_key)):
    try:
        metrics = await get_metrics()
        return {"status": "success", "data": metrics}
    except Exception as e:
        logger.error(f"Error fetching metrics: {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")

@app.get("/", response_class=HTMLResponse)
async def root():
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Agent-Commit Tracker</title>
        <style>
            body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background-color: #0d1117; color: #c9d1d9; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
            .container { text-align: center; padding: 2rem; background: #161b22; border: 1px solid #30363d; border-radius: 6px; box-shadow: 0 4px 12px rgba(0,0,0,0.5); max-width: 600px; }
            h1 { color: #58a6ff; margin-bottom: 0.5rem; }
            p { font-size: 1.1rem; line-height: 1.5; color: #8b949e; }
            .badge { display: inline-block; padding: 4px 8px; margin-top: 1rem; border-radius: 2em; background-color: rgba(46,160,67,0.15); color: #3fb950; font-weight: 600; font-size: 0.9em; border: 1px solid rgba(46,160,67,0.4); }
            a { color: #58a6ff; text-decoration: none; }
            a:hover { text-decoration: underline; }
            .footer { margin-top: 2rem; font-size: 0.85rem; color: #484f58; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Agent-Commit Tracker</h1>
            <p>The microservice is running successfully.</p>
            <div class="badge">Status: Online</div>
            <p style="margin-top: 2rem;">Listening for GitHub Webhooks to track and audit AI-generated code.</p>
            <div class="footer">
                Developed by <a href="https://pellenybe.github.io" target="_blank">Pelle Nyberg</a> | <a href="https://coraxcolab.com" target="_blank">Corax CoLAB</a>
            </div>
        </div>
    </body>
    </html>
    """

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_ui(api_key: str = Depends(verify_api_key)):
    metrics = await get_metrics()
    total = metrics["total_prs_tracked"]
    breakdown = metrics["ai_types_breakdown"]

    # Generate simple CSS bars
    bars_html = ""
    if breakdown:
        max_val = max(breakdown.values())
        for m_type, m_count in sorted(breakdown.items(), key=lambda item: item[1], reverse=True):
            width = max(5, int((m_count / max_val) * 100))
            bars_html += f"""
            <div class="bar-row">
                <div class="bar-label">{m_type} ({m_count})</div>
                <div class="bar-container">
                    <div class="bar" style="width: {width}%;"></div>
                </div>
            </div>
            """
    else:
        bars_html = "<p class='empty-state'>No AI commits tracked yet.</p>"

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Metrics Dashboard | Agent-Commit Tracker</title>
        <style>
            body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background-color: #0d1117; color: #c9d1d9; margin: 0; padding: 2rem; }}
            .container {{ max-width: 800px; margin: 0 auto; background: #161b22; border: 1px solid #30363d; border-radius: 6px; padding: 2rem; }}
            h1, h2 {{ color: #58a6ff; border-bottom: 1px solid #21262d; padding-bottom: 0.5rem; }}
            .stat-box {{ display: inline-block; background: #21262d; border: 1px solid #30363d; border-radius: 6px; padding: 1.5rem 2rem; text-align: center; margin-bottom: 2rem; }}
            .stat-number {{ font-size: 3rem; font-weight: bold; color: #3fb950; line-height: 1; margin: 0.5rem 0; }}
            .stat-label {{ color: #8b949e; text-transform: uppercase; font-size: 0.85rem; letter-spacing: 1px; }}
            .bar-row {{ margin-bottom: 1rem; }}
            .bar-label {{ margin-bottom: 0.25rem; font-size: 0.9rem; font-weight: 600; }}
            .bar-container {{ width: 100%; background-color: #21262d; border-radius: 4px; overflow: hidden; }}
            .bar {{ height: 24px; background-color: #a371f7; border-radius: 4px; transition: width 0.5s ease-in-out; }}
            .empty-state {{ color: #8b949e; font-style: italic; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Agent-Commit Metrics</h1>

            <div class="stat-box">
                <div class="stat-label">Total Tracked</div>
                <div class="stat-number">{total}</div>
            </div>

            <h2>AI Contribution Types</h2>
            <div class="chart">
                {bars_html}
            </div>
        </div>
    </body>
    </html>
    """

@app.get("/badge")
async def badge_ui():
    metrics = await get_metrics()
    total = metrics["total_prs_tracked"]

    # Simple SVG badge generation (similar to shields.io style)
    label = "AI Commits"
    value = str(total)

    # Calculate widths roughly
    label_width = len(label) * 7 + 10
    value_width = len(value) * 8 + 14
    total_width = label_width + value_width

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{total_width}" height="20">
  <linearGradient id="b" x2="0" y2="100%">
    <stop offset="0" stop-color="#bbb" stop-opacity=".1"/>
    <stop offset="1" stop-opacity=".1"/>
  </linearGradient>
  <mask id="a">
    <rect width="{total_width}" height="20" rx="3" fill="#fff"/>
  </mask>
  <g mask="url(#a)">
    <rect width="{label_width}" height="20" fill="#555"/>
    <rect x="{label_width}" width="{value_width}" height="20" fill="#007ec6"/>
    <rect width="{total_width}" height="20" fill="url(#b)"/>
  </g>
  <g fill="#fff" text-anchor="middle" font-family="DejaVu Sans,Verdana,Geneva,sans-serif" font-size="11">
    <text x="{label_width/2}" y="15" fill="#010101" fill-opacity=".3">{label}</text>
    <text x="{label_width/2}" y="14">{label}</text>
    <text x="{label_width + value_width/2}" y="15" fill="#010101" fill-opacity=".3">{value}</text>
    <text x="{label_width + value_width/2}" y="14">{value}</text>
  </g>
</svg>"""

    return Response(content=svg, media_type="image/svg+xml")
