<div align="center">
  <img src="assets/agent-commit-tracker.jpg" alt="Agent-Commit Tracker Logo" width="420" />
  <br />
  <br />

  <h1>Agent-Commit Tracker</h1>
  <p><strong>A cloud-agnostic, GitHub Marketplace-ready GitHub App that brings full transparency, automated diff auditing, and risk intelligence to AI-generated Pull Requests.</strong></p>

  <p>
    <a href="https://github.com/PelleNybe/agent-commit-tracker/actions/workflows/ci.yml">
      <img src="https://github.com/PelleNybe/agent-commit-tracker/actions/workflows/ci.yml/badge.svg" alt="CI Status" />
    </a>
    <a href="https://github.com/apps/agent-commit-tracker">
      <img src="https://img.shields.io/badge/GitHub_App-Install_Now-24292F?logo=github&logoColor=white" alt="Install GitHub App" />
    </a>
    <a href="https://agent-commit-tracker.onrender.com">
      <img src="https://agent-commit-tracker.onrender.com/badge/PelleNybe/agent-commit-tracker" alt="AI Tracked PRs" />
    </a>
    <img src="https://img.shields.io/badge/Python-3.14+-3776AB?logo=python&logoColor=white" alt="Python 3.14+" />
    <img src="https://img.shields.io/badge/FastAPI-0.165+-009688?logo=fastapi&logoColor=white" alt="FastAPI" />
    <img src="https://img.shields.io/badge/Docker-GHCR-2496ED?logo=docker&logoColor=white" alt="Docker GHCR" />
    <a href="LICENSE">
      <img src="https://img.shields.io/badge/License-MIT-2ea44f" alt="MIT License" />
    </a>
  </p>
</div>

---

## Why Agent-Commit Tracker?

Modern engineering teams ship code alongside autonomous AI coding agents every day—yet Pull Requests rarely reveal **what instruction drove the change**, **whether the diff actually matches the prompt**, or **whether an agent touched security-critical infrastructure**.

**Agent-Commit Tracker** is a 100% **cloud-agnostic**, production-hardened **GitHub App** built with **FastAPI** and **Python 3.14**. It listens to verified GitHub App and GitHub Marketplace webhooks, extracts structured AI context metadata, audits the real code diff against the declared instruction, flags high-risk file modifications, auto-labels the PR, and maintains a single clean Markdown audit report right inside the PR conversation.

### Preview

<div align="center">
  <img src="assets/marketplace_screenshot_1.png" alt="Agent-Commit Tracker Pull Request Audit Report" width="840" />
  <br /><br />
  <img src="assets/marketplace_screenshot_2.png" alt="Agent-Commit Tracker Configuration, Dashboard & Badges" width="840" />
</div>

### Install in Seconds

