import asyncio
import logging
import secrets
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from app.config import get_settings
from app.database import (
    get_metrics,
    get_repo_tracked_count,
    init_db,
    log_ai_commit,
    log_marketplace_event,
)
from app.github_client import GitHubAppClient
from app.logging_config import configure_logging
from app.parser import parse_pull_request_payload
from app.security import (
    validate_github_webhook,
    validate_marketplace_webhook,
    verify_api_key,
)
from app.templates import (
    render_badge_svg,
    render_dashboard_page,
    render_landing_page,
    render_privacy_page,
    render_setup_page,
    render_terms_page,
)

_settings = get_settings()
configure_logging(level=_settings.log_level, log_format=_settings.log_format)
logger = logging.getLogger(__name__)

MARKETPLACE_ACTIONS = frozenset(
    {"purchased", "changed", "pending_change", "pending_change_cancelled", "cancelled"}
)


class HealthResponse(BaseModel):
    status: str = Field(..., json_schema_extra={"example": "ok"})


class MetricsData(BaseModel):
    total_prs_tracked: int = Field(..., ge=0)
    ai_types_breakdown: dict[str, int]


class MetricsResponse(BaseModel):
    status: str = Field(..., json_schema_extra={"example": "success"})
    data: MetricsData


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Initialize async resources on startup and release on shutdown."""
    await init_db()
    application.state.github_client = GitHubAppClient()
    yield


app = FastAPI(
    lifespan=lifespan,
    title="Agent-Commit Tracker",
    description="Autonomous GitHub App for tracking and auditing AI-generated Pull Requests.",
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


def get_github_client(request: Request) -> GitHubAppClient:
    """Retrieve the initialized GitHubAppClient from application state."""
    client: GitHubAppClient | None = getattr(request.app.state, "github_client", None)
    if client is None:
        client = GitHubAppClient()
        request.app.state.github_client = client
    return client


@app.middleware("http")
async def global_exception_and_security_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Enforce payload size limits, inject CSP nonces & security headers, and log timing."""
    start_time = time.perf_counter()
    delivery_id = request.headers.get("X-GitHub-Delivery") or f"generated-{uuid.uuid4()}"
    csp_nonce = secrets.token_urlsafe(16)
    request.state.csp_nonce = csp_nonce

    max_payload = get_settings().max_payload_bytes
    if request.method in {"POST", "PUT", "PATCH"}:
        content_length = request.headers.get("Content-Length")
        if not content_length:
            logger.warning("[Delivery: %s] Missing Content-Length header", delivery_id)
            response: Response = JSONResponse(
                status_code=411,
                content={"status": "error", "message": "Length Required"},
            )
            return _apply_security_headers(response, request.url.path, csp_nonce)

        try:
            parsed_length = int(content_length)
            if parsed_length < 0:
                raise ValueError("Negative Content-Length")
            if parsed_length > max_payload:
                logger.warning(
                    "[Delivery: %s] Payload too large: %d bytes",
                    delivery_id,
                    parsed_length,
                )
                response = JSONResponse(
                    status_code=413,
                    content={"status": "error", "message": "Payload too large"},
                )
                return _apply_security_headers(response, request.url.path, csp_nonce)
        except ValueError:
            response = JSONResponse(
                status_code=400,
                content={"status": "error", "message": "Invalid Content-Length"},
            )
            return _apply_security_headers(response, request.url.path, csp_nonce)

    try:
        response = await call_next(request)
    except Exception as exc:
        logger.error(
            "[Delivery: %s] Unhandled exception during %s %s: %s",
            delivery_id,
            request.method,
            request.url.path,
            exc,
            exc_info=True,
        )
        response = JSONResponse(
            status_code=500,
            content={"status": "error", "message": "Internal server error"},
        )

    process_time = time.perf_counter() - start_time
    if request.url.path != "/health":
        logger.info(
            "[Delivery: %s] %s %s -> %d (%.4fs)",
            delivery_id,
            request.method,
            request.url.path,
            response.status_code,
            process_time,
        )

    return _apply_security_headers(response, request.url.path, csp_nonce)


def _apply_security_headers(response: Response, path: str, csp_nonce: str) -> Response:
    """Attach modern OWASP security headers and route-appropriate cache policy."""
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Content-Security-Policy"] = (
        f"default-src 'none'; style-src 'nonce-{csp_nonce}'; img-src 'self'; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    )
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    if path.startswith("/badge"):
        response.headers["Cache-Control"] = "public, max-age=300"
    else:
        response.headers["Cache-Control"] = "no-store"
    return response


