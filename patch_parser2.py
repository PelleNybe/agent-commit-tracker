import re

with open('app/parser.py', 'r') as f:
    content = f.read()

new_extract = r"""def _clean_markdown_artifacts(text: str) -> str:
    \"\"\"Removes bold/italic markdown artifacts like **, __, *, _ from extracted strings.\"\"\"
    if not text:
        return ""
    # Strip ** and __
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
    text = re.sub(r'__(.*?)__', r'\1', text)
    # Strip * and _
    text = re.sub(r'\*(.*?)\*', r'\1', text)
    text = re.sub(r'_(.*?)_', r'\1', text)
    return text.strip()

def extract_ai_context(pr_body_or_commits: str) -> Optional[Dict[str, str]]:
    \"\"\"
    Extract AI context from PR body or commits.
    Looks for a hidden markdown comment or plain text block indicating AI context.
    \"\"\"
    if not pr_body_or_commits:
        return None

    # 1. Try to find the hidden markdown comment format:
    # <!-- AI Context: Ongoing Conversation | Instruction: <Instruction> -->
    # <!-- AI Context: Type=New Conversation | Prompt=Verifiera att molnservern... -->
    hidden_match = HIDDEN_MARKDOWN_PATTERN.search(pr_body_or_commits)
    if hidden_match:
        return {
            "conversation_type": _clean_markdown_artifacts(hidden_match.group("type")),
            "instruction": _clean_markdown_artifacts(hidden_match.group("instruction"))
        }

    # 2. Try to find the plain text format:
    # AI Context: New Conversation
    # Instruction: <Instruction>
    # (Ends at a double newline or end of string)
    plain_match = PLAIN_TEXT_PATTERN.search(pr_body_or_commits)
    if plain_match:
        return {
            "conversation_type": _clean_markdown_artifacts(plain_match.group("type")),
            "instruction": _clean_markdown_artifacts(plain_match.group("instruction"))
        }

    return None"""

content = re.sub(r'def extract_ai_context\(pr_body_or_commits: str\) -> Optional\[Dict\[str, str\]\]:.*?return None', new_extract, content, flags=re.DOTALL)

with open('app/parser.py', 'w') as f:
    f.write(content)
