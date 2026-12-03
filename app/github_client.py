import logging
import time
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from github import Auth, Github
from github.GithubException import GithubException, RateLimitExceededException

from app.agent_detector import AgentDetectionResult, AgentDetector, CommitInfo
from app.classifier import PrClassifier
from app.config import get_settings
from app.llm_auditor import DiffAuditor
from app.repo_config import REPO_CONFIG_FILENAME, RepoTrackerConfig, parse_repo_config

TRACKER_HEADER = "🤖 **Agent-Commit Tracker Report**"

RISK_CATEGORIES: dict[str, tuple[str, ...]] = {
    "Security": ("security.py", "auth", "oauth", "jwt", ".env", ".pem", "secret"),
    "CI/CD": (".github/", ".gitlab-ci", "Jenkinsfile"),
    "Dependencies": (
        "pyproject.toml",
        "uv.lock",
        "requirements.txt",
        "package.json",
        "package-lock.json",
        "Cargo.toml",
        "go.mod",
        "pom.xml",
    ),
    "Infrastructure": ("Dockerfile", "docker-compose", "terraform", ".tf", "k8s/", "helm/"),
}

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BlastRadius:
    """Summary of Pull Request change magnitude."""

    files_changed: int = 0
    additions: int = 0
    deletions: int = 0


