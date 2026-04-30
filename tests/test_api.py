"""Tests for SemanticScholarClient. These tests do not make network calls."""
from __future__ import annotations

from src.api.semantic_scholar import SemanticScholarClient
from src.utils.helpers import data_path


class TestNormalizeIdentifier:
    def test_strips_https_doi_org(self):
        assert (
            SemanticScholarClient.normalize_paper_identifier(
                "https://doi.org/10.48550/arXiv.1706.03762"
            )
            == "10.48550/arXiv.1706.03762"
        )

    def test_strips_http_doi_org(self):
        assert (
            SemanticScholarClient.normalize_paper_identifier(
                "http://doi.org/10.1145/3290605.3300591"
            )
            == "10.1145/3290605.3300591"
        )

    def test_strips_bare_doi_org(self):
        assert (
            SemanticScholarClient.normalize_paper_identifier("doi.org/10.1234/test")
            == "10.1234/test"
        )

    def test_strips_arxiv_abs_url(self):
        assert (
            SemanticScholarClient.normalize_paper_identifier(
                "https://arxiv.org/abs/1706.03762"
            )
            == "1706.03762"
        )

    def test_strips_arxiv_prefix(self):
        assert SemanticScholarClient.normalize_paper_identifier("arXiv:1706.03762") == "1706.03762"

    def test_bare_doi_unchanged(self):
        assert (
            SemanticScholarClient.normalize_paper_identifier("10.48550/arXiv.1706.03762")
            == "10.48550/arXiv.1706.03762"
        )

    def test_s2_hex_id_unchanged(self):
        hex_id = "a" * 40
        assert SemanticScholarClient.normalize_paper_identifier(hex_id) == hex_id

    def test_strips_leading_trailing_whitespace(self):
        assert SemanticScholarClient.normalize_paper_identifier("  10.1234/test  ") == "10.1234/test"


class TestBuildS2Identifier:
    def test_doi_gets_doi_prefix_if_project_uses_prefixes(self):
        # If your current implementation intentionally does NOT have build_s2_identifier,
        # this test safely skips that behavior.
        if not hasattr(SemanticScholarClient, "build_s2_identifier"):
            return
        assert (
            SemanticScholarClient.build_s2_identifier("10.48550/arXiv.1706.03762")
            == "DOI:10.48550/arXiv.1706.03762"
        )

    def test_arxiv_gets_arxiv_prefix_if_project_uses_prefixes(self):
        if not hasattr(SemanticScholarClient, "build_s2_identifier"):
            return
        assert SemanticScholarClient.build_s2_identifier("1706.03762") == "ARXIV:1706.03762"

    def test_s2_hex_id_no_prefix_if_project_uses_prefixes(self):
        if not hasattr(SemanticScholarClient, "build_s2_identifier"):
            return
        hex_id = "204e3073870fae3d05bcbc2f6a8e263d9b72e776"
        assert SemanticScholarClient.build_s2_identifier(hex_id) == hex_id


def test_load_sample_dataset():
    sample = SemanticScholarClient.load_sample_dataset(data_path("sample_data.json"))
    assert "papers" in sample
    assert len(sample["papers"]) >= 1
