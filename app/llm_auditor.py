import logging

logger = logging.getLogger(__name__)

class LlmAuditor:
    @staticmethod
    def analyze_diff(instruction: str, diff_text: str) -> dict:
        """
        Mock LLM API interface to analyze the diff against the instruction.
        In a real implementation, this would call OpenAI, Anthropic, Gemini, etc.
        Returns a dict with 'score' (int 0-100) and 'summary' (str).
        """
        logger.info(f"Mock analyzing diff (length: {len(diff_text)}) against instruction: {instruction}")

        # Simple mock logic
        if not diff_text:
            return {"score": 0, "summary": "No code changes found in diff."}

        if not instruction or instruction == "Unknown":
            return {"score": 50, "summary": "Instruction was unknown; cannot verify."}

        # Basic heuristic for the mock
        instruction_lower = instruction.lower()
        diff_lower = diff_text.lower()

        keywords = instruction_lower.split()
        match_count = sum(1 for keyword in keywords if len(keyword) > 3 and keyword in diff_lower)

        if match_count > 0 or len(keywords) < 3:
            return {"score": 85, "summary": "Diff appears to match the instruction loosely (mock verification)."}
        else:
            return {"score": 30, "summary": "Code changes do not seem to align with the instruction (mock verification)."}
