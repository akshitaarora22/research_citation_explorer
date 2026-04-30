from __future__ import annotations

from pathlib import Path
import webbrowser
from typing import Any

from src.services.ranking import top_papers_by_in_degree
from src.services.visualization import (
    export_interactive_html,
    export_neighborhood_html,
    export_shortest_path_html,
)


def _open_html(path: Path) -> None:
    path = path.resolve()
    print(f"Opening: {path}")
    webbrowser.open(path.as_uri())


def _print_paper(paper: Any, graph: Any | None = None) -> None:
    print("\n=== Paper Metadata ===")
    print(f"Semantic Scholar ID: {paper.paper_id}")
    if getattr(paper, "doi", None):
        print(f"DOI: {paper.doi}")
    if getattr(paper, "arxiv_id", None):
        print(f"arXiv ID: {paper.arxiv_id}")
    print(f"Title: {paper.title}")
    print(f"Authors: {', '.join(paper.author_names()) or 'Unknown'}")
    print(f"Year: {paper.year}")
    print(f"Venue: {paper.venue or 'N/A'}")
    print(f"Citation count from Semantic Scholar: {paper.citation_count}")
    if graph is not None:
        print(f"Cited by papers inside this graph: {graph.in_degree(paper.paper_id)}")
        print(f"Outgoing edges from this node inside this graph: {graph.out_degree(paper.paper_id)}")
    if getattr(paper, "url", None):
        print(f"URL: {paper.url}")
    if getattr(paper, "abstract", None):
        abstract = paper.abstract
        print(f"Abstract: {abstract[:500]}{'...' if len(abstract) > 500 else ''}")


def _get_paper_or_warn(graph: Any, prompt: str = "Enter paper ID or DOI: "):
    identifier = input(prompt).strip()
    paper = graph.get_paper(identifier)
    if paper is None:
        print("Paper not found in the current graph.")
        print("Tip: the CLI can only inspect papers loaded when the graph was built.")
        return None, identifier
    return paper, identifier


def run_cli(graph: Any, seed_id: str | None = None) -> None:
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)

    while True:
        print("\n=== Research Paper Citation Explorer ===")

        print("1. View paper metadata by Semantic Scholar Paper ID (for any node in the generated graph)")
        print("2. Visualize citation graph")
        print("3. Visualize paper neighborhood graph")
        print("4. List influential papers")
        print("5. Show citations/references from a paper")
        print("6. Find shortest path from one paper ID to another")
        print("7. Search loaded papers by title")
        print("8. Exit")

        choice = input("Choose an option: ").strip()

        if choice == "1":
            paper, _ = _get_paper_or_warn(graph, "Enter Semantic Scholar paper ID or DOI: ")
            if paper:
                _print_paper(paper, graph)

        elif choice == "2":
            output_path = output_dir / "citation_graph.html"
            export_interactive_html(
                graph,
                output_path,
                max_labels=8,
                seed_id=seed_id,
                title="Research Paper Citation Graph",
            )
            _open_html(output_path)

        elif choice == "3":
            paper, identifier = _get_paper_or_warn(graph, "Enter center paper ID or DOI: ")
            if paper:
                output_path = output_dir / "paper_neighborhood.html"
                result = export_neighborhood_html(
                    graph,
                    identifier,
                    output_path,
                    max_labels=14,
                    title=f"Neighborhood: {paper.short_title(70)}",
                )
                if result is None:
                    print("Could not create neighborhood visualization.")
                else:
                    _open_html(output_path)

        elif choice == "4":
            rankings = top_papers_by_in_degree(graph, n=10)
            if not rankings:
                print("No influential-paper ranking available.")
            else:
                print("\n=== Influential Papers in Current Graph ===")
                print("Ranking uses in-degree inside this graph, not global citation count.")
                for idx, (title, score) in enumerate(rankings, start=1):
                    print(f"{idx}. {title} — cited by {score} paper(s) in this graph")

        elif choice == "5":
            paper, identifier = _get_paper_or_warn(graph, "Enter paper ID or DOI: ")
            if not paper:
                continue

            neighbors = graph.get_neighbors(identifier)
            if not neighbors:
                print("No outgoing citation/reference edges found for this paper in the current graph.")
            else:
                print(f"\n=== Papers connected outward from: {paper.short_title(80)} ===")
                print("Edge meaning: A -> B means A cites B.")
                for neighbor_id in neighbors:
                    neighbor = graph.get_paper(neighbor_id)
                    if neighbor:
                        doi_text = f" | DOI: {neighbor.doi}" if getattr(neighbor, "doi", None) else ""
                        print(f"- {neighbor.paper_id}: {neighbor.title} ({neighbor.year}){doi_text}")
                    else:
                        print(f"- {neighbor_id}")

        elif choice == "6":
            start_id = input("Start paper ID or DOI: ").strip()
            end_id = input("End paper ID or DOI: ").strip()
            path = graph.shortest_path(start_id, end_id)

            if not path:
                print("No path found in the current graph.")
                print("Tip: try increasing --depth or --max-nodes when building the graph.")
            else:
                print("\nShortest path:")
                print(" -> ".join(path))

                make_plot = input("Visualize this path? [y/N]: ").strip().lower()
                if make_plot == "y":
                    output_path = output_dir / "shortest_path.html"
                    result = export_shortest_path_html(
                        graph,
                        path,
                        output_path,
                        max_labels=30,
                        title="Shortest Citation Path",
                    )
                    if result is None:
                        print("Could not create shortest path visualization.")
                    else:
                        _open_html(output_path)

        elif choice == "7":
            query = input("Enter title keyword: ").strip()
            results = graph.search_by_title(query)
            if not results:
                print("No matching loaded papers found.")
            else:
                print("\n=== Search Results ===")
                for paper in results[:15]:
                    doi_text = f" | DOI: {paper.doi}" if getattr(paper, "doi", None) else ""
                    print(f"- {paper.paper_id}: {paper.title} ({paper.year}){doi_text}")

        elif choice == "8":
            print("Goodbye.")
            break

        else:
            print("Invalid option.")