class GitHubAppClient:
    """Authenticates as a GitHub App installation and posts audited PR reports."""

    def __init__(self, max_cached_installations: int = 128) -> None:
        settings = get_settings()
        self.app_id = settings.github_app_id
        self.private_key_path = settings.github_private_key_path
        self.timeout = settings.github_api_timeout_seconds
        self._max_cached_installations = max_cached_installations
        self._client_cache: OrderedDict[int, Github] = OrderedDict()

        self.is_configured = True
        self.app_auth: Auth.AppAuth | None = None

        if not self.app_id:
            logger.error("GITHUB_APP_ID is not set. GitHubAppClient is disabled.")
            self.is_configured = False

        raw_key = settings.github_private_key or ""
        self.private_key = raw_key.replace("\\n", "\n").strip()
        if not self.private_key:
            key_path = Path(self.private_key_path)
            if key_path.is_file():
                self.private_key = key_path.read_text(encoding="utf-8")
            else:
                logger.error(
                    "Private key file not found at %s and GITHUB_PRIVATE_KEY is not set.",
                    self.private_key_path,
                )
                self.is_configured = False

        if self.is_configured and self.app_id:
            self.app_auth = Auth.AppAuth(self.app_id, self.private_key)

    def get_installation_client(self, installation_id: int) -> Github:
        """Return a cached PyGithub client for the given installation ID."""
        if not self.is_configured or not self.app_auth:
            raise RuntimeError(
                "GitHubAppClient is not properly configured with App ID and Private Key."
            )

        cached = self._client_cache.get(installation_id)
        if cached is not None:
            self._client_cache.move_to_end(installation_id)
            return cached

        auth = self.app_auth.get_installation_auth(installation_id)
        client = Github(auth=auth, timeout=self.timeout)
        self._client_cache[installation_id] = client
        if len(self._client_cache) > self._max_cached_installations:
            self._client_cache.popitem(last=False)
        return client

    @staticmethod
    def _sanitize_markdown_table_cell(text: str) -> str:
        """Sanitize text for safe rendering inside a GitHub Markdown table cell."""
        if not text:
            return ""
        sanitized = str(text).replace("\r\n", "<br>").replace("\n", "<br>")
        return sanitized.replace("|", "\\|")

    @staticmethod
    def _categorize_high_risk_files(
        filenames: list[str],
        repo_config: RepoTrackerConfig | None = None,
    ) -> dict[str, list[str]]:
        """Group modified sensitive files by risk category, honoring repo config."""
        cfg = repo_config or RepoTrackerConfig()
        categorized: dict[str, list[str]] = {}

        for filename in filenames:
            if any(ignored in filename for ignored in cfg.ignore_paths):
                continue

            matched = False
            if cfg.include_default_risk_paths:
                for category, patterns in RISK_CATEGORIES.items():
                    if any(pattern in filename for pattern in patterns):
                        categorized.setdefault(category, []).append(filename)
                        matched = True
                        break

            if (
                not matched
                and cfg.high_risk_paths
                and any(pattern in filename for pattern in cfg.high_risk_paths)
            ):
                categorized.setdefault("Custom", []).append(filename)

        return categorized

    @staticmethod
    def _load_repo_config(repo: Any, ref: str | None = None) -> RepoTrackerConfig:
        """Load optional .agent-tracker.yml from the repository, falling back to defaults."""
        try:
            kwargs: dict[str, Any] = {"ref": ref} if ref else {}
            content_file = repo.get_contents(REPO_CONFIG_FILENAME, **kwargs)
            if isinstance(content_file, list):
                return RepoTrackerConfig()
            decoded = content_file.decoded_content.decode("utf-8")
            return parse_repo_config(decoded)
        except Exception:
            return RepoTrackerConfig()

    def _build_comment_body(
        self,
        ai_contexts: list[dict[str, str]],
        categorized_risks: dict[str, list[str]],
        diff_text: str,
        blast_radius: BlastRadius | None = None,
        detection: AgentDetectionResult | None = None,
        min_audit_score: int = 50,
    ) -> str:
        """Render the formatted GitHub Markdown PR audit report."""
        table_rows = "".join(
            f"| {index} "
            f"| **{self._sanitize_markdown_table_cell(ctx.get('conversation_type', 'Unknown'))}** "
            f"| {self._sanitize_markdown_table_cell(ctx.get('instruction', 'Unknown'))} |\n"
            for index, ctx in enumerate(ai_contexts, start=1)
        )

        latest_context = ai_contexts[-1]
        safe_instruction = self._sanitize_markdown_table_cell(
            latest_context.get("instruction", "Unknown")
        )

        # Reviewer overview: Detected Agents + Blast Radius + AI-vs-Human ratio
        summary_parts: list[str] = []
        if detection and detection.detected_agents:
            agents_str = ", ".join(f"`{agent}`" for agent in detection.detected_agents)
            summary_parts.append(f"🤖 **Agents:** {agents_str}")
        if detection and detection.total_commits > 0:
            summary_parts.append(
                f"📊 **AI Commits:** {detection.ai_commits}/{detection.total_commits} "
                f"({detection.ai_ratio_pct}%)"
            )
        if blast_radius and blast_radius.files_changed > 0:
            summary_parts.append(
                f"💥 **Blast Radius:** {blast_radius.files_changed} files "
                f"(`+{blast_radius.additions}` / `-{blast_radius.deletions}`)"
            )
        overview_line = (" · ".join(summary_parts) + "\n\n") if summary_parts else ""

        risk_block = ""
        if categorized_risks:
            risk_lines = []
            for category, files in categorized_risks.items():
                shown = "`, `".join(files[:3])
                ellipsis = f" (+{len(files) - 3} more)" if len(files) > 3 else ""
                risk_lines.append(f"> - **{category}:** `{shown}`{ellipsis}")
            risk_block = (
                "> ⚠️ **High-Risk Files Modified — Extra Human Review Recommended**\n"
                + "\n".join(risk_lines)
                + "\n\n"
            )

        verification = DiffAuditor.analyze_diff(
            latest_context.get("instruction", ""),
            diff_text,
        )
        score = verification["score"]
        indicator = "🟢" if score >= 80 else ("🟡" if score >= min_audit_score else "🔴")
        threshold_note = (
            f" *(below repo threshold of {min_audit_score})*" if score < min_audit_score else ""
        )
        safe_summary = self._sanitize_markdown_table_cell(verification["summary"])

        return (
            f"{TRACKER_HEADER}\n\n"
            f"{overview_line}"
            f"{risk_block}"
            "### 🔍 AI Context Timeline\n"
            "| ⏱️ Step | 📝 Type | 💡 Instruction |\n"
            "|:---:|---|---|\n"
            f"{table_rows}\n"
            "<details>\n"
            f"<summary><b>🛡️ Automated Audit Result: {score}/100 {indicator}"
            f"{threshold_note}</b></summary>\n"
            "\n"
            f"> **Latest Instruction:** {safe_instruction}\n"
            ">\n"
            f"> **Analysis:** {safe_summary}\n"
            "</details>\n\n"
            "---\n"
            "<sub>*Tracked autonomously by "
            "[Agent-Commit Tracker](https://github.com/PelleNybe/agent-commit-tracker) | "
            "[Corax CoLAB](https://coraxcolab.com)*</sub>"
        )

    def post_pr_comment(
        self,
        installation_id: int,
        repo_full_name: str,
        pr_number: int,
        ai_contexts: list[dict[str, str]] | dict[str, str],
        delivery_id: str = "unknown",
    ) -> list[dict[str, str]]:
        """Audit a PR, post/update the tracker comment, apply labels, and return contexts."""
        if not self.is_configured:
            logger.error(
                "[Delivery: %s] Cannot post comment to PR #%d: GitHubAppClient is not configured.",
                delivery_id,
                pr_number,
            )
            return []

        explicit_contexts = [ai_contexts] if isinstance(ai_contexts, dict) else list(ai_contexts)
        max_retries = 3
        base_delay = 2

        for attempt in range(max_retries + 1):
            try:
                client = self.get_installation_client(installation_id)
                repo = client.get_repo(repo_full_name)
                pr = repo.get_pull(pr_number)

                head_ref = getattr(getattr(pr, "head", None), "ref", None)
                head_sha = getattr(getattr(pr, "head", None), "sha", None)
                repo_config = self._load_repo_config(repo, ref=head_sha)
                if not repo_config.enabled:
                    logger.info(
                        "[Delivery: %s] Tracker disabled via %s in %s.",
                        delivery_id,
                        REPO_CONFIG_FILENAME,
                        repo_full_name,
                    )
                    return []

                # Zero-Config AI Agent Auto-Detection from PR commits & branch
                detection = AgentDetectionResult()
                if repo_config.auto_detect:
                    commits_info: list[CommitInfo] = []
                    try:
                        for gh_commit in pr.get_commits():
                            raw_commit = getattr(gh_commit, "commit", None)
                            author = getattr(raw_commit, "author", None)
                            commits_info.append(
                                CommitInfo(
                                    message=str(getattr(raw_commit, "message", "") or ""),
                                    author_name=str(getattr(author, "name", "") or ""),
                                    author_email=str(getattr(author, "email", "") or ""),
                                )
                            )
                    except Exception as exc:
                        logger.warning(
                            "[Delivery: %s] Could not fetch commits for PR #%d: %s",
                            delivery_id,
                            pr_number,
                            exc,
                        )
                    detection = AgentDetector.analyze(
                        commits=commits_info,
                        branch_name=head_ref if isinstance(head_ref, str) else None,
                        pr_title=str(getattr(pr, "title", "") or ""),
                    )

                resolved_contexts = explicit_contexts or detection.inferred_contexts
                if not resolved_contexts:
                    logger.info(
                        "[Delivery: %s] No explicit AI context or auto-detected agent on PR #%d.",
                        delivery_id,
                        pr_number,
                    )
                    return []

                diff_chunks: list[str] = []
                changed_filenames: list[str] = []
                total_additions = 0
                total_deletions = 0
                try:
                    for changed_file in pr.get_files():
                        changed_filenames.append(changed_file.filename)
                        total_additions += int(getattr(changed_file, "additions", 0) or 0)
                        total_deletions += int(getattr(changed_file, "deletions", 0) or 0)
                        if changed_file.patch:
                            diff_chunks.append(changed_file.patch)
                except Exception as exc:
                    logger.warning(
                        "[Delivery: %s] Could not fetch diff/files for PR #%d: %s",
                        delivery_id,
                        pr_number,
                        exc,
                    )

                blast_radius = BlastRadius(
                    files_changed=len(changed_filenames),
                    additions=total_additions,
                    deletions=total_deletions,
                )
                categorized_risks = self._categorize_high_risk_files(
                    changed_filenames,
                    repo_config=repo_config,
                )
                comment_body = self._build_comment_body(
                    ai_contexts=resolved_contexts,
                    categorized_risks=categorized_risks,
                    diff_text="\n".join(diff_chunks),
                    blast_radius=blast_radius,
                    detection=detection,
                    min_audit_score=repo_config.min_audit_score,
                )

                existing_comment = next(
                    (
                        comment
                        for comment in pr.get_issue_comments()
                        if comment.body and TRACKER_HEADER in comment.body
                    ),
                    None,
                )

                if existing_comment:
                    if existing_comment.body != comment_body:
                        existing_comment.edit(comment_body)
                        logger.info(
                            "[Delivery: %s] Updated comment (ID: %d) on PR #%d in %s",
                            delivery_id,
                            existing_comment.id,
                            pr_number,
                            repo_full_name,
                        )
                    else:
                        logger.info(
                            "[Delivery: %s] Comment (ID: %d) on PR #%d in %s already up to date.",
                            delivery_id,
                            existing_comment.id,
                            pr_number,
                            repo_full_name,
                        )
                else:
                    new_comment = pr.create_issue_comment(comment_body)
                    logger.info(
                        "[Delivery: %s] Created comment (ID: %d) on PR #%d in %s",
                        delivery_id,
                        new_comment.id,
                        pr_number,
                        repo_full_name,
                    )

                if repo_config.auto_label:
                    try:
                        labels_to_apply = PrClassifier.classify(resolved_contexts[-1])
                        if labels_to_apply:
                            pr.add_to_labels(*labels_to_apply)
                            logger.info(
                                "[Delivery: %s] Applied labels %s to PR #%d",
                                delivery_id,
                                labels_to_apply,
                                pr_number,
                            )
                    except Exception as exc:
                        logger.warning(
                            "[Delivery: %s] Could not apply labels to PR #%d: %s",
                            delivery_id,
                            pr_number,
                            exc,
                        )
                return resolved_contexts

            except RateLimitExceededException as exc:
                if attempt < max_retries:
                    delay = base_delay**attempt
                    logger.warning(
                        "[Delivery: %s] Rate limit on PR #%d in %s. Retrying in %ds (%d/%d).",
                        delivery_id,
                        pr_number,
                        repo_full_name,
                        delay,
                        attempt + 1,
                        max_retries,
                    )
                    time.sleep(delay)
                else:
                    logger.error(
                        "[Delivery: %s] Rate limit exceeded on PR #%d in %s: %s",
                        delivery_id,
                        pr_number,
                        repo_full_name,
                        exc,
                    )
            except GithubException as exc:
                status_code = getattr(exc, "status", 0) or 0
                if attempt < max_retries and status_code >= 500:
                    delay = base_delay**attempt
                    logger.warning(
                        "[Delivery: %s] GitHub 5xx (%s) on PR #%d in %s. Retrying in %ds (%d/%d).",
                        delivery_id,
                        status_code,
                        pr_number,
                        repo_full_name,
                        delay,
                        attempt + 1,
                        max_retries,
                    )
                    time.sleep(delay)
                else:
                    logger.error(
                        "[Delivery: %s] GitHub API error on PR #%d in %s: %s",
                        delivery_id,
                        pr_number,
                        repo_full_name,
                        exc,
                    )
                    return []
            except Exception as exc:
                logger.error(
                    "[Delivery: %s] Unexpected error on PR #%d in %s: %s",
                    delivery_id,
                    pr_number,
                    repo_full_name,
                    exc,
                )
                return []
        return []
