from app.llm_auditor import LlmAuditor

def test_llm_auditor():
    res = LlmAuditor.analyze_diff("Fix bug", "")
    assert res['score'] == 0

    res = LlmAuditor.analyze_diff("Unknown", "some changes")
    assert res['score'] == 50

    res = LlmAuditor.analyze_diff("Fix authentication bug", "def login(): pass")
    assert res['score'] == 30
