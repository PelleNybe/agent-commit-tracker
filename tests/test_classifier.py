from app.classifier import PrClassifier


def test_classifier_matches_expected_labels() -> None:
    labels = PrClassifier.classify({"conversation_type": "Bug", "instruction": "Fix auth error"})
    assert labels == ["auth", "bug"]

    labels = PrClassifier.classify(
        {
            "conversation_type": "Enhancement",
            "instruction": "Add new documentation and pytest tests",
        }
    )
    assert "enhancement" in labels
    assert "documentation" in labels
    assert "testing" in labels


def test_classifier_avoids_substring_false_positives() -> None:
    # "docker" must NOT match "doc", "address" must NOT match "add", "author" must NOT match "auth"
    labels = PrClassifier.classify(
        {
            "conversation_type": "Maintenance",
            "instruction": "Update docker container email address for author profile",
        }
    )
    assert "documentation" not in labels
    assert "enhancement" not in labels
    assert "auth" not in labels
