# Contributing to Agent-Commit Tracker

Thank you for your interest in contributing to **Agent-Commit Tracker**! We welcome bug reports, feature proposals, documentation improvements, and pull requests.

## Prerequisites

- **Python 3.14+**
- **[uv](https://docs.astral.sh/uv/)** (fast Python package & environment manager)
- **Git** and optionally **Docker** and **pre-commit**

## Local Setup

1. Fork and clone the repository:
   ```bash
   git clone https://github.com/PelleNybe/agent-commit-tracker.git
   cd agent-commit-tracker
   ```
2. Install all runtime and development dependencies:
   ```bash
   uv sync --dev
   ```
3. (Optional) Enable pre-commit hooks for automatic formatting and secret scanning:
   ```bash
   pre-commit install
   ```

## Code Quality Standards

Every pull request is automatically verified by GitHub Actions CI. Before opening a PR, please ensure all checks pass locally:

```bash
# Lint & formatting
uv run ruff check .
uv run ruff format --check .

# Static type checking
uv run mypy app

# Tests & coverage (minimum 85% coverage required)
uv run pytest -v --cov=app --cov-report=term-missing
```

## Pull Request Guidelines

- Keep pull requests focused and atomic.
- Add or update unit/integration tests under `tests/` for all behavioral changes.
- Never commit secrets, `.env` files, `.pem` keys, or local `.db` files.
- Update `README.md` or docstrings when introducing new environment variables, endpoints, or configuration options.
