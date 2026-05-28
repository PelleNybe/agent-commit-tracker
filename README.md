# 🤖 Agent-Commit Tracker

**Bringing transparency and traceability to AI-generated code in GitHub.**

As AI agents increasingly contribute to codebases, reviewers face a new challenge: understanding the context behind an AI-generated Pull Request. Was the agent given a single isolated prompt, or did it generate the code based on a long, ongoing conversation with historical context?

**Agent-Commit Tracker** is a GitHub App microservice built in Python (FastAPI). It listens to repository webhooks, analyzes commits from known AI agents, and automatically injects a metadata report into Pull Requests, detailing the exact prompt and conversation type (New vs. Ongoing).

---

## 🚀 Features

- **Real-time Webhook Processing:** Instantly catches new PRs and commits.
- **Context Extraction:** Determines if the AI instruction was part of a *New Conversation* or an *Ongoing Conversation*.
- **Automated PR Reporting:** Posts a clean, readable Markdown summary directly into the Pull Request for human reviewers.
- **Security First:** Validates all incoming payloads using `X-Hub-Signature-256`.

---

## 🛠️ Tech Stack

- **Backend:** Python 3.10+, FastAPI
- **Server:** Uvicorn
- **Integration:** PyGithub, GitHub Webhooks

---

## 💻 Local Development Setup

Follow these steps to run the microservice locally for testing.

### 1. Clone the repository
```bash
git clone [https://github.com/PelleNybe/agent-commit-tracker.git](https://github.com/PelleNybe/agent-commit-tracker.git)
cd agent-commit-tracker

testtest
