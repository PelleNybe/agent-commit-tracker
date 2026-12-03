import difflib
import logging
import re
from typing import Protocol, TypedDict

logger = logging.getLogger(__name__)

WORD_PATTERN = re.compile(r"\b\w+\b")
STOP_WORDS = frozenset(
    {
        "to",
        "the",
        "a",
        "an",
        "and",
        "or",
        "in",
        "on",
        "with",
        "for",
        "of",
        "as",
        "by",
        "is",
        "it",
        "add",
        "create",
        "update",
        "fix",
    }
)


class AuditResult(TypedDict):
    """Structured result returned by diff auditors."""

    score: int
    summary: str


class AuditProvider(Protocol):
    """Protocol for pluggable diff audit providers (heuristic or LLM-backed)."""

    @staticmethod
    def analyze_diff(instruction: str, diff_text: str) -> AuditResult: ...


class DiffAuditor:
    """Heuristic diff auditor scoring alignment between AI instruction and code diff."""

    @staticmethod
    def analyze_diff(instruction: str, diff_text: str) -> AuditResult:
        """Analyze unified diff text against the declared instruction and return a 0-100 score."""
        logger.info("Analyzing diff (length: %d) against instruction", len(diff_text))

        if not diff_text or not diff_text.strip():
            return {"score": 0, "summary": "No code changes found in diff."}

        if not instruction or instruction.strip().lower() == "unknown":
            return {"score": 50, "summary": "Instruction was unknown; cannot verify."}

        instruction_lower = instruction.lower()

        added_lines = [
            line[1:].strip().lower()
            for line in diff_text.splitlines()
            if line.startswith("+") and not line.startswith("+++")
        ]

        if not added_lines:
            deleted_lines = [
                line[1:].strip().lower()
                for line in diff_text.splitlines()
                if line.startswith("-") and not line.startswith("---")
            ]
            if not deleted_lines:
                return {"score": 0, "summary": "Could not parse code changes from diff."}

            if any(term in instruction_lower for term in ("remove", "delete", "drop", "clean")):
                return {
                    "score": 80,
                    "summary": "Code deletions found, aligning with removal instruction.",
                }

            return {
                "score": 40,
                "summary": "Only code removals found, but instruction did not specify removal.",
            }

        added_text = " ".join(added_lines)
        words = WORD_PATTERN.findall(instruction_lower)
        keywords = [w for w in words if w not in STOP_WORDS and len(w) > 2]

        if not keywords:
            return {
                "score": 60,
                "summary": "Instruction too vague for deep analysis; some code added.",
            }

        matches = sum(1 for keyword in keywords if keyword in added_text)
        fuzzy_ratio = difflib.SequenceMatcher(None, instruction_lower, added_text).ratio() * 100
        score = int((matches / len(keywords)) * 100)

        if fuzzy_ratio > 10:
            score = min(100, score + 20)

        if score >= 80:
            summary = "Excellent match: Added code strongly aligns with the instruction."
        elif score >= 50:
            summary = "Partial match: Added code somewhat aligns with the instruction."
        elif score > 20:
            summary = "Low match: Added code has weak alignment with the instruction."
        else:
            summary = "Poor match: Added code does not appear to align with the instruction."

        return {"score": max(10, score), "summary": summary}


# Backwards-compatible alias
LlmAuditor = DiffAuditor
