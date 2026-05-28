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
