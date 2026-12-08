import hashlib
import hmac
import json
from collections.abc import Mapping
from pathlib import Path

import aiosqlite
import pytest
from fastapi.testclient import TestClient

from app.config import get_settings


def _sign(secret: str, payload: Mapping[str, object]) -> tuple[bytes, str]:
    body = json.dumps(payload).encode("utf-8")
    mac = hmac.new(secret.encode("utf-8"), msg=body, digestmod=hashlib.sha256)
    return body, f"sha256={mac.hexdigest()}"


def test_setup_privacy_and_terms_pages(client: TestClient) -> None:
    setup = client.get("/setup?installation_id=98765&setup_action=install")
    assert setup.status_code == 200
    assert "#98765" in setup.text
    assert "AI Context" in setup.text

    # Ensure query params are HTML-escaped against reflected XSS
    xss_setup = client.get("/setup?installation_id=<script>alert(1)</script>")
    assert xss_setup.status_code == 200
    assert "<script>alert(1)</script>" not in xss_setup.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in xss_setup.text

    privacy = client.get("/privacy")
    assert privacy.status_code == 200
    assert "Privacy Policy" in privacy.text

    terms = client.get("/terms")
    assert terms.status_code == 200
    assert "Terms of Service" in terms.text


def test_webhook_ping_and_installation_events(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "app-webhook-secret"
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", secret)
    get_settings.cache_clear()

    ping_body, ping_sig = _sign(secret, {"zen": "Keep it logically awesome."})
    ping_resp = client.post(
        "/webhook",
        content=ping_body,
        headers={"X-Hub-Signature-256": ping_sig, "X-GitHub-Event": "ping"},
    )
    assert ping_resp.status_code == 200
    assert ping_resp.json() == {"status": "success", "message": "pong"}

    inst_body, inst_sig = _sign(secret, {"action": "created", "installation": {"id": 42}})
    inst_resp = client.post(
        "/webhook",
        content=inst_body,
        headers={"X-Hub-Signature-256": inst_sig, "X-GitHub-Event": "installation"},
    )
    assert inst_resp.status_code == 200
    assert inst_resp.json() == {"status": "success", "message": "Installation 'created' recorded"}


@pytest.mark.asyncio
async def test_marketplace_purchase_webhook_persists_event(
    client: TestClient,
    isolated_env: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "marketplace-secret"
    monkeypatch.setenv("GITHUB_MARKETPLACE_WEBHOOK_SECRET", secret)
    get_settings.cache_clear()

    payload: dict[str, object] = {
        "action": "purchased",
        "effective_date": "2026-12-02T12:00:00+00:00",
        "marketplace_purchase": {
            "account": {"id": 1001, "login": "octocat", "type": "User"},
            "plan": {"id": 1, "name": "Free"},
        },
    }
    body, sig = _sign(secret, payload)

    resp = client.post(
        "/marketplace/webhook",
        content=body,
        headers={
            "X-Hub-Signature-256": sig,
            "X-GitHub-Event": "marketplace_purchase",
            "X-GitHub-Delivery": "mkt-del-1",
        },
    )
    assert resp.status_code == 200
    assert resp.json() == {
        "status": "success",
        "message": "Marketplace action 'purchased' recorded",
    }

    async with (
        aiosqlite.connect(str(isolated_env)) as db,
        db.execute(
            "SELECT delivery_id, action, account_login, plan_name FROM marketplace_events"
        ) as cursor,
    ):
        row = await cursor.fetchone()
        assert row == ("mkt-del-1", "purchased", "octocat", "Free")


def test_marketplace_webhook_rejects_invalid_signature(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GITHUB_MARKETPLACE_WEBHOOK_SECRET", "marketplace-secret")
    get_settings.cache_clear()

    resp = client.post(
        "/marketplace/webhook",
        json={"action": "purchased"},
        headers={
            "X-Hub-Signature-256": "sha256=bad",
            "X-GitHub-Event": "marketplace_purchase",
        },
    )
    assert resp.status_code == 403
