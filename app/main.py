from fastapi import FastAPI, Request, Depends, Header, BackgroundTasks, HTTPException
from app.database import log_ai_commit, get_metrics, init_db
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
import logging
import time
from typing import Optional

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
app = FastAPI(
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


@app.get("/health")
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

@app.get("/metrics")
async def metrics_export(api_key: str = Depends(verify_api_key)):
    try:
        metrics = get_metrics()
        return {"status": "success", "data": metrics}
    except Exception as e:
        logger.error(f"Error fetching metrics: {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")
