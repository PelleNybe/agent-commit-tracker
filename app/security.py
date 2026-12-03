import hashlib
import hmac

from fastapi import Header, HTTPException, Request, status

from app.config import get_settings


async def _verify_hmac_signature(
    request: Request,
    x_hub_signature_256: str | None,
    secret: str | None,
    env_var_name: str,
) -> bool:
    """Validate incoming GitHub HMAC SHA-256 webhook signature."""
    if not x_hub_signature_256:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing X-Hub-Signature-256 header",
        )

    if not secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"{env_var_name} environment variable not set",
        )

    body = await request.body()
    mac = hmac.new(secret.encode("utf-8"), msg=body, digestmod=hashlib.sha256)
    expected_signature = f"sha256={mac.hexdigest()}"

    if not hmac.compare_digest(expected_signature, x_hub_signature_256):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid webhook signature",
        )

    return True


async def validate_github_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None),
) -> bool:
    """Validate incoming GitHub App webhook payloads using HMAC SHA-256."""
    secret = get_settings().github_webhook_secret
    return await _verify_hmac_signature(
        request=request,
        x_hub_signature_256=x_hub_signature_256,
        secret=secret,
        env_var_name="GITHUB_WEBHOOK_SECRET",
    )


async def validate_marketplace_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None),
) -> bool:
    """Validate incoming GitHub Marketplace webhook payloads using HMAC SHA-256."""
    settings = get_settings()
    secret = settings.github_marketplace_webhook_secret or settings.github_webhook_secret
    return await _verify_hmac_signature(
        request=request,
        x_hub_signature_256=x_hub_signature_256,
        secret=secret,
        env_var_name="GITHUB_MARKETPLACE_WEBHOOK_SECRET",
    )


def verify_api_key(x_api_key: str | None = Header(default=None)) -> str:
    """Verify the X-API-Key header using constant-time comparison (fail-closed)."""
    configured_key = get_settings().metrics_api_key
    if not configured_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Metrics API is disabled: METRICS_API_KEY is not configured",
        )

    if not x_api_key or not hmac.compare_digest(x_api_key, configured_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API Key",
        )

    return x_api_key
