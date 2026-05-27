import logging
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger(__name__)

def extract_ai_context(pr_body_or_commits: str) -> Dict[str, str]:
    """
    Mock function to extract AI context from PR body or commits.
    """
    # In a real scenario, this would parse the PR body or commits to determine
    # if it's a new conversation and extract instructions.

    # Simple mock logic based on keyword
    body = pr_body_or_commits.lower() if pr_body_or_commits else ""

    if "continue" in body:
        return {
            "conversation_type": "Ongoing Conversation",
            "instruction": "Continue with the previous plan."
        }
    else:
        return {
            "conversation_type": "New Conversation",
            "instruction": "Initial request to solve the problem."
        }

async def parse_pull_request_payload(payload: Dict[str, Any]) -> Optional[Tuple[int, str, int, Dict[str, str]]]:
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
