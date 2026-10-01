<div align="center">
  <img src="assets/agent-commit-tracker.jpg" alt="Agent-Commit Tracker Logo" width="400"/>
  <br/>
  <img src="assets/GitHub_Invertocat_White_Clearspace.png" alt="GitHub Logo" width="100"/>
</div>

# Agent-Commit Tracker

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-005571?logo=fastapi)
![Google Cloud](https://img.shields.io/badge/Google_Cloud-4285F4?logo=google-cloud&logoColor=white)
![AI Commits Tracked](https://your-cloud-run-url.com/badge)

Agent-Commit Tracker is a custom, webhook-driven GitHub App that brings transparency to AI-generated code. It autonomously listens for Pull Request events, parses the PR body for hidden AI-generated context (stored in HTML comments), and automatically posts a cleanly formatted Markdown table as a comment in the PR thread.

## 🚀 How to Use

You do not need to host this code or configure any API keys to use the Agent-Commit Tracker in your repositories. The app runs as a fully managed, serverless microservice.

### 1. Installation
1. Visit the official GitHub App page.
2. Click **Install**.
3. Choose whether to grant access to all repositories or specific ones.

### 2. Usage in Pull Requests
Once installed, the tracker automatically listens to your Pull Requests. To trigger the AI report, simply embed a hidden AI context metadata block anywhere in your PR description (body) using HTML comments:

```markdown
<!-- AI Context: Ongoing Conversation | Instruction: Add user authentication -->
```

The app will instantly intercept the webhook, parse the hidden block, and post the formatted Markdown summary table directly into your PR thread.

### 📸 Preview

![Agent-Commit Tracker Report](assets/pr_comment_screenshot.svg)

## 🚀 Key Features

*   **Serverless Architecture**: Deployed on Google Cloud Run for zero-maintenance, scale-to-zero, and high availability.
*   **Smart Parsing**: Uses robust regex to extract hidden metadata (Type and Prompt/Instruction) from PR descriptions.
*   **Secure Authentication**: Validates incoming payloads using `GITHUB_WEBHOOK_SECRET` and authenticates actions using App ID and a direct Private Key string injection.

## 💻 Developer Setup & Self-Hosting

### Tech Stack

*   **Python 3.11**
*   **FastAPI**
*   **Docker**
*   **Google Cloud Run**

### Configuration & Environment Variables

The application requires the following environment variables to run successfully, especially for the Cloud Run deployment:

*   `GITHUB_WEBHOOK_SECRET`: The secret token configured in your GitHub App settings to validate incoming webhook payloads.
*   `GITHUB_APP_ID`: The unique identifier for your GitHub App.
*   `GITHUB_PRIVATE_KEY`: The private key for your GitHub App. This takes the full string of the `.pem` file directly.

## 🚢 Deployment & CI/CD

The repository is configured for automated CI/CD. Container builds and deployments to Google Cloud Run are triggered automatically upon pushing to the `main` branch.

## 👤 Author & Credits

Developed by **Pelle Nyberg**
GitHub: [PelleNybe](https://github.com/PelleNybe) | Portfolio: [pellenybe.github.io](https://pellenybe.github.io)

Company: **Corax CoLAB**
Website: [coraxcolab.com](https://coraxcolab.com)
