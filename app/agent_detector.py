import re
from dataclasses import dataclass, field

# Canonical AI agent signatures matched against commit trailers, authors, and branch names.
AGENT_TRAILER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "Claude Code",
        re.compile(
            r"(?:co-authored-by|generated-by|ai-agent)\s*:.*?(?:claude|anthropic)",
            re.IGNORECASE,
        ),
    ),
    (
        "GitHub Copilot",
        re.compile(
            r"(?:co-authored-by|generated-by|ai-agent)\s*:.*?(?:copilot|github-copilot)",
            re.IGNORECASE,
        ),
    ),
    (
        "Cursor",
        re.compile(
            r"(?:co-authored-by|generated-by|ai-agent)\s*:.*?cursor",
            re.IGNORECASE,
        ),
    ),
    (
        "Google Jules",
        re.compile(
            r"(?:co-authored-by|generated-by|ai-agent)\s*:.*?(?:jules|google-labs-jules)",
            re.IGNORECASE,
        ),
    ),
    (
        "OpenAI Codex",
        re.compile(
            r"(?:co-authored-by|generated-by|ai-agent)\s*:.*?(?:codex|openai)",
            re.IGNORECASE,
        ),
    ),
    (
        "Antigravity / Gemini",
        re.compile(
            r"(?:co-authored-by|generated-by|ai-agent)\s*:.*?(?:antigravity|gemini)",
            re.IGNORECASE,
        ),
    ),
    (
        "Aider",
        re.compile(
            r"(?:co-authored-by|generated-by|ai-agent)\s*:.*?aider",
            re.IGNORECASE,
        ),
    ),
    (
        "Devin",
        re.compile(
            r"(?:co-authored-by|generated-by|ai-agent)\s*:.*?devin",
            re.IGNORECASE,
        ),
    ),
    (
        "Windsurf",
        re.compile(
            r"(?:co-authored-by|generated-by|ai-agent)\s*:.*?(?:windsurf|codeium)",
            re.IGNORECASE,
        ),
    ),
)

AGENT_AUTHOR_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Claude Code", re.compile(r"(?:noreply@anthropic\.com|\bclaude\b)", re.IGNORECASE)),
    (
        "GitHub Copilot",
        re.compile(r"(?:copilot-swe-agent|github-copilot\[bot\])", re.IGNORECASE),
    ),
    ("Cursor", re.compile(r"\bcursoragent\b", re.IGNORECASE)),
    ("Google Jules", re.compile(r"google-labs-jules", re.IGNORECASE)),
    ("OpenAI Codex", re.compile(r"(?:codex\[bot\]|openai-codex)", re.IGNORECASE)),
    ("Aider", re.compile(r"\baider\b", re.IGNORECASE)),
    ("Devin", re.compile(r"devin-ai-integration", re.IGNORECASE)),
)

AGENT_BRANCH_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Claude Code", re.compile(r"^claude/", re.IGNORECASE)),
    ("GitHub Copilot", re.compile(r"^copilot/", re.IGNORECASE)),
    ("Cursor", re.compile(r"^cursor/", re.IGNORECASE)),
    ("Google Jules", re.compile(r"^jules[-/]", re.IGNORECASE)),
    ("OpenAI Codex", re.compile(r"^codex/", re.IGNORECASE)),
    ("Antigravity / Gemini", re.compile(r"^(?:antigravity|gemini)/", re.IGNORECASE)),
    ("Aider", re.compile(r"^aider/", re.IGNORECASE)),
    ("Devin", re.compile(r"^devin/", re.IGNORECASE)),
    ("AI Agent", re.compile(r"^ai/", re.IGNORECASE)),
)


@dataclass(frozen=True)
class CommitInfo:
    """Minimal normalized representation of a Git commit in a Pull Request."""

    message: str
    author_name: str = ""
    author_email: str = ""


@dataclass(frozen=True)
class AgentDetectionResult:
    """Aggregated Zero-Config AI detection summary for a Pull Request."""

    detected_agents: list[str] = field(default_factory=list)
    ai_commits: int = 0
    total_commits: int = 0
    inferred_contexts: list[dict[str, str]] = field(default_factory=list)

    @property
    def ai_ratio_pct(self) -> int:
        if self.total_commits <= 0:
            return 100 if self.detected_agents else 0
        return round((self.ai_commits / self.total_commits) * 100)


class AgentDetector:
    """Zero-config detector identifying AI coding agents from commits and branch names."""

    @staticmethod
    def _detect_from_commit(commit: CommitInfo) -> set[str]:
        agents: set[str] = set()
        for agent_name, pattern in AGENT_TRAILER_PATTERNS:
            if pattern.search(commit.message):
                agents.add(agent_name)

        author_identity = f"{commit.author_name} {commit.author_email}".strip()
        if author_identity:
            for agent_name, pattern in AGENT_AUTHOR_PATTERNS:
                if pattern.search(author_identity):
                    agents.add(agent_name)
        return agents

    @staticmethod
    def _detect_from_branch(branch_name: str | None) -> set[str]:
        if not branch_name:
            return set()
        return {
            agent_name
            for agent_name, pattern in AGENT_BRANCH_PATTERNS
            if pattern.search(branch_name.strip())
        }

    @classmethod
    def analyze(
        cls,
        commits: list[CommitInfo],
        branch_name: str | None = None,
        pr_title: str = "",
    ) -> AgentDetectionResult:
        """Analyze PR commits and branch metadata to identify AI-assisted contributions."""
        all_agents: set[str] = set()
        ai_commit_count = 0
        inferred_contexts: list[dict[str, str]] = []

        branch_agents = cls._detect_from_branch(branch_name)
        all_agents.update(branch_agents)

        for commit in commits:
            commit_agents = cls._detect_from_commit(commit)
            if commit_agents:
                all_agents.update(commit_agents)
                ai_commit_count += 1
                subject = commit.message.splitlines()[0].strip() if commit.message else ""
                if subject:
                    agent_label = ", ".join(sorted(commit_agents))
                    inferred_contexts.append(
                        {
                            "conversation_type": f"Auto-Detected ({agent_label})",
                            "instruction": subject,
                        }
                    )

        # If detected only via branch naming (e.g. jules-... or claude/...) with no trailers
        if branch_agents and ai_commit_count == 0:
            ai_commit_count = len(commits)
            agent_label = ", ".join(sorted(branch_agents))
            summary = pr_title.strip() or (
                commits[-1].message.splitlines()[0].strip()
                if commits and commits[-1].message
                else "AI-assisted Pull Request"
            )
            inferred_contexts.append(
                {
                    "conversation_type": f"Auto-Detected ({agent_label})",
                    "instruction": summary,
                }
            )

        return AgentDetectionResult(
            detected_agents=sorted(all_agents),
            ai_commits=ai_commit_count,
            total_commits=len(commits),
            inferred_contexts=inferred_contexts[:10],
        )
