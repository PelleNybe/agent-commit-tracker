from app.parser import (
    _clean_markdown_artifacts,
    extract_ai_context,
    extract_all_ai_contexts,
    parse_pull_request_payload,
)


def test_extract_ai_context_hidden_markdown() -> None:
    text = (
        "Some text before\n"
        "<!-- AI Context: Ongoing Conversation | Instruction: Fix the login bug -->\n"
        "Some text after"
    )
    assert extract_ai_context(text) == {
        "conversation_type": "Ongoing Conversation",
        "instruction": "Fix the login bug",
    }


def test_extract_ai_context_plain_text() -> None:
    text = (
        "Some PR description.\n\n"
        "AI Context: New Conversation\n"
        "Instruction: Implement dark mode.\n"
        "And make it look nice.\n\n"
        "More PR stuff."
    )
    assert extract_ai_context(text) == {
        "conversation_type": "New Conversation",
        "instruction": "Implement dark mode.\nAnd make it look nice.",
    }


def test_extract_all_ai_contexts_multi_step_stitching() -> None:
    text = (
        "<!-- AI Context: Feature | Instruction: Scaffold API endpoints -->\n"
        "<!-- AI Context: Security | Instruction: Add HMAC webhook validation -->"
    )
    results = extract_all_ai_contexts(text)
    assert len(results) == 2
    assert results[0]["conversation_type"] == "Feature"
    assert results[1]["conversation_type"] == "Security"


def test_extract_ai_context_empty_and_no_context() -> None:
    assert extract_ai_context("Just a normal PR description without any AI context.") is None
    assert extract_ai_context("") is None
    assert extract_ai_context(None) is None
    assert extract_ai_context("1234567890123456789") is None


def test_extract_ai_context_advanced_regex_variants() -> None:
    variants = [
        (
            "<!-- AI Context: Type=New Conversation | Prompt=Verify cloud server -->",
            "New Conversation",
            "Verify cloud server",
        ),
        (
            "<!-- AI Context: Conversation Type=New Conversation "
            "| Prompt = Verify cloud server -->",
            "New Conversation",
            "Verify cloud server",
        ),
        (
            "<!--AI Context:Conversation Type = New Conversation| Prompt=Verify cloud server-->",
            "New Conversation",
            "Verify cloud server",
        ),
        (
            "AI Context: Type=New Conversation\nPrompt=Verify cloud server\n\n",
            "New Conversation",
            "Verify cloud server",
        ),
        (
            "AI Context: Conversation Type =  Bug Fix \n"
            "Instruction =    Fix the login issue   \n\n",
            "Bug Fix",
            "Fix the login issue",
        ),
    ]
    for body, expected_type, expected_instruction in variants:
        context = extract_ai_context(body)
        assert context is not None
        assert context["conversation_type"] == expected_type
        assert context["instruction"] == expected_instruction


def test_clean_markdown_artifacts() -> None:
    assert _clean_markdown_artifacts("**bold**") == "bold"
    assert _clean_markdown_artifacts("__bold__") == "bold"
    assert _clean_markdown_artifacts("*italic*") == "italic"
    assert _clean_markdown_artifacts("_italic_") == "italic"
    assert _clean_markdown_artifacts("**bold** and _italic_") == "bold and italic"
    assert _clean_markdown_artifacts(None) == ""
    assert _clean_markdown_artifacts("") == ""


def test_parse_pull_request_payload_valid_and_invalid() -> None:
    valid = {
        "action": "opened",
        "pull_request": {
            "number": 7,
            "body": "<!-- AI Context: Bug | Instruction: Fix race condition -->",
        },
        "repository": {"full_name": "PelleNybe/agent-commit-tracker"},
        "installation": {"id": 99},
    }
    parsed = parse_pull_request_payload(valid, delivery_id="del-1")
    assert parsed is not None
    pr_num, repo_name, install_id, contexts = parsed
    assert pr_num == 7
    assert repo_name == "PelleNybe/agent-commit-tracker"
    assert install_id == 99
    assert len(contexts) == 1

    assert parse_pull_request_payload({"action": "opened"}) is None
