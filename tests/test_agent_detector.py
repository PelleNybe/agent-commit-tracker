from app.agent_detector import AgentDetector, CommitInfo


def test_detects_claude_and_copilot_from_trailers_and_authors() -> None:
    commits = [
        CommitInfo(
            message="feat: add oauth middleware\n\nCo-authored-by: Claude <noreply@anthropic.com>",
            author_name="Pelle",
            author_email="pelle@example.com",
        ),
        CommitInfo(
            message="fix: tighten regex bounds",
            author_name="copilot-swe-agent[bot]",
            author_email="copilot@github.com",
        ),
        CommitInfo(
            message="docs: polish readme",
            author_name="Pelle",
            author_email="pelle@example.com",
        ),
    ]

    result = AgentDetector.analyze(commits=commits, branch_name="feat/oauth")
    assert result.detected_agents == ["Claude Code", "GitHub Copilot"]
    assert result.ai_commits == 2
    assert result.total_commits == 3
    assert result.ai_ratio_pct == 67
    assert len(result.inferred_contexts) == 2
    assert result.inferred_contexts[0]["instruction"] == "feat: add oauth middleware"


def test_detects_agent_from_branch_name_only() -> None:
    commits = [
        CommitInfo(
            message="Refactor database pooling",
            author_name="Pelle",
            author_email="pelle@example.com",
        )
    ]
    result = AgentDetector.analyze(
        commits=commits,
        branch_name="jules-123456-db-pooling",
        pr_title="Improve async database pooling",
    )
    assert result.detected_agents == ["Google Jules"]
    assert result.ai_commits == 1
    assert result.ai_ratio_pct == 100
    assert result.inferred_contexts[0]["instruction"] == "Improve async database pooling"


def test_human_only_pr_returns_empty_detection() -> None:
    commits = [
        CommitInfo(
            message="Fix typo in README",
            author_name="Alice Developer",
            author_email="alice@example.com",
        )
    ]
    result = AgentDetector.analyze(commits=commits, branch_name="fix/readme-typo")
    assert result.detected_agents == []
    assert result.ai_commits == 0
    assert result.ai_ratio_pct == 0
    assert result.inferred_contexts == []
