"""Tests for Paper and Author model classes."""
from __future__ import annotations

from src.models.author import Author
from src.models.paper import Paper


class TestPaper:
    def test_short_title_truncates(self):
        paper = Paper(paper_id="1", title="A" * 70)
        assert paper.short_title(20).endswith("...")
        assert len(paper.short_title(20)) == 20

    def test_short_title_no_truncation_needed(self):
        paper = Paper(paper_id="1", title="Short title")
        assert paper.short_title(60) == "Short title"

    def test_from_api_data_extracts_external_ids(self):
        paper = Paper.from_api_data(
            {
                "paperId": "abc123",
                "title": "Attention Is All You Need",
                "authors": [{"name": "Ashish Vaswani", "authorId": "1"}],
                "year": 2017,
                "externalIds": {
                    "DOI": "10.48550/arXiv.1706.03762",
                    "ArXiv": "1706.03762",
                },
            }
        )
        assert paper.paper_id == "abc123"
        assert paper.title == "Attention Is All You Need"
        assert paper.year == 2017
        assert paper.doi == "10.48550/arXiv.1706.03762"
        assert paper.arxiv_id == "1706.03762"
        assert paper.author_names() == ["Ashish Vaswani"]

    def test_from_api_data_handles_missing_fields(self):
        paper = Paper.from_api_data({"paperId": "xyz"})
        assert paper.title == "Untitled Paper"
        assert paper.authors == []
        assert paper.year is None
        assert paper.doi is None
        assert paper.abstract == ""
        assert paper.venue == ""
        assert paper.url == ""

    def test_from_api_data_handles_arxiv_uppercase_key(self):
        paper = Paper.from_api_data(
            {
                "paperId": "xyz",
                "title": "Test",
                "externalIds": {"ARXIV": "1234.56789"},
            }
        )
        assert paper.arxiv_id == "1234.56789"

    def test_from_sample_data(self):
        paper = Paper.from_sample_data(
            {
                "paperId": "P1",
                "title": "Sample Paper",
                "authors": ["Alice", "Bob"],
                "year": 2021,
                "citationCount": 42,
                "doi": "10.0000/sample",
                "arxivId": "2101.00001",
            }
        )
        assert paper.paper_id == "P1"
        assert len(paper.authors) == 2
        assert paper.doi == "10.0000/sample"
        assert paper.arxiv_id == "2101.00001"
        assert paper.citation_count == 42

    def test_to_dict_round_trip(self):
        paper = Paper(
            paper_id="xyz",
            title="Round-trip test",
            doi="10.1/test",
            arxiv_id="1234.56789",
            year=2022,
        )
        d = paper.to_dict()
        assert d["paperId"] == "xyz"
        assert d["externalIds"]["DOI"] == "10.1/test"
        assert d["externalIds"]["ArXiv"] == "1234.56789"


class TestAuthor:
    def test_display_name_with_name(self):
        a = Author(name="Grace Hopper")
        assert a.display_name() == "Grace Hopper"

    def test_display_name_fallback(self):
        a = Author(name="", author_id="99")
        assert a.display_name() != ""
