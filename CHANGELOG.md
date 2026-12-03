# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-02

### Added
- **Zero-Config Multi-Agent Auto-Detection** (`app/agent_detector.py`): Automatically detects Claude Code, GitHub Copilot, Cursor, Google Jules, OpenAI Codex, Antigravity/Gemini, Aider, Devin, and Windsurf from commit trailers, bot authors, and branch names.
- **Per-Repository Configuration** (`app/repo_config.py`): Optional `.agent-tracker.yml` support for custom `high_risk_paths`, `ignore_paths`, `min_audit_score`, `auto_detect`, and `auto_label`.
- **Blast Radius & Categorized Risk Alerts**: PR comments now display detected AI agents, AI-vs-Human commit ratio, file/line blast radius (`+additions / -deletions`), and grouped risk categories (`Security`, `CI/CD`, `Dependencies`, `Infrastructure`, `Custom`).
- **Per-Repository Dynamic SVG Badges**: `GET /badge/{owner}/{repo}` with custom `?label=` support and `Cache-Control: public, max-age=300`.
- Modern `pyproject.toml` and `uv.lock` dependency management targeting Python 3.14+.
- Typed configuration via `pydantic-settings` (`app/config.py`) and structured JSON logging (`app/logging_config.py`).
- GitHub Marketplace compliance: verified `POST /marketplace/webhook` (`marketplace_purchase` lifecycle persistence), `GET /setup` onboarding page, live `GET /privacy` & `GET /terms` endpoints, `PRIVACY.md`, `TERMS.md`, `SUPPORT.md`, and `docs/GITHUB_MARKETPLACE.md`.
- Cloud-agnostic deployment via `docker-compose.yml` and automated GitHub Container Registry (`ghcr.io`) publishing (`.github/workflows/release-container.yml`).
- GitHub Actions CI pipeline (`.github/workflows/ci.yml`) running Ruff lint/format, Mypy, Pytest with coverage enforcement, and Docker build verification.
- Dependabot configuration, issue templates, PR template, `LICENSE` (MIT), `CONTRIBUTING.md`, `SECURITY.md`, and `.env.example`.
- Comprehensive test suite under `tests/` including mocked `GitHubAppClient` coverage and XSS/security tests.

### Changed
- Upgraded Docker build to multi-stage `python:3.14-slim` + `uv` with built-in `HEALTHCHECK` and reverse-proxy header support.
- Removed Google Cloud lock-in in favor of vendor-neutral container deployment (`Dockerfile`, `docker-compose.yml`, and `ghcr.io`).
- Upgraded `PrClassifier` to use word-boundary regular expressions to eliminate substring false positives.
- Replaced `@lru_cache` on `GitHubAppClient` instance method with a bounded `OrderedDict` cache.
- Made SQLite initialization fully asynchronous with WAL mode and indexes.
- Enabled short-lived caching (`Cache-Control: public, max-age=300`) on `/badge` while keeping `no-store` on API and dashboard routes.

### Security
- Removed hardcoded `"default-secret-key"` fallback for `METRICS_API_KEY`; `/metrics` and `/dashboard` now fail closed (`503`) when unset and verify keys with `hmac.compare_digest`.
- Fixed Stored XSS vulnerability in `/dashboard` by escaping all dynamic labels with `html.escape`.
- Fixed `Content-Security-Policy` to use per-request cryptographic nonces for inline styles and removed deprecated `X-XSS-Protection` header.
- Fixed malformed `</tspan>` XML tags in `assets/pr_comment_screenshot.svg`.
