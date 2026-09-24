from app.classifier import PrClassifier

def test_classifier():
    labels = PrClassifier.classify({"conversation_type": "Bug", "instruction": "Fix auth error"})
    assert 'bug' in labels
    assert 'auth' in labels

    labels = PrClassifier.classify({"conversation_type": "Enhancement", "instruction": "Add new doc"})
    assert 'enhancement' in labels
    assert 'documentation' in labels
