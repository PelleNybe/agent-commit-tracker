from app.repo_config import RepoTrackerConfig, parse_repo_config


def test_parse_valid_repo_config() -> None:
    raw = """
enabled: true
auto_detect: true
auto_label: false
min_audit_score: 75
include_default_risk_paths: true
high_risk_paths:
  - payments/
  - migrations/
ignore_paths:
  - tests/fixtures/
"""
    cfg = parse_repo_config(raw)
    assert cfg.enabled is True
    assert cfg.auto_label is False
    assert cfg.min_audit_score == 75
    assert cfg.high_risk_paths == ["payments/", "migrations/"]
    assert cfg.ignore_paths == ["tests/fixtures/"]


def test_parse_empty_or_invalid_yaml_falls_back_to_defaults() -> None:
    assert parse_repo_config(None) == RepoTrackerConfig()
    assert parse_repo_config("") == RepoTrackerConfig()
    assert parse_repo_config("not: [valid: yaml") == RepoTrackerConfig()
    assert parse_repo_config("min_audit_score: 999") == RepoTrackerConfig()
    assert parse_repo_config("- just\n- a\n- list") == RepoTrackerConfig()
