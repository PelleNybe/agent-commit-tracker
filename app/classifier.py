import re

# Precompiled word-boundary regexes to prevent substring false positives
# (e.g., "docker" will NOT match "documentation", "address" will NOT match "add").
LABEL_RULES: dict[str, re.Pattern[str]] = {
    "bug": re.compile(
        r"\b(?:bug|bugs|fix|fixes|fixed|hotfix|error|crash|regression)\b",
        re.IGNORECASE,
    ),
    "auth": re.compile(
        r"\b(?:auth|authentication|authorization|login|oauth|jwt|rbac|sso)\b",
        re.IGNORECASE,
    ),
    "security": re.compile(
        r"\b(?:security|vulnerability|cve|xss|csrf|sqli|sanitize|encrypt|hmac)\b",
        re.IGNORECASE,
    ),
    "enhancement": re.compile(
        r"\b(?:feature|enhancement|add|implement|new|introduce)\b",
        re.IGNORECASE,
    ),
    "documentation": re.compile(
        r"\b(?:doc|docs|documentation|readme|changelog|guide)\b",
        re.IGNORECASE,
    ),
    "testing": re.compile(
        r"\b(?:test|tests|testing|pytest|unittest|coverage|spec)\b",
        re.IGNORECASE,
    ),
    "refactor": re.compile(
        r"\b(?:refactor|refactoring|cleanup|clean up|restructure)\b",
        re.IGNORECASE,
    ),
    "performance": re.compile(
        r"\b(?:perf|performance|optimize|optimization|latency|cache|caching)\b",
        re.IGNORECASE,
    ),
}


class PrClassifier:
    """Classifies AI context metadata into GitHub PR labels using word-boundary rules."""

    @staticmethod
    def classify(ai_context: dict[str, str]) -> list[str]:
        """Map keywords from AI context (type and instruction) to sorted GitHub label names."""
        c_type = ai_context.get("conversation_type", "")
        instruction = ai_context.get("instruction", "")
        combined_text = f"{c_type} {instruction}"

        labels = [label for label, pattern in LABEL_RULES.items() if pattern.search(combined_text)]
        return sorted(labels)
