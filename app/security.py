import hmac
import hashlib
import os
from functools import lru_cache
from fastapi import Request, HTTPException, Header

@lru_cache()
def get_webhook_secret() -> str:
    """
    Caches the webhook secret to avoid repeated os.environ lookups.
    """
    return os.environ.get("GITHUB_WEBHOOK_SECRET")

async def validate_github_webhook(request: Request, x_hub_signature_256: str = Header(None)) -> bool:
    """
    Validates the incoming GitHub webhook using HMAC SHA-256.
    """
    if not x_hub_signature_256:
        raise HTTPException(status_code=400, detail="Missing X-Hub-Signature-256 header")

    secret = get_webhook_secret()
    if not secret:
        raise HTTPException(status_code=500, detail="GITHUB_WEBHOOK_SECRET environment variable not set")

    body = await request.body()

    # Calculate the expected signature
    mac = hmac.new(secret.encode("utf-8"), msg=body, digestmod=hashlib.sha256)
    expected_signature = f"sha256={mac.hexdigest()}"

    # Use hmac.compare_digest to prevent timing attacks
    if not hmac.compare_digest(expected_signature, x_hub_signature_256):
        raise HTTPException(status_code=403, detail="Invalid webhook signature")

    return True
