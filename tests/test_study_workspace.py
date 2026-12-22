import pytest
from services.study_workspace import StudyWorkspace

class FakeEngine:
    def search(self, query, top_k=8):
        return [
            {"text": "Binary numbers use base two and contain zero and one.", "source": "Digital.pdf", "page": 2},
            {"text": "Each binary digit is called a bit.", "source": "Digital.pdf", "page": 3},
        ][:top_k]

def test_build_pack_contains_study_material():
    pack = StudyWorkspace.build_pack("binary numbers", FakeEngine())
    assert len(pack["key_points"]) == 2
    assert pack["flashcards"]
    assert pack["practice_questions"]
    assert pack["sources"][0] == {"document": "Digital.pdf", "page": 2}

def test_empty_topic_rejected():
    with pytest.raises(ValueError):
        StudyWorkspace.build_pack(" ", FakeEngine())

def test_invalid_top_k_rejected():
    with pytest.raises(ValueError):
        StudyWorkspace.build_pack("binary", FakeEngine(), top_k=2)

def test_no_results_returns_empty_pack():
    class EmptyEngine:
        def search(self, query, top_k=8): return []
    pack = StudyWorkspace.build_pack("binary", EmptyEngine())
    assert pack["key_points"] == []
    assert pack["flashcards"] == []
    assert pack["practice_questions"] == []
