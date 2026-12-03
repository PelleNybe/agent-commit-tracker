# GitHub App & Marketplace Listing Guide

This guide walks through configuring **Agent-Commit Tracker** as a public GitHub App and meeting all official [GitHub Marketplace listing requirements](https://docs.github.com/en/apps/github-marketplace/creating-apps-for-github-marketplace/requirements-for-listing-an-app).

## 1. Create & Configure the GitHub App

In **GitHub Settings → Developer settings → GitHub Apps → New GitHub App**:

| Setting | Value |
| :--- | :--- |
| **GitHub App name** | `Agent-Commit Tracker` |
| **Homepage URL** | `https://<your-domain>` (or `https://github.com/PelleNybe/agent-commit-tracker`) |
| **Setup URL** | `https://<your-domain>/setup` |
| **Webhook URL** | `https://<your-domain>/webhook` |
| **Webhook secret** | Strong random secret (set as `GITHUB_WEBHOOK_SECRET`) |
| **Webhook status** | **Active** (required for Marketplace submission) |

### Minimum Required Permissions

Follow the principle of least privilege:

| Category | Permission | Access | Purpose |
| :--- | :--- | :--- | :--- |
| **Repository** | `Pull requests` | **Read and write** | Read PR metadata, post/update audit comments, and apply labels |
| **Repository** | `Contents` | **Read-only** | Read PR diff/changed file list for auditing and risk detection |
| **Repository** | `Metadata` | **Read-only** | Automatically required by GitHub Apps |

### Subscribe to Events

- `Pull request` (`opened`, `synchronize`, `edited`)
- `Installation` (optional, gracefully acknowledged by `/webhook`)

### Where Can This GitHub App Be Installed?

Select **Any account** (required for public GitHub Marketplace listings).

---

## 2. Configure GitHub Marketplace Listing

In your GitHub App settings, click **List in Marketplace** and complete the required fields:

| Marketplace Field | Value |
| :--- | :--- |
| **Marketplace Webhook URL** | `https://<your-domain>/marketplace/webhook` |
| **Marketplace Webhook Secret** | Strong random secret (set as `GITHUB_MARKETPLACE_WEBHOOK_SECRET`) |
| **Marketplace Webhook Status** | **Active** |
| **Privacy Policy URL** | `https://<your-domain>/privacy` |
| **Terms of Service URL** | `https://<your-domain>/terms` |
| **Support URL** | `https://github.com/PelleNybe/agent-commit-tracker/issues` |
| **Support / Publisher Email** | Individual publisher email (e.g., `pelle.nyberg@gmail.com`) |
| **Status Page URL** | `https://<your-domain>/health` |

### Pricing Plans & Developer Qualification

- **Free Plan (Individual Developer Account):** Any verified individual GitHub Developer account can publish a public GitHub App on GitHub Marketplace with a **Free** plan.
- **Paid Plans (Organization Account):** If you later add paid tiers, GitHub requires transferring the app to a verified **GitHub Organization** and completing Publisher Verification.

---

## 3. Pre-Submission Verification Checklist

- [ ] App is deployed over **HTTPS** on your chosen host (Fly.io, Railway, Render, VPS + Caddy/Nginx, Kubernetes, etc.).
- [ ] `GET https://<your-domain>/health` returns `200 {"status": "ok"}`.
- [ ] `GET https://<your-domain>/setup`, `/privacy`, and `/terms` all resolve with `200 OK`.
- [ ] App Webhook (`POST /webhook`) responds `200` to GitHub's `ping` event and verifies `X-Hub-Signature-256`.
- [ ] Marketplace Webhook (`POST /marketplace/webhook`) is **Active** and handles `purchased`, `changed`, `pending_change`, `pending_change_cancelled`, and `cancelled` events.
- [ ] At least one active installation exists and has been tested end-to-end on a real Pull Request.