async def _process_pull_request_task(
    gh_client: GitHubAppClient,
    installation_id: int,
    repo_full_name: str,
    pr_number: int,
    action: str,
    ai_contexts: list[dict[str, str]],
    delivery_id: str,
) -> None:
    """Run PR audit/auto-detection off the event loop and persist metrics if AI was detected."""
    resolved_contexts = await asyncio.to_thread(
        gh_client.post_pr_comment,
        installation_id=installation_id,
        repo_full_name=repo_full_name,
        pr_number=pr_number,
        ai_contexts=ai_contexts,
        delivery_id=delivery_id,
    )
    if resolved_contexts:
        await log_ai_commit(
            repo_full_name=repo_full_name,
            pr_number=pr_number,
            action=action,
            ai_contexts=resolved_contexts,
        )


@app.get("/health", response_model=HealthResponse)
async def health_check() -> dict[str, str]:
    """Liveness/readiness endpoint for container orchestrators and uptime monitors."""
    return {"status": "ok"}


@app.post("/webhook")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_github_event: str | None = Header(default=None),
    x_github_delivery: str | None = Header(default=None),
    _is_valid: bool = Depends(validate_github_webhook),
    gh_client: GitHubAppClient = Depends(get_github_client),
) -> JSONResponse:
    """Receive and process verified GitHub App webhook events."""
    delivery_id = x_github_delivery or f"generated-{uuid.uuid4()}"

    if x_github_event == "ping":
        logger.info("[Delivery: %s] Received GitHub App ping event", delivery_id)
        return JSONResponse(content={"status": "success", "message": "pong"})

    if x_github_event == "installation":
        try:
            install_payload = await request.json()
            install_action = str(install_payload.get("action", "unknown"))
        except Exception:
            install_action = "unknown"
        logger.info(
            "[Delivery: %s] Processed GitHub App installation event: %s",
            delivery_id,
            install_action,
        )
        return JSONResponse(
            content={"status": "success", "message": f"Installation '{install_action}' recorded"}
        )

    if x_github_event != "pull_request":
        logger.info(
            "[Delivery: %s] Ignoring non-pull_request event: %s",
            delivery_id,
            x_github_event,
        )
        return JSONResponse(content={"status": "success", "message": "Event ignored"})

    try:
        payload = await request.json()
    except Exception as exc:
        logger.error("[Delivery: %s] Failed to parse JSON body: %s", delivery_id, exc)
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "Invalid JSON body"},
        )

    if not isinstance(payload, dict):
        logger.error("[Delivery: %s] JSON payload is not a dictionary", delivery_id)
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "Invalid JSON body format"},
        )

    action = str(payload.get("action", "")).lower().strip()
    if action not in {"opened", "synchronize", "edited"}:
        logger.info("[Delivery: %s] Ignoring pull_request action: %s", delivery_id, action)
        return JSONResponse(content={"status": "success", "message": f"Action '{action}' ignored"})

    parsed_data = parse_pull_request_payload(payload, delivery_id)
    if not parsed_data:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "Failed to parse PR payload"},
        )

    pr_number, repo_full_name, installation_id, ai_context = parsed_data

    # Queue background audit task even when explicit AI comments are absent so
    # Zero-Config Auto-Detection can inspect commit trailers and branch names.
    background_tasks.add_task(
        _process_pull_request_task,
        gh_client=gh_client,
        installation_id=installation_id,
        repo_full_name=repo_full_name,
        pr_number=pr_number,
        action=action,
        ai_contexts=ai_context,
        delivery_id=delivery_id,
    )

    return JSONResponse(
        content={"status": "success", "message": f"Audit task queued for PR #{pr_number}"}
    )


