import hashlib
import hmac
import json
import xml.etree.ElementTree as ET
from collections.abc import Mapping

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.database import log_ai_commit
from app.main import app


def _sign_payload(secret: str, payload: Mapping[str, object]) -> tuple[bytes, str]:
    body = json.dumps(payload).encode("utf-8")
    mac = hmac.new(secret.encode("utf-8"), msg=body, digestmod=hashlib.sha256)
    return body, f"sha256={mac.hexdigest()}"


def test_health_check(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_landing_page_and_csp_nonce(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "Agent-Commit Tracker" in response.text
    csp = response.headers.get("Content-Security-Policy", "")
    assert "style-src 'nonce-" in csp
    assert "X-XSS-Protection" not in response.headers
    assert response.headers.get("Cache-Control") == "no-store"


def test_webhook_missing_signature(client: TestClient) -> None:
    response = client.post(
        "/webhook",
        json={
            "action": "opened",
            "pull_request": {"number": 123},
            "repository": {"full_name": "test/repo"},
            "installation": {"id": 1},
        },
    )
    assert response.status_code == 400
    assert response.json() == {"detail": "Missing X-Hub-Signature-256 header"}


def test_webhook_invalid_signature(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", "my_secret")
    get_settings.cache_clear()

    response = client.post(
        "/webhook",
        json={
            "action": "opened",
            "pull_request": {"number": 123},
            "repository": {"full_name": "test/repo"},
            "installation": {"id": 1},
        },
        headers={"X-Hub-Signature-256": "sha256=invalid"},
    )
    assert response.status_code == 403
    assert response.json() == {"detail": "Invalid webhook signature"}


def test_webhook_valid_signature_ignored_event(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "my_secret"
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", secret)
    get_settings.cache_clear()

    payload = {
        "action": "opened",
        "pull_request": {"number": 123},
        "repository": {"full_name": "test/repo"},
        "installation": {"id": 1},
    }
    body, signature = _sign_payload(secret, payload)

    response = client.post(
        "/webhook",
        content=body,
        headers={"X-Hub-Signature-256": signature, "X-GitHub-Event": "push"},
    )
    assert response.status_code == 200
    assert response.json() == {"status": "success", "message": "Event ignored"}


def test_webhook_valid_signature_ignored_action(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "my_secret"
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", secret)
    get_settings.cache_clear()

    payload = {
        "action": "closed",
        "pull_request": {"number": 123},
        "repository": {"full_name": "test/repo"},
        "installation": {"id": 1},
    }
    body, signature = _sign_payload(secret, payload)

    response = client.post(
        "/webhook",
        content=body,
        headers={"X-Hub-Signature-256": signature, "X-GitHub-Event": "pull_request"},
    )
    assert response.status_code == 200
    assert response.json() == {"status": "success", "message": "Action 'closed' ignored"}


def test_webhook_action_case_insensitive_and_edited(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "my_secret"
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", secret)
    get_settings.cache_clear()

    for action in ("  OPENED  ", "edited"):
        payload = {
            "action": action,
            "pull_request": {"number": 123},
            "repository": {"full_name": "test/repo"},
            "installation": {"id": 1},
        }
        body, signature = _sign_payload(secret, payload)
        response = client.post(
            "/webhook",
            content=body,
            headers={"X-Hub-Signature-256": signature, "X-GitHub-Event": "pull_request"},
        )
        assert response.status_code == 200
        assert response.json() == {"status": "success", "message": "Audit task queued for PR #123"}


def test_security_headers(client: TestClient) -> None:
    response = client.post("/webhook", json={})
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"
    assert "max-age=31536000" in response.headers.get("Strict-Transport-Security", "")
    assert "default-src 'none'" in response.headers.get("Content-Security-Policy", "")
    assert response.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert response.headers.get("Permissions-Policy") == "geolocation=(), microphone=(), camera=()"
    assert response.headers.get("Cache-Control") == "no-store"


def test_global_exception_handler(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def mock_parse(*_args: object, **_kwargs: object) -> None:
        raise ValueError("Simulated unexpected error")

    monkeypatch.setattr("app.main.parse_pull_request_payload", mock_parse)
    secret = "my_secret"
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", secret)
    get_settings.cache_clear()

    payload = {
        "action": "opened",
        "pull_request": {"number": 123},
        "repository": {"full_name": "test/repo"},
        "installation": {"id": 1},
    }
    body, signature = _sign_payload(secret, payload)

    response = client.post(
        "/webhook",
        content=body,
        headers={"X-Hub-Signature-256": signature, "X-GitHub-Event": "pull_request"},
    )
    assert response.status_code == 500
    assert response.json() == {"status": "error", "message": "Internal server error"}


def test_payload_too_large(client: TestClient) -> None:
    large_body = json.dumps({"large_field": "a" * (2 * 1024 * 1024 + 100)}).encode("utf-8")
    response = client.post(
        "/webhook",
        content=large_body,
        headers={"Content-Length": str(len(large_body))},
    )
    assert response.status_code == 413
    assert response.json() == {"status": "error", "message": "Payload too large"}


@pytest.mark.asyncio
async def test_missing_content_length() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:

        async def generate_chunks() -> object:
            yield b'{"action":"opened"}'

        response = await ac.post("/webhook", content=generate_chunks())  # type: ignore[arg-type]
        assert response.status_code == 411
        assert response.json() == {"status": "error", "message": "Length Required"}


def test_metrics_fails_closed_when_key_unset(client: TestClient) -> None:
    response = client.get("/metrics", headers={"x-api-key": "default-secret-key"})
    assert response.status_code == 503


def test_metrics_unauthorized_and_authorized(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("METRICS_API_KEY", "super-secret-prod-key")
    get_settings.cache_clear()

    unauth = client.get("/metrics", headers={"x-api-key": "wrong-key"})
    assert unauth.status_code == 401

    missing = client.get("/metrics")
    assert missing.status_code == 401

    auth = client.get("/metrics", headers={"x-api-key": "super-secret-prod-key"})
    assert auth.status_code == 200
    body = auth.json()
    assert body["status"] == "success"
    assert body["data"]["total_prs_tracked"] == 0


@pytest.mark.asyncio
async def test_dashboard_escapes_xss_payloads(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("METRICS_API_KEY", "dashboard-key")
    get_settings.cache_clear()

    await log_ai_commit(
        repo_full_name="org/repo",
        pr_number=42,
        action="opened",
        ai_contexts=[
            {
                "conversation_type": "<script>alert('xss')</script>",
                "instruction": "Test XSS escaping",
            }
        ],
    )

    response = client.get("/dashboard", headers={"x-api-key": "dashboard-key"})
    assert response.status_code == 200
    assert "<script>alert('xss')</script>" not in response.text
    assert "&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;" in response.text


def test_badge_svg_and_cache_control(client: TestClient) -> None:
    response = client.get("/badge")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/svg+xml")
    assert response.headers["Cache-Control"] == "public, max-age=300"
    # Verify returned SVG is valid XML
    root = ET.fromstring(response.text)
    assert root.tag.endswith("svg")


@pytest.mark.asyncio
async def test_per_repo_badge_svg_and_label_escaping(client: TestClient) -> None:
    await log_ai_commit(
        repo_full_name="PelleNybe/demo-repo",
        pr_number=1,
        action="opened",
        ai_contexts=[{"conversation_type": "Feature", "instruction": "Init"}],
    )
    await log_ai_commit(
        repo_full_name="PelleNybe/demo-repo",
        pr_number=1,
        action="synchronize",
        ai_contexts=[{"conversation_type": "Feature", "instruction": "Update"}],
    )
    await log_ai_commit(
        repo_full_name="PelleNybe/demo-repo",
        pr_number=2,
        action="opened",
        ai_contexts=[{"conversation_type": "Bug", "instruction": "Fix"}],
    )

    # Case-insensitive repo lookup + DISTINCT pr_number count = 2
    response = client.get("/badge/pellenybe/demo-repo?label=AI+Audited")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "public, max-age=300"
    assert "AI Audited" in response.text
    assert ">2<" in response.text
    root = ET.fromstring(response.text)
    assert root.tag.endswith("svg")
