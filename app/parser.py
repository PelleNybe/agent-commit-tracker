import logging
import re
from typing import Any, Dict, Optional, Tuple
from pydantic import BaseModel, Field, ValidationError

logger = logging.getLogger(__name__)

# Precompile regular expressions for better performance
HIDDEN_MARKDOWN_PATTERN = re.compile(
    r"<!--\s*AI Context:\s*(?:(?:Conversation\s+)?Type\s*[:=]\s*)?(?P<type>[^|]+?)\s*\|\s*(?:Instruction|Prompt)\s*[:=]\s*(?P<instruction>.*?)\s*-->",
    re.IGNORECASE | re.DOTALL
)

PLAIN_TEXT_PATTERN = re.compile(
    r"AI Context:\s*(?:(?:Conversation\s+)?Type\s*[:=]\s*)?(?P<type>[^\r\n]+?)[\r\n]+(?:Instruction|Prompt)\s*[:=]\s*(?P<instruction>.*?)(?:\n\s*\n|$)",
    re.IGNORECASE | re.DOTALL
)

# Precompile markdown cleaning regexes to avoid compiling them on every function call
BOLD_STAR_PATTERN = re.compile(r'\*\*(.*?)\*\*')
BOLD_UNDERSCORE_PATTERN = re.compile(r'__(.*?)__')
ITALIC_STAR_PATTERN = re.compile(r'\*(.*?)\*')
ITALIC_UNDERSCORE_PATTERN = re.compile(r'_(.*?)_')

class PullRequest(BaseModel):
    # Enforce positive PR numbers and max length on body to prevent memory exhaustion DoS
    number: int = Field(..., gt=0)
    body: Optional[str] = Field(default="", max_length=1_000_000)

class Repository(BaseModel):
    # Enforce reasonable length on repository name
    full_name: str = Field(..., max_length=200)

class Installation(BaseModel):
    # Enforce positive installation ID
    id: int = Field(..., gt=0)

class WebhookPayload(BaseModel):
    # Action names are short (e.g. "opened", "synchronize")
    action: str = Field(..., max_length=50)
    pull_request: PullRequest
    repository: Repository
    installation: Installation

def _clean_markdown_artifacts(text: str) -> str:
    """Removes bold/italic markdown artifacts like **, __, *, _ from extracted strings."""
    if not text:
        return ""
    # Strip ** and __
    text = BOLD_STAR_PATTERN.sub(r'\1', text)
    text = BOLD_UNDERSCORE_PATTERN.sub(r'\1', text)
    # Strip * and _
    text = ITALIC_STAR_PATTERN.sub(r'\1', text)
    text = ITALIC_UNDERSCORE_PATTERN.sub(r'\1', text)
    return text.strip()

def extract_all_ai_contexts(pr_body_or_commits: str) -> list[Dict[str, str]]:
    """
    Extract all AI contexts from PR body or commits for Conversation Stitching.
    Looks for hidden markdown comments or plain text blocks indicating AI context.
    """
    contexts = []
    if not pr_body_or_commits or len(pr_body_or_commits) < 20:
        return contexts

    # 1. Try to find the hidden markdown comment format:
    for hidden_match in HIDDEN_MARKDOWN_PATTERN.finditer(pr_body_or_commits):
        contexts.append({
            "conversation_type": _clean_markdown_artifacts(hidden_match.group("type")),
            "instruction": _clean_markdown_artifacts(hidden_match.group("instruction"))
        })

    # 2. Try to find the plain text format (if not found in markdown):
    if not contexts:
        for plain_match in PLAIN_TEXT_PATTERN.finditer(pr_body_or_commits):
            contexts.append({
                "conversation_type": _clean_markdown_artifacts(plain_match.group("type")),
                "instruction": _clean_markdown_artifacts(plain_match.group("instruction"))
            })

    return contexts

def extract_ai_context(pr_body_or_commits: str) -> Optional[Dict[str, str]]:
    """
    Extract the FIRST AI context from PR body or commits.
    Kept for backwards compatibility if needed, but we should use extract_all_ai_contexts.
    """
    contexts = extract_all_ai_contexts(pr_body_or_commits)
    return contexts[0] if contexts else None


def parse_pull_request_payload(payload: Dict[str, Any], delivery_id: str = "unknown") -> Optional[Tuple[int, str, int, list[Dict[str, str]]]]:
    """
    Parses the JSON payload from a Pull Request webhook.
    Returns a tuple of (pr_number, repo_full_name, installation_id, ai_context)
    if the payload is valid, otherwise returns None.
    """
    try:
        validated_payload = WebhookPayload(**payload)

        pr_number = validated_payload.pull_request.number
        repo_full_name = validated_payload.repository.full_name
        installation_id = validated_payload.installation.id
        pr_body = validated_payload.pull_request.body or ""

        logger.info(f"[Delivery: {delivery_id}] Webhook received for PR #{pr_number} in {repo_full_name}")

        ai_contexts = extract_all_ai_contexts(pr_body)

        return (pr_number, repo_full_name, installation_id, ai_contexts)
    except ValidationError as e:
        logger.warning(f"[Delivery: {delivery_id}] Payload missing required fields or format is invalid: {e}")
        return None
