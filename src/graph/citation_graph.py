from __future__ import annotations

from collections import defaultdict, deque

from src.models.paper import Paper


class CitationGraph:
    def __init__(self) -> None:
        self.nodes: dict[str, Paper] = {}
        self.edges: dict[str, set[str]] = defaultdict(set)
        self.reverse_edges: dict[str, set[str]] = defaultdict(set)
        self.aliases: dict[str, str] = {}

    @staticmethod
    def normalize_identifier(identifier: str | None) -> str:
        if not identifier:
            return ""
        normalized = identifier.strip()
        if not normalized:
            return ""

        lowered = normalized.lower()
        doi_prefixes = ("https://doi.org/", "http://doi.org/", "doi.org/")
        for prefix in doi_prefixes:
            if lowered.startswith(prefix):
                normalized = normalized[len(prefix):]
                lowered = normalized.lower()
                break

        arxiv_prefixes = ("https://arxiv.org/abs/", "http://arxiv.org/abs/", "arxiv:")
        for prefix in arxiv_prefixes:
            if lowered.startswith(prefix):
                normalized = normalized[len(prefix):]
                break

        return normalized.strip()

    def _register_alias(self, alias: str | None, canonical_id: str) -> None:
        normalized = self.normalize_identifier(alias)
        if normalized:
            self.aliases[normalized] = canonical_id

    def add_paper(self, paper: Paper) -> None:
        self.nodes[paper.paper_id] = paper
        self.edges.setdefault(paper.paper_id, set())
        self.reverse_edges.setdefault(paper.paper_id, set())
        self._register_alias(paper.paper_id, paper.paper_id)
        self._register_alias(paper.doi, paper.paper_id)
        self._register_alias(paper.arxiv_id, paper.paper_id)
        if paper.url:
            self._register_alias(paper.url, paper.paper_id)

    def add_edge(self, citing_id: str, cited_id: str) -> None:
        citing_resolved = self.resolve_identifier(citing_id) or citing_id
        cited_resolved = self.resolve_identifier(cited_id) or cited_id
        self.edges[citing_resolved].add(cited_resolved)
        self.reverse_edges[cited_resolved].add(citing_resolved)

    def resolve_identifier(self, identifier: str | None) -> str | None:
        normalized = self.normalize_identifier(identifier)
        if not normalized:
            return None
        if normalized in self.nodes:
            return normalized
        return self.aliases.get(normalized)

    def has_paper(self, identifier: str) -> bool:
        return self.resolve_identifier(identifier) is not None

    def get_paper(self, identifier: str) -> Paper | None:
        resolved = self.resolve_identifier(identifier)
        if resolved is None:
            return None
        return self.nodes.get(resolved)

    def get_neighbors(self, identifier: str) -> list[str]:
        resolved = self.resolve_identifier(identifier)
        if resolved is None:
            return []
        return sorted(self.edges.get(resolved, set()))

    def get_citers(self, identifier: str) -> list[str]:
        resolved = self.resolve_identifier(identifier)
        if resolved is None:
            return []
        return sorted(self.reverse_edges.get(resolved, set()))

    def out_degree(self, identifier: str) -> int:
        resolved = self.resolve_identifier(identifier)
        if resolved is None:
            return 0
        return len(self.edges.get(resolved, set()))

    def in_degree(self, identifier: str) -> int:
        resolved = self.resolve_identifier(identifier)
        if resolved is None:
            return 0
        return len(self.reverse_edges.get(resolved, set()))

    def size(self) -> tuple[int, int]:
        edge_count = sum(len(neighbors) for neighbors in self.edges.values())
        return len(self.nodes), edge_count

    def shortest_path(self, start_id: str, end_id: str) -> list[str] | None:
        start_resolved = self.resolve_identifier(start_id)
        end_resolved = self.resolve_identifier(end_id)
        if start_resolved is None or end_resolved is None:
            return None
        if start_resolved == end_resolved:
            return [start_resolved]

        queue = deque([(start_resolved, [start_resolved])])
        visited = {start_resolved}

        while queue:
            current, path = queue.popleft()
            for neighbor in self.get_neighbors(current):
                if neighbor == end_resolved:
                    return path + [neighbor]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))
        return None

    def search_by_title(self, query: str) -> list[Paper]:
        query_lower = query.lower().strip()
        matches = [paper for paper in self.nodes.values() if query_lower in paper.title.lower()]
        return sorted(matches, key=lambda paper: (paper.year or 0, paper.title), reverse=True)

    def top_influential(self, n: int = 10) -> list[tuple[Paper, int]]:
        ranked = [
            (paper, self.in_degree(paper_id))
            for paper_id, paper in self.nodes.items()
        ]
        ranked.sort(key=lambda item: (item[1], item[0].citation_count or 0, item[0].title), reverse=True)
        return ranked[:n]
