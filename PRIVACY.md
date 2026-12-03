# Privacy Policy

**Effective Date:** December 2, 2026  
**Publisher:** Pelle Nyberg / Corax CoLAB  
**Contact:** `pelle.nyberg@gmail.com`

This Privacy Policy explains how **Agent-Commit Tracker** ("the App") collects, processes, and protects information when installed on GitHub repositories.

## 1. Data We Process

Agent-Commit Tracker follows data minimization principles and only accesses what is strictly required to audit Pull Requests:

- **Pull Request Metadata:** Repository full name (`owner/repo`), Pull Request number, webhook event action (`opened`, `synchronize`, `edited`), and declared `<!-- AI Context: ... -->` metadata comments in the PR description.
- **Pull Request Diffs (In-Memory Only):** File paths and unified diff patches are fetched via the GitHub API strictly in memory to compute the alignment score and detect high-risk configuration file changes. **Source code and file diffs are never written to disk or persisted in any database.**
- **GitHub Marketplace Events:** When installed via GitHub Marketplace, subscription lifecycle metadata (`account_id`, `account_login`, `account_type`, `plan_id`, `plan_name`, `action`, and `effective_date`) is recorded to track active plans and cancellations.

## 2. How We Use Data

- Posting and updating a single audit summary comment on Pull Requests containing AI context metadata.
- Applying relevant labels to Pull Requests based on declared AI context keywords.
- Serving aggregated, non-sensitive metrics (total tracked PRs and AI contribution type breakdown).

## 3. Data Retention & Deletion

- **Source code:** Zero retention (processed transiently in memory only).
- **Aggregated PR & Marketplace metadata:** Retained only while needed for service operation. You may request complete deletion of your account or repository records at any time by emailing `pelle.nyberg@gmail.com` or uninstalling the GitHub App.

## 4. Security

- All incoming GitHub App and Marketplace webhooks are cryptographically verified using HMAC SHA-256 (`X-Hub-Signature-256`).
- Metrics and dashboard endpoints are fail-closed and protected with constant-time API key verification.
- The App does not sell, rent, or transmit repository data to third parties or external AI training pipelines.

## 5. Contact

For privacy inquiries, GDPR/CCPA requests, or data deletion requests, contact **Pelle Nyberg** at `pelle.nyberg@gmail.com`.
