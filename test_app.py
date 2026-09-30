from fastapi.testclient import TestClient
from app.main import app
import app.security as security
import hmac
import hashlib
import json
import pytest

client = TestClient(app)

# TestClient does not automatically trigger lifespan events unless used as a context manager.
# For tests, we explicitly trigger it for setup.
@pytest.fixture(autouse=True, scope="session")
def setup_db():
    with TestClient(app):
        yield

@pytest.fixture(autouse=True)
def clear_cache():
    # Clear the lru_cache before each test so monkeypatching works
    security.get_webhook_secret.cache_clear()

def test_webhook_missing_signature():
    response = client.post("/webhook", json={"action": "opened", "pull_request": {"number": 123}, "repository": {"full_name": "test/repo"}, "installation": {"id": 1}})
    assert response.status_code == 400
    assert response.json() == {"detail": "Missing X-Hub-Signature-256 header"}

def test_webhook_invalid_signature(monkeypatch):
    secret = "my_secret"
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", secret)
    response = client.post(
        "/webhook",
        json={"action": "opened", "pull_request": {"number": 123}, "repository": {"full_name": "test/repo"}, "installation": {"id": 1}},
        headers={"X-Hub-Signature-256": "sha256=invalid"}
    )
    assert response.status_code == 403
    assert response.json() == {"detail": "Invalid webhook signature"}

def test_webhook_valid_signature_ignored_event(monkeypatch):
    secret = "my_secret"
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", secret)

    payload = {"action": "opened", "pull_request": {"number": 123}, "repository": {"full_name": "test/repo"}, "installation": {"id": 1}}
    body = json.dumps(payload).encode("utf-8")

    mac = hmac.new(secret.encode("utf-8"), msg=body, digestmod=hashlib.sha256)
    signature = f"sha256={mac.hexdigest()}"

    response = client.post(
        "/webhook",
        content=body,
        headers={"X-Hub-Signature-256": signature, "X-GitHub-Event": "push"}
    )
    assert response.status_code == 200
    assert response.json() == {"status": "success", "message": "Event ignored"}

def test_webhook_valid_signature_ignored_action(monkeypatch):
    secret = "my_secret"
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", secret)

    payload = {"action": "closed", "pull_request": {"number": 123}, "repository": {"full_name": "test/repo"}, "installation": {"id": 1}}
    body = json.dumps(payload).encode("utf-8")

    mac = hmac.new(secret.encode("utf-8"), msg=body, digestmod=hashlib.sha256)
    signature = f"sha256={mac.hexdigest()}"

    response = client.post(
        "/webhook",
        content=body,
        headers={"X-Hub-Signature-256": signature, "X-GitHub-Event": "pull_request"}
    )
    assert response.status_code == 200
    assert response.json() == {"status": "success", "message": "Action 'closed' ignored"}

def test_security_headers():
    response = client.post("/webhook", json={})
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"
    assert "max-age=31536000" in response.headers.get("Strict-Transport-Security", "")
    assert response.headers.get("Content-Security-Policy") == "default-src 'self'"
    assert response.headers.get("X-XSS-Protection") == "1; mode=block"
    assert response.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert response.headers.get("Permissions-Policy") == "geolocation=(), microphone=(), camera=()"
    assert response.headers.get("Cache-Control") == "no-store"
    assert response.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert response.headers.get("Permissions-Policy") == "geolocation=(), microphone=(), camera=()"
    assert response.headers.get("Cache-Control") == "no-store"

