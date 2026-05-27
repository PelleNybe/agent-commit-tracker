import logging
from typing import Any, Dict

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def parse_pull_request_payload(payload: Dict[str, Any]) -> None:
    """
    Parses the JSON payload from a Pull Request webhook.
    Extracts the PR number and logs it.
    """
    if "pull_request" in payload and "number" in payload["pull_request"]:
        pr_number = payload["pull_request"]["number"]
        logger.info(f"Webhook received for PR #{pr_number}")
    else:
        logger.warning("Payload does not contain pull_request number information")
