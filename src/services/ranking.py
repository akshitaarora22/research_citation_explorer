from __future__ import annotations

from src.graph.citation_graph import CitationGraph


def top_papers_by_in_degree(graph: CitationGraph, n: int = 10) -> list[tuple[str, int]]:
    return [(paper.title, score) for paper, score in graph.top_influential(n=n)]
