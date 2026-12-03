from app.llm_auditor import DiffAuditor, LlmAuditor


def test_auditor_empty_and_unknown_inputs() -> None:
    assert DiffAuditor.analyze_diff("Fix bug", "")["score"] == 0
    assert DiffAuditor.analyze_diff("Unknown", "some changes")["score"] == 50
    assert LlmAuditor is DiffAuditor


def test_auditor_scores_matching_and_unrelated_diffs() -> None:
    diff_text = (
        "--- a/main.py\n"
        "+++ b/main.py\n"
        "@@ -1 +1,2 @@\n"
        "-pass\n"
        "+def login(): pass\n"
        '+    print("authentication fixed")\n'
    )
    matched = DiffAuditor.analyze_diff("Fix authentication bug", diff_text)
    assert matched["score"] >= 50

    unrelated = DiffAuditor.analyze_diff("Add quicksort sorting algorithm", diff_text)
    assert unrelated["score"] < 50


def test_auditor_handles_deletion_only_diffs() -> None:
    deletion_diff = "--- a/old.py\n+++ b/old.py\n@@ -1,2 +0,0 @@\n-old_func()\n-legacy_var = 1\n"
    aligned = DiffAuditor.analyze_diff("Remove legacy helper", deletion_diff)
    assert aligned["score"] == 80

    unaligned = DiffAuditor.analyze_diff("Implement caching layer", deletion_diff)
    assert unaligned["score"] == 40