@app.post("/marketplace/webhook")
async def github_marketplace_webhook(
    request: Request,
    x_github_event: str | None = Header(default=None),
    x_github_delivery: str | None = Header(default=None),
    _is_valid: bool = Depends(validate_marketplace_webhook),
) -> JSONResponse:
    """Receive and persist verified GitHub Marketplace purchase lifecycle webhooks."""
    delivery_id = x_github_delivery or f"generated-{uuid.uuid4()}"

    if x_github_event == "ping":
        logger.info("[Delivery: %s] Received Marketplace ping event", delivery_id)
        return JSONResponse(content={"status": "success", "message": "pong"})

    if x_github_event != "marketplace_purchase":
        logger.info(
            "[Delivery: %s] Ignoring non-marketplace_purchase event: %s",
            delivery_id,
            x_github_event,
        )
        return JSONResponse(content={"status": "success", "message": "Event ignored"})

    try:
        payload = await request.json()
    except Exception as exc:
        logger.error("[Delivery: %s] Invalid Marketplace JSON payload: %s", delivery_id, exc)
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "Invalid JSON body"},
        )

    if not isinstance(payload, dict):
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "Invalid JSON body format"},
        )

    action = str(payload.get("action", "")).lower().strip()
    if action not in MARKETPLACE_ACTIONS:
        logger.info("[Delivery: %s] Ignoring unknown Marketplace action: %s", delivery_id, action)
        return JSONResponse(content={"status": "success", "message": f"Action '{action}' ignored"})

    purchase = payload.get("marketplace_purchase")
    if not isinstance(purchase, dict):
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "Missing marketplace_purchase object"},
        )

    account = purchase.get("account") or {}
    plan = purchase.get("plan") or {}
    account_id = int(account.get("id", 0))
    account_login = str(account.get("login", "unknown"))
    account_type = str(account.get("type", "User"))
    plan_id = int(plan.get("id", 0))
    plan_name = str(plan.get("name", "Free"))
    effective_date = payload.get("effective_date")

    # Persist synchronously before returning 200 (GitHub does not retry failed Marketplace events)
    await log_marketplace_event(
        delivery_id=delivery_id,
        action=action,
        account_id=account_id,
        account_login=account_login,
        account_type=account_type,
        plan_id=plan_id,
        plan_name=plan_name,
        effective_date=str(effective_date) if effective_date else None,
    )

    logger.info(
        "[Delivery: %s] Recorded Marketplace event '%s' for %s (%s) on plan '%s'",
        delivery_id,
        action,
        account_login,
        account_type,
        plan_name,
    )
    return JSONResponse(
        content={"status": "success", "message": f"Marketplace action '{action}' recorded"}
    )


@app.get("/metrics", response_model=MetricsResponse)
async def metrics_export(_api_key: str = Depends(verify_api_key)) -> dict[str, object]:
    """Export aggregated AI contribution metrics as JSON (API-key protected)."""
    try:
        metrics = await get_metrics()
        return {"status": "success", "data": metrics}
    except Exception as exc:
        logger.error("Error fetching metrics: %s", exc)
        raise HTTPException(status_code=500, detail="Internal Server Error") from exc


@app.get("/", response_class=HTMLResponse)
async def root(request: Request) -> HTMLResponse:
    """Serve the microservice status landing page."""
    nonce = getattr(request.state, "csp_nonce", "")
    return HTMLResponse(content=render_landing_page(nonce))


@app.get("/setup", response_class=HTMLResponse)
async def setup_page(
    request: Request,
    installation_id: str | None = None,
    setup_action: str | None = None,
) -> HTMLResponse:
    """Serve the GitHub Marketplace post-installation Setup URL page."""
    nonce = getattr(request.state, "csp_nonce", "")
    return HTMLResponse(content=render_setup_page(nonce, installation_id, setup_action))


@app.get("/privacy", response_class=HTMLResponse)
async def privacy_page(request: Request) -> HTMLResponse:
    """Serve the Privacy Policy page required for GitHub Marketplace listings."""
    nonce = getattr(request.state, "csp_nonce", "")
    return HTMLResponse(content=render_privacy_page(nonce))


@app.get("/terms", response_class=HTMLResponse)
async def terms_page(request: Request) -> HTMLResponse:
    """Serve the Terms of Service page for GitHub Marketplace listings."""
    nonce = getattr(request.state, "csp_nonce", "")
    return HTMLResponse(content=render_terms_page(nonce))


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_ui(
    request: Request,
    _api_key: str = Depends(verify_api_key),
) -> HTMLResponse:
    """Serve the authenticated HTML metrics dashboard."""
    metrics = await get_metrics()
    nonce = getattr(request.state, "csp_nonce", "")
    html_content = render_dashboard_page(
        total=metrics["total_prs_tracked"],
        breakdown=metrics["ai_types_breakdown"],
        nonce=nonce,
    )
    return HTMLResponse(content=html_content)


@app.get("/badge")
async def badge_ui(label: str = "AI Commits") -> Response:
    """Serve a dynamic shields.io-style SVG badge of total tracked AI commits."""
    metrics = await get_metrics()
    svg = render_badge_svg(metrics["total_prs_tracked"], label=label)
    return Response(content=svg, media_type="image/svg+xml")


@app.get("/badge/{owner}/{repo}")
async def repo_badge_ui(owner: str, repo: str, label: str = "AI Tracked PRs") -> Response:
    """Serve a per-repository dynamic SVG badge for embedding in repository READMEs."""
    count = await get_repo_tracked_count(f"{owner}/{repo}")
    svg = render_badge_svg(count, label=label)
    return Response(content=svg, media_type="image/svg+xml")