def test_global_exception_handler(monkeypatch):
    # Monkeypatch parse_pull_request_payload to raise a random exception
    from app.main import parse_pull_request_payload
    def mock_parse(*args, **kwargs):
        raise ValueError("Simulated unexpected error")

    monkeypatch.setattr("app.main.parse_pull_request_payload", mock_parse)

    secret = "my_secret"
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", secret)

    payload = {"action": "opened", "pull_request": {"number": 123}, "repository": {"full_name": "test/repo"}, "installation": {"id": 1}}
    body = json.dumps(payload).encode("utf-8")

    mac = hmac.new(secret.encode("utf-8"), msg=body, digestmod=hashlib.sha256)
    signature = f"sha256={mac.hexdigest()}"

    response = client.post(
        "/webhook",
        content=body,
        headers={"X-Hub-Signature-256": signature, "X-GitHub-Event": "pull_request"}
    )

    assert response.status_code == 500
    assert response.json() == {"status": "error", "message": "Internal server error"}

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_payload_too_large():
    # Make a dummy payload that exceeds 2MB when encoded to JSON
    large_string = "a" * (2 * 1024 * 1024 + 100)
    payload = {"large_field": large_string}
    body = json.dumps(payload).encode("utf-8")

    response = client.post(
        "/webhook",
        content=body,
        headers={"Content-Length": str(len(body))}
    )

    assert response.status_code == 413
    assert response.json() == {"status": "error", "message": "Payload too large"}

def test_webhook_valid_signature_action_case_insensitive(monkeypatch):
    secret = "my_secret"
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", secret)

    payload = {"action": "  OPENED  ", "pull_request": {"number": 123}, "repository": {"full_name": "test/repo"}, "installation": {"id": 1}}
    body = json.dumps(payload).encode("utf-8")

    mac = hmac.new(secret.encode("utf-8"), msg=body, digestmod=hashlib.sha256)
    signature = f"sha256={mac.hexdigest()}"

    response = client.post(
        "/webhook",
        content=body,
        headers={"X-Hub-Signature-256": signature, "X-GitHub-Event": "pull_request"}
    )
    # The parsing fails because we aren't sending body in the PR object but we expect 200 indicating it got past the action check
    assert response.status_code == 200
    assert response.json() == {"status": "success", "message": "No AI Context found. Ignored."}

def test_webhook_valid_signature_action_edited(monkeypatch):
    secret = "my_secret"
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", secret)

    payload = {"action": "edited", "pull_request": {"number": 123}, "repository": {"full_name": "test/repo"}, "installation": {"id": 1}}
    body = json.dumps(payload).encode("utf-8")

    mac = hmac.new(secret.encode("utf-8"), msg=body, digestmod=hashlib.sha256)
    signature = f"sha256={mac.hexdigest()}"

    response = client.post(
        "/webhook",
        content=body,
        headers={"X-Hub-Signature-256": signature, "X-GitHub-Event": "pull_request"}
    )
    # The parsing fails because we aren't sending body in the PR object but we expect 200 indicating it got past the action check
    assert response.status_code == 200
    assert response.json() == {"status": "success", "message": "No AI Context found. Ignored."}

def test_missing_content_length(monkeypatch):
    import asyncio
    secret = "my_secret"
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", secret)

    # FastAPI's TestClient always injects Content-Length if body is provided.
    # We can test the middleware behavior by crafting a raw ASGI scope/receive.

    # Actually, a simpler way is just to patch TestClient to use httpx and remove the header,
    # or just use our httpx client directly, but let's test the endpoint manually.

    # Or, we can just patch request.headers.get in the middleware using mock,
    # but that's messy. Let's use httpx directly via AsgiTransport.
    import httpx

    transport = httpx.ASGITransport(app=app)

    async def run_test():
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
            # Send chunked request which omits Content-Length
            async def generate_chunks():
                yield b'{"action":"opened"}'
            response = await ac.post("/webhook", content=generate_chunks())
            assert response.status_code == 411
            assert response.json() == {"status": "error", "message": "Length Required"}

    asyncio.run(run_test())


def test_metrics_unauthorized():
    response = client.get("/metrics")
    assert response.status_code in [401, 422]

def test_metrics_authorized(monkeypatch):
    monkeypatch.setenv("METRICS_API_KEY", "test-key")
    # Actually API_KEY is evaluated at module load time in main.py, so monkeypatching os.environ won't work perfectly unless we reload.
    # We will just use the default-secret-key for tests
    response = client.get("/metrics", headers={"x-api-key": "default-secret-key"})
    assert response.status_code == 200
    assert "data" in response.json()
