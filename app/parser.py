import logging
import re
from typing import Any

from pydantic import BaseModel, Field, ValidationError

logger = logging.getLogger(__name__)

# Precompiled regular expressions for performance
HIDDEN_MARKDOWN_PATTERN = re.compile(
    r"<!--\s*AI Context:\s*(?:(?:Conversation\s+)?Type\s*[:=]\s*)?"
    r"(?P<type>[^|]+?)\s*\|\s*(?:Instruction|Prompt)\s*[:=]\s*"
    r"(?P<instruction>.*?)\s*-->",
    re.IGNORECASE | re.DOTALL,
)

PLAIN_TEXT_PATTERN = re.compile(
    r"AI Context:\s*(?:(?:Conversation\s+)?Type\s*[:=]\s*)?"
    r"(?P<type>[^\r\n]+?)[\r\n]+(?:Instruction|Prompt)\s*[:=]\s*"
    r"(?P<instruction>.*?)(?:\n\s*\n|$)",
    re.IGNORECASE | re.DOTALL,
)

BOLD_STAR_PATTERN = re.compile(r"\*\*(.*?)\*\*")
BOLD_UNDERSCORE_PATTERN = re.compile(r"__(.*?)__")
ITALIC_STAR_PATTERN = re.compile(r"\*(.*?)\*")
ITALIC_UNDERSCORE_PATTERN = re.compile(r"_(.*?)_")


class PullRequest(BaseModel):
    """Validated GitHub Pull Request webhook subset."""

    number: int = Field(..., gt=0)
    body: str | None = Field(default="", max_length=1_000_000)


class Repository(BaseModel):
    """Validated GitHub Repository webhook subset."""

    full_name: str = Field(..., min_length=3, max_length=200)


class Installation(BaseModel):
    """Validated GitHub App Installation webhook subset."""

    id: int = Field(..., gt=0)


class WebhookPayload(BaseModel):
    """Validated GitHub Pull Request webhook payload."""

    action: str = Field(..., max_length=50)
    pull_request: PullRequest
    repository: Repository
    installation: Installation


def _clean_markdown_artifacts(text: str | None) -> str:
    """Remove bold/italic markdown artifacts like **, __, *, _ from extracted strings."""
    if not text:
        return ""
    cleaned = BOLD_STAR_PATTERN.sub(r"\1", text)
    cleaned = BOLD_UNDERSCORE_PATTERN.sub(r"\1", cleaned)
    cleaned = ITALIC_STAR_PATTERN.sub(r"\1", cleaned)
    cleaned = ITALIC_UNDERSCORE_PATTERN.sub(r"\1", cleaned)
    return cleaned.strip()


def extract_all_ai_contexts(pr_body_or_commits: str | None) -> list[dict[str, str]]:
    """Extract all AI context blocks from a PR body for multi-agent timeline stitching."""
    contexts: list[dict[str, str]] = []
    if not pr_body_or_commits or len(pr_body_or_commits) < 20:
        return contexts

    for hidden_match in HIDDEN_MARKDOWN_PATTERN.finditer(pr_body_or_commits):
        contexts.append(
            {
                "conversation_type": _clean_markdown_artifacts(hidden_match.group("type")),
                "instruction": _clean_markdown_artifacts(hidden_match.group("instruction")),
            }
        )

    if not contexts:
        for plain_match in PLAIN_TEXT_PATTERN.finditer(pr_body_or_commits):
            contexts.append(
                {
                    "conversation_type": _clean_markdown_artifacts(plain_match.group("type")),
                    "instruction": _clean_markdown_artifacts(plain_match.group("instruction")),
                }
            )

    return contexts


def extract_ai_context(pr_body_or_commits: str | None) -> dict[str, str] | None:
    """Extract the first AI context block (backwards-compatible helper)."""
    contexts = extract_all_ai_contexts(pr_body_or_commits)
    return contexts[0] if contexts else None


def parse_pull_request_payload(
    payload: dict[str, Any],
    delivery_id: str = "unknown",
) -> tuple[int, str, int, list[dict[str, str]]] | None:
    """Validate and parse a GitHub Pull Request webhook payload."""
    try:
        validated = WebhookPayload(**payload)
    except ValidationError as exc:
        logger.warning(
            "[Delivery: %s] Payload missing required fields or format is invalid: %s",
            delivery_id,
            exc,
        )
        return None

    pr_number = validated.pull_request.number
    repo_full_name = validated.repository.full_name
    installation_id = validated.installation.id
    pr_body = validated.pull_request.body or ""

    logger.info(
        "[Delivery: %s] Webhook received for PR #%d in %s",
        delivery_id,
        pr_number,
        repo_full_name,
    )
    ai_contexts = extract_all_ai_contexts(pr_body)
    return (pr_number, repo_full_name, installation_id, ai_contexts)
