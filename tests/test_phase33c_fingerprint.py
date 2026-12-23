from research_system.news.v33c.fingerprint import digest, manifest


def test_build_captures_dependencies_and_changes():
    m=manifest()
    assert "config/scoring.toml" in m["files"]
    assert "research_system/news/v33/scope.py" in m["files"]
    assert "research_system/news/v33c/scoring.py" in m["files"]
    old=digest(m)
    m["files"]["config/scoring.toml"]+="\n"
    assert digest(m)!=old