1. Visit the **[Agent-Commit Tracker GitHub App](https://github.com/apps/agent-commit-tracker)** and click **Install**.
2. Choose all repositories or specific repositories.
3. Open a Pull Request with any supported AI coding agent—or embed an explicit `<!-- AI Context: ... -->` comment—and watch the automated audit report appear automatically.

---

## Key Capabilities

| Capability | What It Does |
| :--- | :--- |
| **Zero-Config Multi-Agent Auto-Detection** | Works on Day 1 with zero manual comments—automatically detects **Claude Code**, **GitHub Copilot**, **Cursor**, **Google Jules**, **OpenAI Codex**, **Antigravity / Gemini**, **Aider**, **Devin**, and **Windsurf** from commit trailers, bot authors, and branch names. |
| **Blast Radius & Categorized Risk Alerts** | Gives human reviewers instant clarity: AI-vs-Human commit ratio (`3/5 commits · 60%`), file/line blast radius (`+240 / -42`), and categorized risk banners (**Security**, **CI/CD**, **Dependencies**, **Infrastructure**, and **Custom**). |
| **Per-Repo `.agent-tracker.yml` Config** | Teams customize `high_risk_paths`, `ignore_paths`, `min_audit_score`, `auto_detect`, and `auto_label` right inside their repository. |
| **Per-Repo Viral SVG Badges** | Embed `GET /badge/{owner}/{repo}` in any README to showcase live AI transparency stats—with `Cache-Control: public, max-age=300` and custom `?label=` support. |
| **GitHub Marketplace Native** | Ships with verified `POST /marketplace/webhook` (`marketplace_purchase` lifecycle), post-install onboarding (`GET /setup`), live `GET /privacy` & `GET /terms` legal endpoints, and minimal least-privilege permissions. |
| **Multi-Agent Timeline & Diff Auditing** | Stitches explicit `<!-- AI Context: ... -->` blocks (or auto-detected commits) into a single clean PR comment and scores diff-to-instruction alignment (`0–100`) with a pluggable `AuditProvider` protocol. |
| **Word-Boundary Auto-Labeling** | Classifies PRs into GitHub labels (`bug`, `auth`, `security`, `enhancement`, `documentation`, `testing`, `refactor`, `performance`) using precompiled word-boundary regexes with zero substring false positives. |
| **Zero Vendor Lock-In & Security-First** | Pure container-native Python 3.14 app (`ghcr.io` + `docker-compose.yml`), HMAC SHA-256 webhook verification, fail-closed API keys, per-request CSP nonces, HTML escaping, and non-root Docker runtime. |

---

## Architecture

```mermaid
flowchart LR
    GH["GitHub App & Marketplace Webhooks"] -->|HMAC SHA-256| API["FastAPI App (Docker / Any Host)"]
    API --> MKT["Marketplace Purchase Recorder"]
    API --> PARSER["Pydantic v2 Payload & Regex Parser"]
    PARSER --> BG["Background Tasks"]
    BG --> AUDIT["Diff Auditor & Risk Detector"]
    BG --> CLASS["Word-Boundary PR Classifier"]
    BG --> DB["Async SQLite (WAL) / Metrics Store"]
    MKT --> DB
    AUDIT --> COMMENT["Upsert PR Markdown Audit Report"]
    CLASS --> LABELS["Apply GitHub PR Labels"]
    DB --> METRICS["/metrics · /dashboard · /badge"]
```

---

## Usage in Pull Requests

### Zero-Config Mode (Automatic)
Simply open a Pull Request created with **Claude Code**, **GitHub Copilot**, **Cursor**, **Google Jules**, **OpenAI Codex**, **Antigravity / Gemini**, **Aider**, **Devin**, or **Windsurf**. Agent-Commit Tracker automatically detects the AI agent(s) from commit trailers, bot authors, and branch prefixes—no manual comments required.

### Explicit Mode (Custom Timeline & Prompt Auditing)
Embed one or more hidden AI context comments anywhere in your Pull Request description:

```markdown
<!-- AI Context: Feature | Instruction: Add HMAC SHA-256 webhook signature verification -->
```

Multiple blocks in the same PR are automatically stitched into a numbered timeline:

```markdown
<!-- AI Context: Type=Feature | Prompt=Scaffold async SQLite metrics storage -->
<!-- AI Context: Type=Security | Prompt=Enforce fail-closed API key authentication -->
```

### Per-Repository Configuration (`.agent-tracker.yml`)
Optionally add a `.agent-tracker.yml` file to your repository root to tailor risk rules and thresholds:

```yaml
enabled: true
auto_detect: true
auto_label: true
min_audit_score: 60
include_default_risk_paths: true
high_risk_paths:
  - payments/
  - migrations/
ignore_paths:
  - tests/fixtures/
```

### Per-Repository README Badge
Showcase AI transparency in any repository's README:

```markdown
[![AI Tracked PRs](https://agent-commit-tracker.onrender.com/badge/<owner>/<repo>)](https://github.com/apps/agent-commit-tracker)
```

---

## API & Marketplace Endpoints

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Public | Service status landing page |
| `GET` | `/health` | Public | Container liveness/readiness probe (`{"status": "ok"}`) |
| `GET` | `/setup` | Public | GitHub Marketplace post-installation Setup URL page |
| `GET` | `/privacy` | Public | Live Privacy Policy (required for GitHub Marketplace) |
| `GET` | `/terms` | Public | Live Terms of Service (for GitHub Marketplace) |
| `POST` | `/webhook` | `X-Hub-Signature-256` | Verified GitHub App webhook (`pull_request`, `installation`, `ping`) |
| `POST` | `/marketplace/webhook` | `X-Hub-Signature-256` | Verified GitHub Marketplace `marketplace_purchase` lifecycle receiver |
| `GET` | `/badge` | Public | Dynamic shields.io-style global SVG badge (`Cache-Control: public, max-age=300`) |
| `GET` | `/badge/{owner}/{repo}` | Public | Dynamic per-repository SVG badge with optional `?label=` parameter |
| `GET` | `/metrics` | `X-API-Key` | Aggregated JSON metrics for BI tools and Grafana (fail-closed if key unset) |
| `GET` | `/dashboard` | `X-API-Key` | Authenticated HTML metrics dashboard |

---

## Quick Start (Local Development)

Agent-Commit Tracker uses **[uv](https://docs.astral.sh/uv/)** and **Python 3.14+**.

```bash
# 1. Clone the repository
git clone https://github.com/PelleNybe/agent-commit-tracker.git
cd agent-commit-tracker

# 2. Configure environment variables
cp .env.example .env
# Edit .env with your GitHub App credentials and METRICS_API_KEY

# 3. Install dependencies and create virtual environment
uv sync --dev

# 4. Run the development server
uv run uvicorn app.main:app --reload --port 8080
```

### Running Quality Checks & Tests

```bash
# Linting & formatting (Ruff)
uv run ruff check .
uv run ruff format --check .

# Static type checking (Mypy)
uv run mypy app

# Test suite with coverage
uv run pytest -v --cov=app --cov-report=term-missing
```

---

## Deployment (100% Cloud-Agnostic)

### Option 1: Docker Compose (VPS / Self-Hosted with Persistent Storage)

```bash
cp .env.example .env
# Fill in your GitHub App secrets in .env
docker compose up -d
```

SQLite data is persisted automatically in the `tracker_data` Docker volume (`/app/data/metrics.db`).

### Option 2: Prebuilt Image from GitHub Container Registry (`ghcr.io`)

Every push to `main` and version tag (`v*.*.*`) publishes a hardened, non-root image via [.github/workflows/release-container.yml](.github/workflows/release-container.yml):

```bash
docker run --rm -p 8080:8080 \
  --env-file .env \
  -v tracker_data:/app/data \
  -e DB_PATH=/app/data/metrics.db \
  ghcr.io/pellenybe/agent-commit-tracker:latest
```

### Option 3: Any Container Platform

Deploy the included [Dockerfile](Dockerfile) directly to **Fly.io**, **Railway**, **Render**, **Coolify**, **DigitalOcean App Platform**, **Kubernetes**, or any cloud provider of your choice.

---

## GitHub Marketplace Publishing

Ready to list your instance on the **GitHub Marketplace**? Follow the complete step-by-step setup and compliance checklist in **[docs/GITHUB_MARKETPLACE.md](docs/GITHUB_MARKETPLACE.md)**.

---

## Environment Variables

See [.env.example](.env.example) for a complete template.

| Variable | Required | Default | Description |
| :--- | :---: | :--- | :--- |
| `GITHUB_WEBHOOK_SECRET` | Yes | — | Secret token configured in GitHub App settings for HMAC SHA-256 validation. |
| `GITHUB_MARKETPLACE_WEBHOOK_SECRET` | Optional | *(falls back to `GITHUB_WEBHOOK_SECRET`)* | Dedicated webhook secret for GitHub Marketplace `marketplace_purchase` events. |
| `GITHUB_APP_ID` | Yes | — | Numeric GitHub App ID. |
| `GITHUB_PRIVATE_KEY` | Yes* | — | Full PEM private key string (recommended for container deployments). |
| `GITHUB_PRIVATE_KEY_PATH` | No | `private-key.pem` | Local filesystem fallback path to the `.pem` file if `GITHUB_PRIVATE_KEY` is unset. |
| `METRICS_API_KEY` | Recommended | — | Static secret key for `X-API-Key` header on `/metrics` and `/dashboard`. Endpoints fail closed (`503`) if unset. |
| `DB_PATH` | No | `metrics.db` | SQLite database file path (set to `/app/data/metrics.db` with a persistent volume). |
| `MAX_PAYLOAD_BYTES` | No | `2097152` | Maximum allowed webhook body size in bytes (`2 MiB`). |
| `GITHUB_API_TIMEOUT_SECONDS` | No | `15` | Outbound GitHub API request timeout in seconds. |
| `ENVIRONMENT` | No | `production` | Runtime environment (`development`, `staging`, `production`). |
| `LOG_LEVEL` | No | `INFO` | Logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |
| `LOG_FORMAT` | No | `json` | `json` (structured production logs) or `text` (local dev). |

---

## Governance, Legal & Support

- [docs/GITHUB_MARKETPLACE.md](docs/GITHUB_MARKETPLACE.md) — GitHub App & Marketplace listing checklist
- [PRIVACY.md](PRIVACY.md) — Privacy Policy (also served live at `/privacy`)
- [TERMS.md](TERMS.md) — Terms of Service (also served live at `/terms`)
- [SUPPORT.md](SUPPORT.md) — Support channels & response SLAs
- [SECURITY.md](SECURITY.md) — Security architecture & vulnerability disclosure policy
- [CONTRIBUTING.md](CONTRIBUTING.md) — Developer setup & PR guidelines
- [CHANGELOG.md](CHANGELOG.md) — Version history

---

## License

Released under the [MIT License](LICENSE).

---

<div align="center">
  <p>
    Developed by <strong>Pelle Nyberg</strong> (<a href="https://github.com/PelleNybe">@PelleNybe</a> · <a href="https://pellenybe.github.io">Portfolio</a>)
    <br />
    <strong>Corax CoLAB</strong> · <a href="https://coraxcolab.com">coraxcolab.com</a>
  </p>
</div>
