import logging
from typing import Any

import yaml
from pydantic import BaseModel, Field, ValidationError

logger = logging.getLogger(__name__)

REPO_CONFIG_FILENAME = ".agent-tracker.yml"


class RepoTrackerConfig(BaseModel):
    """Per-repository configuration parsed from .agent-tracker.yml."""

    enabled: bool = Field(
        default=True,
        description="Enable or disable Agent-Commit Tracker for this repository.",
    )
    auto_detect: bool = Field(
        default=True,
        description="Enable Zero-Config AI agent detection from commit trailers and branches.",
    )
    auto_label: bool = Field(
        default=True,
        description="Automatically apply GitHub labels based on AI context keywords.",
    )
    min_audit_score: int = Field(
        default=50,
        ge=0,
        le=100,
        description="Minimum diff alignment score before surfacing a low-alignment warning.",
    )
    include_default_risk_paths: bool = Field(
        default=True,
        description="Include built-in security/CI/dependency risk patterns alongside custom paths.",
    )
    high_risk_paths: list[str] = Field(
        default_factory=list,
        max_length=50,
        description="Additional repository-specific sensitive file path substrings to flag.",
    )
    ignore_paths: list[str] = Field(
        default_factory=list,
        max_length=50,
        description="Path substrings to ignore when evaluating high-risk files.",
    )


def parse_repo_config(raw_yaml: str | None) -> RepoTrackerConfig:
    """Safely parse .agent-tracker.yml YAML text, falling back to defaults on error."""
    if not raw_yaml or not raw_yaml.strip():
        return RepoTrackerConfig()

    try:
        parsed: Any = yaml.safe_load(raw_yaml)
    except yaml.YAMLError as exc:
        logger.warning("Invalid YAML in %s; using defaults: %s", REPO_CONFIG_FILENAME, exc)
        return RepoTrackerConfig()

    if not isinstance(parsed, dict):
        return RepoTrackerConfig()

    try:
        return RepoTrackerConfig(**parsed)
    except ValidationError as exc:
        logger.warning(
            "Invalid schema in %s; using defaults: %s",
            REPO_CONFIG_FILENAME,
            exc,
        )
        return RepoTrackerConfig()
