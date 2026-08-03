import logging
import re
from typing import Any, Dict, Optional, Tuple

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

def extract_ai_context(pr_body_or_commits: str) -> Optional[Dict[str, str]]:
    """
    Extract AI context from PR body or commits.
    Looks for a hidden markdown comment or plain text block indicating AI context.
    """
    if not pr_body_or_commits:
        return None

    # 1. Try to find the hidden markdown comment format:
    # <!-- AI Context: Ongoing Conversation | Instruction: <Instruction> -->
    # <!-- AI Context: Type=New Conversation | Prompt=Verifiera att molnservern... -->
    hidden_match = HIDDEN_MARKDOWN_PATTERN.search(pr_body_or_commits)
    if hidden_match:
        return {
            "conversation_type": hidden_match.group("type").strip(),
            "instruction": hidden_match.group("instruction").strip()
        }

    # 2. Try to find the plain text format:
    # AI Context: New Conversation
    # Instruction: <Instruction>
    # (Ends at a double newline or end of string)
    plain_match = PLAIN_TEXT_PATTERN.search(pr_body_or_commits)
    if plain_match:
        return {
            "conversation_type": plain_match.group("type").strip(),
            "instruction": plain_match.group("instruction").strip()
        }

    return None

async def parse_pull_request_payload(payload: Dict[str, Any]) -> Optional[Tuple[int, str, int, Optional[Dict[str, str]]]]:
    """
    Parses the JSON payload from a Pull Request webhook.
    Returns a tuple of (pr_number, repo_full_name, installation_id, ai_context)
    if the payload is valid, otherwise returns None.
    """
    try:
        pr_number = payload["pull_request"]["number"]
        repo_full_name = payload["repository"]["full_name"]
        installation_id = payload["installation"]["id"]
        pr_body = payload["pull_request"].get("body", "")

        logger.info(f"Webhook received for PR #{pr_number} in {repo_full_name}")

        ai_context = extract_ai_context(pr_body)

        return (pr_number, repo_full_name, installation_id, ai_context)
    except KeyError as e:
        logger.warning(f"Payload missing required field: {e}")
        return None
