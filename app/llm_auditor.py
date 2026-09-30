import logging
import difflib
import re

logger = logging.getLogger(__name__)

class LlmAuditor:
    @staticmethod
    def analyze_diff(instruction: str, diff_text: str) -> dict:
        """
        Analyzes the actual diff against the given instruction using text heuristics.
        Returns a dict with 'score' (int 0-100) and 'summary' (str).
        """
        logger.info(f"Analyzing diff (length: {len(diff_text)}) against instruction: {instruction}")

        if not diff_text or not diff_text.strip():
            return {"score": 0, "summary": "No code changes found in diff."}

        if not instruction or instruction == "Unknown":
            return {"score": 50, "summary": "Instruction was unknown; cannot verify."}

        instruction_lower = instruction.lower()

        # Extract added lines from standard unified diff format
        added_lines = []
        for line in diff_text.splitlines():
            if line.startswith('+') and not line.startswith('+++'):
                added_lines.append(line[1:].strip().lower())

        # If no added lines (e.g. only deletions)
        if not added_lines:
            # Let's check deletions too just in case it was a removal instruction
            deleted_lines = []
            for line in diff_text.splitlines():
                if line.startswith('-') and not line.startswith('---'):
                    deleted_lines.append(line[1:].strip().lower())

            if not deleted_lines:
                return {"score": 0, "summary": "Could not parse code changes from diff."}

            # Simple heuristic for removals
            if 'remove' in instruction_lower or 'delete' in instruction_lower:
                return {"score": 80, "summary": "Code deletions found, aligning with removal instruction."}

            return {"score": 40, "summary": "Only code removals found, but instruction didn't specify removal."}

        added_text = " ".join(added_lines)

        # Tokenize instruction and find significant keywords
        words = re.findall(r'\b\w+\b', instruction_lower)
        # Filter out common stop words
        stop_words = {'to', 'the', 'a', 'an', 'and', 'or', 'in', 'on', 'with', 'for', 'of', 'as', 'by', 'is', 'it', 'add', 'create', 'update', 'fix'}
        keywords = [w for w in words if w not in stop_words and len(w) > 2]

        if not keywords:
            # Fallback if no significant keywords found
            return {"score": 60, "summary": "Instruction too vague for deep analysis; some code added."}

        # Calculate match ratio based on keywords found in added lines
        matches = sum(1 for keyword in keywords if keyword in added_text)

        # Also try difflib for fuzzy matching of longer phrases from the instruction
        seq_matcher = difflib.SequenceMatcher(None, instruction_lower, added_text)
        fuzzy_ratio = seq_matcher.ratio() * 100 # usually quite low due to length difference

        match_ratio = matches / len(keywords)

        score = int(match_ratio * 100)

        # Boost score slightly if fuzzy ratio is decent despite low keyword match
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

        # Ensure score is at least 10 if there's any added code to distinguish from 0
        score = max(10, score)

        return {"score": score, "summary": summary}
