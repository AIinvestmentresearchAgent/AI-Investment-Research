import pytest
from research_system.news.v33c.evidence import passages, validate_evidence


def test_passage_offsets_and_url():
    a={"id":1,"title":"A headline.","summary":" First sentence. Second sentence.","url":"https://example.org/a"}
    evidence=passages(a)
    validate_evidence(a,evidence)
    assert len(evidence)==3
    evidence[0]["text"]="Changed"
    with pytest.raises(ValueError):
        validate_evidence(a,evidence)
