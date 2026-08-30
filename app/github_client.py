import os
import logging
from typing import Dict
from github import Github, Auth
from github.GithubException import GithubException, RateLimitExceededException
from functools import lru_cache

logger = logging.getLogger(__name__)

class GitHubAppClient:
    def __init__(self):
        self.app_id = os.environ.get("GITHUB_APP_ID")
        self.private_key_path = os.environ.get("GITHUB_PRIVATE_KEY_PATH", "private-key.pem")

        self.is_configured = True
        self.app_auth = None

        if not self.app_id:
            logger.error("GITHUB_APP_ID is not set. GitHub App Client will not function correctly.")
            self.is_configured = False

        self.private_key = os.environ.get("GITHUB_PRIVATE_KEY")
        if not self.private_key:
            try:
                with open(self.private_key_path, "r") as key_file:
                    self.private_key = key_file.read()
            except FileNotFoundError:
                logger.error(f"Private key file not found at {self.private_key_path} and GITHUB_PRIVATE_KEY is not set.")
                self.private_key = ""
                self.is_configured = False

        if self.is_configured:
            # Instantiate AppAuth once. PyGithub handles internal caching of JWT and installation tokens.
            # This drastically reduces overhead compared to recreating the auth object per request.
            self.app_auth = Auth.AppAuth(self.app_id, self.private_key)

    @lru_cache(maxsize=128)
    def get_installation_client(self, installation_id: int) -> Github:
        """
        Authenticates as a specific GitHub App installation.
        Uses lru_cache to reuse the Github instance per installation,
        saving memory allocation and object creation overhead.
        """
        if not self.is_configured or not self.app_auth:
            raise RuntimeError("GitHubAppClient is not properly configured with App ID and Private Key.")

        auth = self.app_auth.get_installation_auth(installation_id)

        # Set a hard 15-second timeout on GitHub API requests to prevent thread starvation
        # if the external GitHub API hangs.
        return Github(auth=auth, timeout=15)

    def _sanitize_markdown_table_cell(self, text: str) -> str:
        """
        Sanitizes text to be safely displayed inside a Markdown table cell.
        Escapes pipe characters which would otherwise break the table structure.
        Replaces newlines with HTML <br> tags to support multiline text within a cell.
        """
        if not text:
            return ""

        # Replace Windows and Unix newlines with HTML line breaks
        sanitized = str(text).replace("\r\n", "<br>").replace("\n", "<br>")

        # Escape pipe characters
        return sanitized.replace("|", "\\|")

    def post_pr_comment(self, installation_id: int, repo_full_name: str, pr_number: int, ai_context: Dict[str, str], delivery_id: str = "unknown") -> None:
        """
        Posts a comment on a specific Pull Request. If a comment from the tracker already exists,
        it will update the existing comment to prevent spam.
        Implements exponential backoff for GitHub API requests.
        """
        if not self.is_configured:
            logger.error(f"[Delivery: {delivery_id}] Cannot post comment to PR #{pr_number} because GitHubAppClient is not configured.")
            return

        safe_type = self._sanitize_markdown_table_cell(ai_context.get('conversation_type', 'Unknown'))
        safe_instruction = self._sanitize_markdown_table_cell(ai_context.get('instruction', 'Unknown'))

        comment_body = (
            "🤖 **Agent-Commit Tracker Report**\n\n"
            "> **AI-Generated Context Detected**\n\n"
            "| 📝 Field | 💡 Value |\n"
            "|---|---|\n"
            f"| **Type** | {safe_type} |\n"
            f"| **Instruction** | {safe_instruction} |\n\n"
            "---\n"
            "*Powered by [Agent-Commit Tracker](https://github.com/PelleNybe/Agent-Commit-Tracker)*"
        )

        max_retries = 3
        base_delay = 2

        for attempt in range(max_retries + 1):
            try:
                client = self.get_installation_client(installation_id)
                repo = client.get_repo(repo_full_name)
                pr = repo.get_pull(pr_number)

                # Search for an existing comment
                existing_comment = None
                for comment in pr.get_issue_comments():
                    if comment.body and "🤖 **Agent-Commit Tracker Report**" in comment.body:
                        existing_comment = comment
                        break

                if existing_comment:
                    if existing_comment.body != comment_body:
                        existing_comment.edit(comment_body)
                        logger.info(f"[Delivery: {delivery_id}] Successfully updated existing comment (ID: {existing_comment.id}) on PR #{pr_number} in {repo_full_name}")
                    else:
                        logger.info(f"[Delivery: {delivery_id}] Existing comment (ID: {existing_comment.id}) on PR #{pr_number} in {repo_full_name} is already up to date. Skipping update.")
                else:
                    new_comment = pr.create_issue_comment(comment_body)
                    logger.info(f"[Delivery: {delivery_id}] Successfully posted new comment (ID: {new_comment.id}) on PR #{pr_number} in {repo_full_name}")

                # Success, exit the retry loop
                break

            except RateLimitExceededException as e:
                if attempt < max_retries:
                    delay = base_delay ** attempt
                    logger.warning(f"[Delivery: {delivery_id}] GitHub API Rate Limit Exceeded posting/updating comment on PR #{pr_number} in {repo_full_name}. Retrying in {delay} seconds... (Attempt {attempt + 1}/{max_retries})")
                    import time
                    time.sleep(delay)
                else:
                    logger.error(f"[Delivery: {delivery_id}] GitHub API Rate Limit Exceeded posting/updating comment on PR #{pr_number} in {repo_full_name}: {e}")
            except GithubException as e:
                # Handle other GitHub API exceptions (e.g., 500s or 502s) with retries
                if attempt < max_retries and getattr(e, 'status', 0) >= 500:
                    delay = base_delay ** attempt
                    logger.warning(f"[Delivery: {delivery_id}] GitHub API Server Error ({getattr(e, 'status', 'unknown')}) posting/updating comment on PR #{pr_number} in {repo_full_name}. Retrying in {delay} seconds... (Attempt {attempt + 1}/{max_retries})")
                    import time
                    time.sleep(delay)
                else:
                    logger.error(f"[Delivery: {delivery_id}] GitHub API Error posting/updating comment on PR #{pr_number} in {repo_full_name}: {e}")
                    break # Don't retry client errors (4xx)
            except Exception as e:
                logger.error(f"[Delivery: {delivery_id}] Unexpected error posting/updating comment on PR #{pr_number} in {repo_full_name}: {e}")
                break
