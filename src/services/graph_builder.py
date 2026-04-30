from __future__ import annotations

import logging
from collections import deque

from src.graph.citation_graph import CitationGraph
from src.models.paper import Paper
from src.models.author import Author

logger = logging.getLogger(__name__)


class GraphBuilder:
    def __init__(self, client=None) -> None:
        self.client = client

    def build_from_sample(self, sample_data: dict) -> CitationGraph:
        graph = CitationGraph()

        for paper_data in sample_data.get("papers", []):
            paper = Paper.from_sample_data(paper_data)
            graph.add_paper(paper)

        for paper_data in sample_data.get("papers", []):
            source_id = paper_data["paperId"]
            for ref_id in paper_data.get("references", []):
                if graph.has_paper(ref_id):
                    graph.add_edge(source_id, ref_id)

        return graph

    def build_from_api(
            self,
            seed_paper_id: str,
            depth: int = 1,
            max_nodes: int = 200,
            direction: str = "both",
    ) -> CitationGraph:
        if self.client is None:
            raise ValueError("API client is required for live graph building.")

        if direction not in {"references", "citations", "both"}:
            raise ValueError("direction must be 'references', 'citations', or 'both'")

        graph = CitationGraph()
        seed_identifier = self.client.normalize_paper_identifier(seed_paper_id)

        visited_requests: set[str] = set()
        queue = deque([(seed_identifier, 0)])

        while queue and len(graph.nodes) < max_nodes:
            requested_id, current_depth = queue.popleft()
            normalized_requested = self.client.normalize_paper_identifier(requested_id)

            if normalized_requested in visited_requests or current_depth > depth:
                continue

            visited_requests.add(normalized_requested)

            data = self.client.fetch_paper(normalized_requested)
            if not data or not data.get("paperId"):
                continue

            paper = Paper.from_api_data(data)
            graph.add_paper(paper)

            # Important: register user-provided DOI/arXiv/S2 ID as alias
            graph._register_alias(normalized_requested, paper.paper_id)

            neighbors = []

            if direction in {"references", "both"}:
                for ref in data.get("references", []) or []:
                    ref_id = ref.get("paperId")
                    if ref_id:
                        neighbors.append(("reference", ref, ref_id))

            if direction in {"citations", "both"}:
                for cit in data.get("citations", []) or []:
                    cit_id = cit.get("paperId")
                    if cit_id:
                        neighbors.append(("citation", cit, cit_id))

            for relation_type, neighbor_data, neighbor_id in neighbors:
                if len(graph.nodes) >= max_nodes:
                    break

                external_ids = neighbor_data.get("externalIds", {}) or {}

                if not graph.has_paper(neighbor_id):
                    neighbor_paper = Paper(
                        paper_id=neighbor_id,
                        title=neighbor_data.get("title") or neighbor_id,
                        authors=[
                            Author(
                                name=a.get("name", "Unknown Author"),
                                author_id=a.get("authorId"),
                            )
                            for a in neighbor_data.get("authors", []) or []
                        ],
                        year=neighbor_data.get("year"),
                        citation_count=neighbor_data.get("citationCount"),
                        doi=external_ids.get("DOI") or None,
                        arxiv_id=external_ids.get("ArXiv") or external_ids.get("ARXIV") or None,
                    )
                    graph.add_paper(neighbor_paper)

                graph._register_alias(external_ids.get("DOI"), neighbor_id)
                graph._register_alias(
                    external_ids.get("ArXiv") or external_ids.get("ARXIV"),
                    neighbor_id,
                )

                if relation_type == "reference":
                    # Current paper cites older/reference paper
                    graph.add_edge(paper.paper_id, neighbor_id)
                else:
                    # Neighbor paper cites current paper
                    graph.add_edge(neighbor_id, paper.paper_id)

                if current_depth + 1 <= depth:
                    next_identifier = (
                            external_ids.get("DOI")
                            or external_ids.get("ArXiv")
                            or external_ids.get("ARXIV")
                            or neighbor_id
                    )
                    queue.append((next_identifier, current_depth + 1))

        return graph
