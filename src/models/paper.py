from __future__ import annotations

from dataclasses import dataclass, field

from .author import Author


@dataclass
class Paper:
    paper_id: str
    title: str
    authors: list[Author] = field(default_factory=list)
    year: int | None = None
    abstract: str = ""
    venue: str = ""
    url: str = ""
    citation_count: int | None = None
    doi: str | None = None
    arxiv_id: str | None = None

    def author_names(self) -> list[str]:
        return [author.display_name() for author in self.authors]

    def short_title(self, max_len: int = 60) -> str:
        if len(self.title) <= max_len:
            return self.title
        return self.title[: max_len - 3] + "..."

    @classmethod
    def from_api_data(cls, data: dict) -> "Paper":
        authors = [
            Author(name=author.get("name", "Unknown Author"), author_id=author.get("authorId"))
            for author in data.get("authors", [])
        ]
        external_ids = data.get("externalIds", {}) or {}
        return cls(
            paper_id=data.get("paperId", ""),
            title=data.get("title", "Untitled Paper"),
            authors=authors,
            year=data.get("year"),
            abstract=data.get("abstract", "") or "",
            venue=data.get("venue", "") or "",
            url=data.get("url", "") or "",
            citation_count=data.get("citationCount"),
            doi=external_ids.get("DOI") or None,
            arxiv_id=external_ids.get("ArXiv") or external_ids.get("ARXIV") or None,
        )

    @classmethod
    def from_sample_data(cls, data: dict) -> "Paper":
        authors = [Author(name=name) for name in data.get("authors", [])]
        return cls(
            paper_id=data["paperId"],
            title=data.get("title", "Untitled Paper"),
            authors=authors,
            year=data.get("year"),
            abstract=data.get("abstract", "") or "",
            venue=data.get("venue", "") or "",
            url=data.get("url", "") or "",
            citation_count=data.get("citationCount"),
            doi=data.get("doi"),
            arxiv_id=data.get("arxivId"),
        )

    def to_dict(self) -> dict:
        external_ids = {}
        if self.doi:
            external_ids["DOI"] = self.doi
        if self.arxiv_id:
            external_ids["ArXiv"] = self.arxiv_id

        return {
            "paperId": self.paper_id,
            "title": self.title,
            "authors": [{"name": a.name, "authorId": a.author_id} for a in self.authors],
            "year": self.year,
            "abstract": self.abstract,
            "venue": self.venue,
            "url": self.url,
            "citationCount": self.citation_count,
            "externalIds": external_ids,
        }
