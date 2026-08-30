from app.parser import extract_ai_context
import pytest

def test_extract_ai_context_hidden_markdown():
    text = "Some text before\n<!-- AI Context: Ongoing Conversation | Instruction: Fix the login bug -->\nSome text after"
    result = extract_ai_context(text)
    assert result == {
        "conversation_type": "Ongoing Conversation",
        "instruction": "Fix the login bug"
    }

def test_extract_ai_context_plain_text():
    text = "Some PR description.\n\nAI Context: New Conversation\nInstruction: Implement dark mode.\nAnd make it look nice.\n\nMore PR stuff."
    result = extract_ai_context(text)
    assert result == {
        "conversation_type": "New Conversation",
        "instruction": "Implement dark mode.\nAnd make it look nice."
    }

def test_extract_ai_context_no_context():
    text = "Just a normal PR description without any AI context."
    result = extract_ai_context(text)
    assert result is None

def test_extract_ai_context_empty():
    assert extract_ai_context("") is None
    assert extract_ai_context(None) is None

def test_extract_ai_context_advanced_regex():
    # Test cases that previously failed and are handled by the new regex

    # Type= format
    body = "<!-- AI Context: Type=New Conversation | Prompt=Verifiera att molnservern... -->"
    context = extract_ai_context(body)
    assert context is not None
    assert context["conversation_type"] == "New Conversation"
    assert context["instruction"] == "Verifiera att molnservern..."

    # Conversation Type= format
    body = "<!-- AI Context: Conversation Type=New Conversation | Prompt = Verifiera att molnservern... -->"
    context = extract_ai_context(body)
    assert context is not None
    assert context["conversation_type"] == "New Conversation"
    assert context["instruction"] == "Verifiera att molnservern..."

    # Tight spacing
    body = "<!--AI Context:Conversation Type = New Conversation| Prompt=Verifiera att molnservern...-->"
    context = extract_ai_context(body)
    assert context is not None
    assert context["conversation_type"] == "New Conversation"
    assert context["instruction"] == "Verifiera att molnservern..."

    # Plain text Type= format
    body = "AI Context: Type=New Conversation\nPrompt=Verifiera att molnservern...\n\n"
    context = extract_ai_context(body)
    assert context is not None
    assert context["conversation_type"] == "New Conversation"
    assert context["instruction"] == "Verifiera att molnservern..."

    # Plain text format with varied spacing and 'Instruction='
    body = "AI Context: Conversation Type =  Bug Fix \nInstruction =    Fix the login issue   \n\n"
    context = extract_ai_context(body)
    assert context is not None
    assert context["conversation_type"] == "Bug Fix"
    assert context["instruction"] == "Fix the login issue"

def test_extract_ai_context_markdown_artifacts():
    text = "<!-- AI Context: Type=**Bug Fix** | Prompt=__Fix__ the _login_ *issue* -->"
    result = extract_ai_context(text)
    assert result == {
        "conversation_type": "Bug Fix",
        "instruction": "Fix the login issue"
    }

def test_clean_markdown_artifacts():
    from app.parser import _clean_markdown_artifacts
    assert _clean_markdown_artifacts("**bold**") == "bold"
    assert _clean_markdown_artifacts("__bold__") == "bold"
    assert _clean_markdown_artifacts("*italic*") == "italic"
    assert _clean_markdown_artifacts("_italic_") == "italic"
    assert _clean_markdown_artifacts("**bold** and _italic_") == "bold and italic"
    assert _clean_markdown_artifacts(None) == ""
    assert _clean_markdown_artifacts("") == ""

def test_extract_ai_context_too_short():
    assert extract_ai_context("1234567890123456789") is None
