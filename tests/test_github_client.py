from unittest.mock import MagicMock

import pytest
from github.GithubException import GithubException

from app.github_client import TRACKER_HEADER, GitHubAppClient
from app.repo_config import RepoTrackerConfig


def _make_configured_client() -> GitHubAppClient:
    client = GitHubAppClient()
    client.is_configured = True
    client.app_auth = MagicMock()
    return client


def test_sanitize_markdown_table_cell() -> None:
    raw = "Line 1\nLine 2 | pipe\r\nLine 3"
    expected = "Line 1<br>Line 2 \\| pipe<br>Line 3"
    assert GitHubAppClient._sanitize_markdown_table_cell(raw) == expected
    assert GitHubAppClient._sanitize_markdown_table_cell("") == ""


def test_categorize_high_risk_files_with_repo_config() -> None:
    files = [
        "app/main.py",
        "app/security.py",
        "Dockerfile",
        ".github/workflows/ci.yml",
        "pyproject.toml",
        "payments/stripe.py",
        "tests/fixtures/Dockerfile",
    ]
    cfg = RepoTrackerConfig(
        high_risk_paths=["payments/"],
        ignore_paths=["tests/fixtures/"],
    )
    categorized = GitHubAppClient._categorize_high_risk_files(files, repo_config=cfg)
    assert categorized == {
        "Security": ["app/security.py"],
        "Infrastructure": ["Dockerfile"],
        "CI/CD": [".github/workflows/ci.yml"],
        "Dependencies": ["pyproject.toml"],
        "Custom": ["payments/stripe.py"],
    }


