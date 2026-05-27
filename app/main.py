from fastapi import FastAPI, Request, Depends
from dotenv import load_dotenv
import logging

from app.security import validate_github_webhook
from app.parser import parse_pull_request_payload

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Agent-Commit Tracker", description="A microservice to track AI agent commits.")

@app.post("/webhook")
async def github_webhook(request: Request, is_valid: bool = Depends(validate_github_webhook)):
    """
    Endpoint to receive GitHub webhooks.
    """
    try:
        payload = await request.json()
    except Exception as e:
        logger.error(f"Failed to parse JSON body: {e}")
        return {"status": "error", "message": "Invalid JSON body"}

    # Process the payload asynchronously
    await parse_pull_request_payload(payload)

    return {"status": "success", "message": "Webhook processed successfully"}
