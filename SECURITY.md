# Security Policy

## Supported Versions

Security fixes are actively maintained on the latest `main` branch and `1.x` releases.

| Version | Supported |
| :--- | :---: |
| `1.x` (`main`) | Yes |
| `< 1.0` | No |

## Security Architecture Highlights

Agent-Commit Tracker is designed with defense-in-depth defaults:

- **Webhook Authenticity:** Every `POST /webhook` request is validated against `X-Hub-Signature-256` using HMAC SHA-256 and `hmac.compare_digest`.
- **Fail-Closed Metrics API:** `/metrics` and `/dashboard` require `METRICS_API_KEY` and return `503 Service Unavailable` when unconfigured (no default or fallback secrets).
- **DoS Protection:** Mutating requests require a valid `Content-Length` header and are capped at `MAX_PAYLOAD_BYTES` (default `2 MiB`).
- **XSS & Browser Hardening:** All dynamic values rendered in HTML are escaped with `html.escape`, and responses enforce strict OWASP headers (`Content-Security-Policy` with per-request nonces, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Strict-Transport-Security`, `Referrer-Policy`, `Permissions-Policy`).
- **Least-Privilege Runtime:** Containers run as a non-root user (`appuser`), and GitHub App permissions are scoped strictly to `Pull requests: Read & write` and `Contents: Read-only`.

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub issues.**

Instead, please report them privately via:
- **GitHub Security Advisories** (preferred): Open a private vulnerability report under the repository's **Security** tab.
- **Email:** Contact `coraxcolab@gmail.com` with `[SECURITY]` in the subject line and include reproduction steps, impact assessment, and any suggested remediation.

We aim to acknowledge reports within **48 hours** and provide a remediation timeline shortly after triage.