def test_post_pr_comment_creates_comment_with_blast_radius_and_labels(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gh_client = _make_configured_client()

    mock_file = MagicMock()
    mock_file.filename = "Dockerfile"
    mock_file.additions = 12
    mock_file.deletions = 3
    mock_file.patch = "+FROM python:3.14-slim\n+USER appuser"

    mock_pr = MagicMock()
    mock_pr.title = "Harden Dockerfile"
    mock_pr.head = MagicMock(ref="feat/docker", sha="abc123")
    mock_pr.get_commits.return_value = []
    mock_pr.get_files.return_value = [mock_file]
    mock_pr.get_issue_comments.return_value = []
    mock_pr.create_issue_comment.return_value = MagicMock(id=555)

    mock_repo = MagicMock()
    mock_repo.get_pull.return_value = mock_pr
    mock_repo.get_contents.side_effect = FileNotFoundError()

    mock_github = MagicMock()
    mock_github.get_repo.return_value = mock_repo
    monkeypatch.setattr(gh_client, "get_installation_client", lambda _id: mock_github)

    resolved = gh_client.post_pr_comment(
        installation_id=10,
        repo_full_name="PelleNybe/agent-commit-tracker",
        pr_number=12,
        ai_contexts=[{"conversation_type": "Security", "instruction": "Harden Dockerfile user"}],
        delivery_id="test-delivery",
    )

    assert len(resolved) == 1
    mock_pr.create_issue_comment.assert_called_once()
    posted_body = mock_pr.create_issue_comment.call_args.args[0]
    assert TRACKER_HEADER in posted_body
    assert "Infrastructure" in posted_body
    assert "Dockerfile" in posted_body
    assert "Blast Radius" in posted_body
    assert "+12" in posted_body
    mock_pr.add_to_labels.assert_called_once_with("security")


def test_post_pr_comment_zero_config_auto_detection(monkeypatch: pytest.MonkeyPatch) -> None:
    gh_client = _make_configured_client()

    mock_commit = MagicMock()
    mock_commit.commit.message = (
        "feat: add caching\n\nCo-authored-by: Claude <noreply@anthropic.com>"
    )
    mock_commit.commit.author.name = "Pelle"
    mock_commit.commit.author.email = "pelle@example.com"

    mock_file = MagicMock()
    mock_file.filename = "app/cache.py"
    mock_file.additions = 40
    mock_file.deletions = 0
    mock_file.patch = "+def get_cache(): return {}"

    mock_pr = MagicMock()
    mock_pr.title = "Add caching"
    mock_pr.head = MagicMock(ref="feat/cache", sha="def456")
    mock_pr.get_commits.return_value = [mock_commit]
    mock_pr.get_files.return_value = [mock_file]
    mock_pr.get_issue_comments.return_value = []
    mock_pr.create_issue_comment.return_value = MagicMock(id=777)

    mock_repo = MagicMock()
    mock_repo.get_pull.return_value = mock_pr
    mock_repo.get_contents.side_effect = FileNotFoundError()

    mock_github = MagicMock()
    mock_github.get_repo.return_value = mock_repo
    monkeypatch.setattr(gh_client, "get_installation_client", lambda _id: mock_github)

    # Empty explicit contexts -> Zero-Config Auto-Detection kicks in!
    resolved = gh_client.post_pr_comment(
        installation_id=10,
        repo_full_name="PelleNybe/agent-commit-tracker",
        pr_number=21,
        ai_contexts=[],
    )

    assert len(resolved) == 1
    assert "Claude Code" in resolved[0]["conversation_type"]
    posted_body = mock_pr.create_issue_comment.call_args.args[0]
    assert "`Claude Code`" in posted_body
    assert "1/1 (100%)" in posted_body


def test_post_pr_comment_respects_disabled_repo_config(monkeypatch: pytest.MonkeyPatch) -> None:
    gh_client = _make_configured_client()

    mock_config_file = MagicMock()
    mock_config_file.decoded_content = b"enabled: false\n"

    mock_pr = MagicMock()
    mock_pr.head = MagicMock(ref="main", sha="aaa111")

    mock_repo = MagicMock()
    mock_repo.get_pull.return_value = mock_pr
    mock_repo.get_contents.return_value = mock_config_file

    mock_github = MagicMock()
    mock_github.get_repo.return_value = mock_repo
    monkeypatch.setattr(gh_client, "get_installation_client", lambda _id: mock_github)

    resolved = gh_client.post_pr_comment(
        installation_id=10,
        repo_full_name="PelleNybe/disabled-repo",
        pr_number=5,
        ai_contexts=[{"conversation_type": "Feature", "instruction": "Add feature"}],
    )

    assert resolved == []
    mock_pr.create_issue_comment.assert_not_called()


def test_post_pr_comment_updates_existing_comment(monkeypatch: pytest.MonkeyPatch) -> None:
    gh_client = _make_configured_client()

    existing = MagicMock(id=101, body=f"{TRACKER_HEADER}\nOld report")
    mock_pr = MagicMock()
    mock_pr.title = "Fix login"
    mock_pr.head = MagicMock(ref="fix/login", sha="xyz789")
    mock_pr.get_commits.return_value = []
    mock_pr.get_files.return_value = []
    mock_pr.get_issue_comments.return_value = [existing]

    mock_repo = MagicMock()
    mock_repo.get_pull.return_value = mock_pr
    mock_repo.get_contents.side_effect = FileNotFoundError()

    mock_github = MagicMock()
    mock_github.get_repo.return_value = mock_repo
    monkeypatch.setattr(gh_client, "get_installation_client", lambda _id: mock_github)

    gh_client.post_pr_comment(
        installation_id=10,
        repo_full_name="PelleNybe/agent-commit-tracker",
        pr_number=12,
        ai_contexts=[{"conversation_type": "Bug", "instruction": "Fix login bug"}],
    )

    existing.edit.assert_called_once()
    mock_pr.create_issue_comment.assert_not_called()


def test_post_pr_comment_does_not_retry_4xx(monkeypatch: pytest.MonkeyPatch) -> None:
    gh_client = _make_configured_client()

    mock_github = MagicMock()
    mock_github.get_repo.side_effect = GithubException(status=404, data={"message": "Not Found"})
    monkeypatch.setattr(gh_client, "get_installation_client", lambda _id: mock_github)

    resolved = gh_client.post_pr_comment(
        installation_id=10,
        repo_full_name="PelleNybe/missing-repo",
        pr_number=1,
        ai_contexts=[{"conversation_type": "Bug", "instruction": "Fix"}],
    )

    assert resolved == []
    assert mock_github.get_repo.call_count == 1
