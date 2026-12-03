import html


def render_landing_page(nonce: str) -> str:
    """Render the HTML status landing page with CSP nonce-protected styling."""
    safe_nonce = html.escape(nonce, quote=True)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Agent-Commit Tracker</title>
    <style nonce="{safe_nonce}">
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background-color: #0d1117; color: #c9d1d9; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; padding: 1rem; }}
        .container {{ text-align: center; padding: 2.5rem; background: #161b22; border: 1px solid #30363d; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.5); max-width: 620px; width: 100%; }}
        h1 {{ color: #58a6ff; margin: 0 0 0.5rem; }}
        p {{ font-size: 1.05rem; line-height: 1.6; color: #8b949e; }}
        .badge {{ display: inline-block; padding: 4px 12px; margin-top: 0.75rem; border-radius: 2em; background-color: rgba(46,160,67,0.15); color: #3fb950; font-weight: 600; font-size: 0.9rem; border: 1px solid rgba(46,160,67,0.4); }}
        .lead {{ margin-top: 1.75rem; }}
        .links {{ margin-top: 1.5rem; display: flex; justify-content: center; gap: 1.25rem; flex-wrap: wrap; font-size: 0.95rem; }}
        a {{ color: #58a6ff; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        .footer {{ margin-top: 2rem; font-size: 0.85rem; color: #8b949e; border-top: 1px solid #21262d; padding-top: 1rem; }}
    </style>
</head>
<body>
    <main class="container">
        <h1>Agent-Commit Tracker</h1>
        <p>Autonomous GitHub App for AI code transparency, risk detection, and automated Pull Request diff auditing.</p>
        <div class="badge">Status: Online</div>
        <p class="lead">Listening for verified GitHub App and Marketplace webhooks.</p>
        <nav class="links" aria-label="Resources">
            <a href="/setup">Setup Guide</a>
            <a href="/privacy">Privacy Policy</a>
            <a href="/terms">Terms of Service</a>
            <a href="/health">System Health</a>
        </nav>
        <footer class="footer">
            Developed by <a href="https://pellenybe.github.io" target="_blank" rel="noopener noreferrer">Pelle Nyberg</a> |
            <a href="https://coraxcolab.com" target="_blank" rel="noopener noreferrer">Corax CoLAB</a> |
            <a href="https://github.com/PelleNybe/agent-commit-tracker" target="_blank" rel="noopener noreferrer">GitHub</a>
        </footer>
    </main>
</body>
</html>"""


def render_setup_page(
    nonce: str,
    installation_id: str | None = None,
    setup_action: str | None = None,
) -> str:
    """Render the GitHub Marketplace post-install Setup URL onboarding page."""
    safe_nonce = html.escape(nonce, quote=True)
    status_line = "Agent-Commit Tracker is ready to audit your Pull Requests."
    if installation_id:
        safe_id = html.escape(installation_id)
        safe_action = html.escape(setup_action or "install")
        status_line = (
            f"Installation <strong>#{safe_id}</strong> ({safe_action}) is active. "
            "Agent-Commit Tracker is now listening to your selected repositories."
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Setup Complete | Agent-Commit Tracker</title>
    <style nonce="{safe_nonce}">
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background-color: #0d1117; color: #c9d1d9; margin: 0; padding: 2rem 1rem; }}
        .container {{ max-width: 720px; margin: 0 auto; background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 2rem; }}
        h1, h2 {{ color: #58a6ff; }}
        p, li {{ line-height: 1.65; color: #c9d1d9; }}
        .banner {{ padding: 1rem 1.25rem; border-radius: 6px; background: rgba(46,160,67,0.12); border: 1px solid rgba(46,160,67,0.4); color: #3fb950; margin-bottom: 1.5rem; }}
        pre {{ background: #0d1117; border: 1px solid #30363d; border-radius: 6px; padding: 1rem; overflow-x: auto; font-size: 0.9rem; color: #e6edf3; }}
        a {{ color: #58a6ff; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        .footer {{ margin-top: 2rem; font-size: 0.85rem; color: #8b949e; border-top: 1px solid #21262d; padding-top: 1rem; }}
    </style>
</head>
<body>
    <main class="container">
        <h1>Agent-Commit Tracker Setup</h1>
        <div class="banner">{status_line}</div>
        <h2>How to Trigger an AI Audit Report</h2>
        <p>Include one or more hidden HTML comments anywhere in your Pull Request description:</p>
        <pre>&lt;!-- AI Context: Feature | Instruction: Add user authentication and unit tests --&gt;</pre>
        <p>When the Pull Request is opened, synchronized, or edited, Agent-Commit Tracker will automatically:</p>
        <ul>
            <li>Parse all AI context blocks into a single chronological timeline comment.</li>
            <li>Audit the live PR diff against the declared instruction and calculate an alignment score.</li>
            <li>Flag modifications to security-critical or infrastructure files.</li>
            <li>Apply relevant GitHub labels using word-boundary classification.</li>
        </ul>
        <p>Need help? Visit our <a href="https://github.com/PelleNybe/agent-commit-tracker" target="_blank" rel="noopener noreferrer">GitHub repository</a> or email <a href="mailto:pelle.nyberg@gmail.com">pelle.nyberg@gmail.com</a>.</p>
        <footer class="footer">
            <a href="/">Home</a> · <a href="/privacy">Privacy Policy</a> · <a href="/terms">Terms of Service</a>
        </footer>
    </main>
</body>
</html>"""


def render_privacy_page(nonce: str) -> str:
    """Render the Privacy Policy page required for GitHub Marketplace listings."""
    safe_nonce = html.escape(nonce, quote=True)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Privacy Policy | Agent-Commit Tracker</title>
    <style nonce="{safe_nonce}">
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background-color: #0d1117; color: #c9d1d9; margin: 0; padding: 2rem 1rem; }}
        .container {{ max-width: 760px; margin: 0 auto; background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 2rem; }}
        h1, h2 {{ color: #58a6ff; }}
        p, li {{ line-height: 1.65; color: #c9d1d9; }}
        .muted {{ color: #8b949e; font-size: 0.9rem; }}
        a {{ color: #58a6ff; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        .footer {{ margin-top: 2rem; font-size: 0.85rem; color: #8b949e; border-top: 1px solid #21262d; padding-top: 1rem; }}
    </style>
</head>
<body>
    <main class="container">
        <h1>Privacy Policy</h1>
        <p class="muted">Effective Date: December 2, 2026 · Publisher: Pelle Nyberg / Corax CoLAB</p>
        <h2>1. Data We Process</h2>
        <p>Agent-Commit Tracker processes only the minimum GitHub webhook metadata needed to audit Pull Requests:</p>
        <ul>
            <li>Repository full name, Pull Request number, action type, and declared AI context comments embedded in the PR body.</li>
            <li>Pull Request file paths and patches are inspected strictly in memory to compute diff alignment scores and risk warnings; source code is <strong>never</strong> stored on disk.</li>
            <li>GitHub Marketplace subscription lifecycle events (account ID, login, plan name, and action) for plan compliance.</li>
        </ul>
        <h2>2. Data Retention &amp; Security</h2>
        <p>All webhook payloads are verified using HMAC SHA-256. Aggregated PR metadata (without source code) is retained solely for metrics reporting and can be deleted upon request or app uninstallation.</p>
        <h2>3. Third-Party Sharing</h2>
        <p>We never sell, rent, or share repository metadata with third parties or external AI training pipelines.</p>
        <h2>4. Contact</h2>
        <p>For privacy inquiries or data deletion requests, contact <a href="mailto:pelle.nyberg@gmail.com">pelle.nyberg@gmail.com</a>.</p>
        <footer class="footer">
            <a href="/">Home</a> · <a href="/terms">Terms of Service</a> · <a href="https://github.com/PelleNybe/agent-commit-tracker" target="_blank" rel="noopener noreferrer">GitHub</a>
        </footer>
    </main>
</body>
</html>"""


def render_terms_page(nonce: str) -> str:
    """Render the Terms of Service page for GitHub Marketplace listings."""
    safe_nonce = html.escape(nonce, quote=True)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Terms of Service | Agent-Commit Tracker</title>
    <style nonce="{safe_nonce}">
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background-color: #0d1117; color: #c9d1d9; margin: 0; padding: 2rem 1rem; }}
        .container {{ max-width: 760px; margin: 0 auto; background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 2rem; }}
        h1, h2 {{ color: #58a6ff; }}
        p, li {{ line-height: 1.65; color: #c9d1d9; }}
        .muted {{ color: #8b949e; font-size: 0.9rem; }}
        a {{ color: #58a6ff; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        .footer {{ margin-top: 2rem; font-size: 0.85rem; color: #8b949e; border-top: 1px solid #21262d; padding-top: 1rem; }}
    </style>
</head>
<body>
    <main class="container">
        <h1>Terms of Service</h1>
        <p class="muted">Effective Date: December 2, 2026 · Publisher: Pelle Nyberg / Corax CoLAB</p>
        <h2>1. Acceptance of Terms</h2>
        <p>By installing or using the Agent-Commit Tracker GitHub App, you agree to these Terms of Service and our <a href="/privacy">Privacy Policy</a>.</p>
        <h2>2. Service Description</h2>
        <p>Agent-Commit Tracker is an automated Pull Request auditing and labeling assistant. Audit scores and risk warnings are provided as informational aids and do not replace human code review or security testing.</p>
        <h2>3. Acceptable Use</h2>
        <p>You agree not to abuse, overload, or attempt unauthorized access to the service or its webhook endpoints.</p>
        <h2>4. Disclaimer &amp; License</h2>
        <p>The software is provided "as is", without warranty of any kind, under the MIT License. You may uninstall the GitHub App at any time from your GitHub account or organization settings.</p>
        <h2>5. Contact</h2>
        <p>Questions regarding these terms may be sent to <a href="mailto:pelle.nyberg@gmail.com">pelle.nyberg@gmail.com</a>.</p>
        <footer class="footer">
            <a href="/">Home</a> · <a href="/privacy">Privacy Policy</a> · <a href="https://github.com/PelleNybe/agent-commit-tracker" target="_blank" rel="noopener noreferrer">GitHub</a>
        </footer>
    </main>
</body>
</html>"""


def render_dashboard_page(total: int, breakdown: dict[str, int], nonce: str) -> str:
    """Render the authenticated metrics dashboard with full HTML escaping and CSP nonce."""
    safe_nonce = html.escape(nonce, quote=True)
    bar_rules: list[str] = []
    bar_rows: list[str] = []

    if breakdown:
        max_val = max(breakdown.values()) or 1
        sorted_items = sorted(breakdown.items(), key=lambda item: item[1], reverse=True)
        for idx, (m_type, m_count) in enumerate(sorted_items):
            width = max(5, int((m_count / max_val) * 100))
            safe_type = html.escape(str(m_type))
            bar_rules.append(f".bar-w-{idx} {{ width: {width}%; }}")
            bar_rows.append(
                f"""<div class="bar-row">
                    <div class="bar-label">{safe_type} ({int(m_count)})</div>
                    <div class="bar-container">
                        <div class="bar bar-w-{idx}"></div>
                    </div>
                </div>"""
            )
        bars_html = "\n".join(bar_rows)
    else:
        bars_html = '<p class="empty-state">No AI commits tracked yet.</p>'

    dynamic_css = "\n        ".join(bar_rules)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Metrics Dashboard | Agent-Commit Tracker</title>
    <style nonce="{safe_nonce}">
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background-color: #0d1117; color: #c9d1d9; margin: 0; padding: 2rem; }}
        .container {{ max-width: 800px; margin: 0 auto; background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 2rem; }}
        h1, h2 {{ color: #58a6ff; border-bottom: 1px solid #21262d; padding-bottom: 0.5rem; }}
        .stat-box {{ display: inline-block; background: #21262d; border: 1px solid #30363d; border-radius: 6px; padding: 1.5rem 2rem; text-align: center; margin-bottom: 2rem; }}
        .stat-number {{ font-size: 3rem; font-weight: bold; color: #3fb950; line-height: 1; margin: 0.5rem 0; }}
        .stat-label {{ color: #8b949e; text-transform: uppercase; font-size: 0.85rem; letter-spacing: 1px; }}
        .bar-row {{ margin-bottom: 1rem; }}
        .bar-label {{ margin-bottom: 0.25rem; font-size: 0.9rem; font-weight: 600; }}
        .bar-container {{ width: 100%; background-color: #21262d; border-radius: 4px; overflow: hidden; }}
        .bar {{ height: 24px; background-color: #a371f7; border-radius: 4px; transition: width 0.4s ease-in-out; }}
        .empty-state {{ color: #8b949e; font-style: italic; }}
        {dynamic_css}
    </style>
</head>
<body>
    <main class="container">
        <h1>Agent-Commit Metrics</h1>
        <div class="stat-box">
            <div class="stat-label">Total Tracked</div>
            <div class="stat-number">{int(total)}</div>
        </div>
        <h2>AI Contribution Types</h2>
        <div class="chart">
            {bars_html}
        </div>
    </main>
</body>
</html>"""


def render_badge_svg(total: int, label: str = "AI Commits") -> str:
    """Render a shields.io-style dynamic SVG badge showing tracked AI commits or PRs."""
    clean_label = (label.strip() or "AI Commits")[:32]
    safe_label = html.escape(clean_label)
    value = str(int(total))

    label_width = len(clean_label) * 7 + 14
    value_width = len(value) * 8 + 14
    total_width = label_width + value_width

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{total_width}" height="20" role="img" aria-label="{safe_label}: {value}">
  <title>{safe_label}: {value}</title>
  <linearGradient id="b" x2="0" y2="100%">
    <stop offset="0" stop-color="#bbb" stop-opacity=".1"/>
    <stop offset="1" stop-opacity=".1"/>
  </linearGradient>
  <mask id="a">
    <rect width="{total_width}" height="20" rx="3" fill="#fff"/>
  </mask>
  <g mask="url(#a)">
    <rect width="{label_width}" height="20" fill="#555"/>
    <rect x="{label_width}" width="{value_width}" height="20" fill="#007ec6"/>
    <rect width="{total_width}" height="20" fill="url(#b)"/>
  </g>
  <g fill="#fff" text-anchor="middle" font-family="DejaVu Sans,Verdana,Geneva,sans-serif" font-size="11">
    <text x="{label_width / 2}" y="15" fill="#010101" fill-opacity=".3">{safe_label}</text>
    <text x="{label_width / 2}" y="14">{safe_label}</text>
    <text x="{label_width + value_width / 2}" y="15" fill="#010101" fill-opacity=".3">{value}</text>
    <text x="{label_width + value_width / 2}" y="14">{value}</text>
  </g>
</svg>"""
