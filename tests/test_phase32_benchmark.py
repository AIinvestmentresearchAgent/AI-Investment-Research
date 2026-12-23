import csv

import pytest

from research_system.database.initialize import initialize_database
from research_system.database.repository import save_record
from research_system.database.assessments import assess_all
from research_system.validation.benchmark import create_sample, evaluate, export_review, freeze_predictions, group_articles, import_review


def test_same_filing_grouped_and_unrelated_articles_separate():
    articles = [{"id": 1, "title": "8-K - Current report", "url": "https://www.sec.gov/Archives/edgar/data/123/000000012326000001/a"},
                {"id": 2, "title": "8-K - Current report", "url": "https://www.sec.gov/Archives/edgar/data/123/000000012326000001/b"},
                {"id": 3, "title": "Other", "url": "https://example.com/a"}]
    assert sorted(len(g) for g in group_articles(articles)) == [1, 2]


def test_unreviewed_labels_cannot_pass(tmp_path):
    path = tmp_path / "test.db"
    initialize_database(path)
    source = save_record("news_sources", {"name": "Test", "website_url": "https://example.com/feed"}, path)
    for i in range(8):
        save_record("news_articles", {"source_id": source, "title": f"Different {i}",
                                    "url": f"https://example.com/{i}"}, path)
    assess_all(path)
    create_sample(path, size=5, diagnostic_size=2)
    metrics = evaluate(path)
    assert not metrics["passed"]
    assert metrics["human_reviewed"] == 0
    assert metrics["metrics"]["precision"] is None
    with pytest.raises(RuntimeError, match="already exists"):
        create_sample(path)
    assert freeze_predictions(path) == 7
    review = tmp_path / "review.csv"
    export_review(review, path)
    assert "independent_blinded" in review.read_text(encoding="utf-8-sig")


def test_import_requires_independent_attestation(tmp_path):
    path = tmp_path / "test.db"
    initialize_database(path)
    review = tmp_path / "review.csv"
    with review.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["article_id", "reviewer", "independent_blinded"])
        writer.writeheader()
        writer.writerow({"article_id": 1, "reviewer": "test", "independent_blinded": "no"})
    with pytest.raises(ValueError, match="independent blinded"):
        import_review(review, path)
