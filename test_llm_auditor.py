from app.llm_auditor import LlmAuditor

def test_llm_auditor():
    res = LlmAuditor.analyze_diff("Fix bug", "")
    assert res['score'] == 0

    res = LlmAuditor.analyze_diff("Unknown", "some changes")
    assert res['score'] == 50

    # Simulate added lines with '+' prefix to trigger our new heuristics
    diff_text = '''--- a/main.py
+++ b/main.py
@@ -1 +1,2 @@
-pass
+def login(): pass
+    print("authentication fixed")
'''
    res = LlmAuditor.analyze_diff("Fix authentication bug", diff_text)
    assert res['score'] >= 50 # Our new heuristic should score higher when keywords match

    res2 = LlmAuditor.analyze_diff("Add sorting", diff_text)
    assert res2['score'] < 50 # Should score low for unrelated instruction
