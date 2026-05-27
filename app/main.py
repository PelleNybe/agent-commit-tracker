from fastapi import FastAPI, Request, Depends, Header
from dotenv import load_dotenv
import logging
from typing import Optional

from app.security import validate_github_webhook
from app.parser import parse_pull_request_payload
from app.github_client import GitHubAppClient

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Agent-Commit Tracker", description="A microservice to track AI agent commits.")
github_client = GitHubAppClient()

@app.post("/webhook")
async def github_webhook(
    request: Request,
    x_github_event: Optional[str] = Header(None),
    is_valid: bool = Depends(validate_github_webhook)
):
    """
    Endpoint to receive GitHub webhooks.
    """
    if x_github_event != "pull_request":
        logger.info(f"Ignoring non-pull_request event: {x_github_event}")
        return {"status": "success", "message": "Event ignored"}

    try:
        payload = await request.json()
    except Exception as e:
        logger.error(f"Failed to parse JSON body: {e}")
        return {"status": "error", "message": "Invalid JSON body"}

    action = payload.get("action")
    if action not in ["opened", "synchronize"]:
        logger.info(f"Ignoring pull_request action: {action}")
        return {"status": "success", "message": f"Action '{action}' ignored"}

    # Process the payload asynchronously
    parsed_data = await parse_pull_request_payload(payload)

    if parsed_data:
        pr_number, repo_full_name, installation_id, ai_context = parsed_data

        # Format the comment body
        comment_body = (
            f"🤖 **Agent-Commit Tracker Report**\n\n"
            f"**Type:** {ai_context.get('conversation_type')}\n"
            f"**Instruction:** {ai_context.get('instruction')}\n"
        )

        # Post the comment to the PR
        # This could be pushed to a background task in a real production app to return to GitHub faster
        github_client.post_pr_comment(
            installation_id=installation_id,
            repo_full_name=repo_full_name,
            pr_number=pr_number,
            comment_body=comment_body
        )

        return {"status": "success", "message": f"Comment posted on PR #{pr_number}"}
    else:
        return {"status": "error", "message": "Failed to parse PR payload"}
