from __future__ import annotations

import argparse
import logging
import sys

from src.api.semantic_scholar import SemanticScholarClient
from src.cli.interface import run_cli
from src.services.graph_builder import GraphBuilder
from src.utils.helpers import data_path

from src.services.visualization import export_interactive_html
from pathlib import Path
import streamlit.components.v1 as components


def configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
        level=level,
    )


def build_graph(mode: str, seed: str, depth: int, max_nodes: int, direction: str, api_key: str | None = None):
    builder = GraphBuilder()

    if mode == "sample":
        sample_data = SemanticScholarClient.load_sample_dataset(data_path("sample_data.json"))
        return builder.build_from_sample(sample_data)

    client = SemanticScholarClient(
        cache_path=data_path("cache.json"),
        api_key=api_key,
    )
    builder = GraphBuilder(client=client)

    # Give the user a hint about the resolved identifier before fetching
    s2_id = SemanticScholarClient.build_s2_identifier(seed)
    logger = logging.getLogger(__name__)
    logger.info("Seed paper identifier: '%s'  →  S2 lookup ID: '%s'", seed, s2_id)

    graph = builder.build_from_api(
        seed_paper_id=seed,
        depth=depth,
        max_nodes=max_nodes,
        direction=direction,
    )

    nodes, edges = graph.size()
    if nodes == 0:
        logger.error(
            "Graph is empty — no papers could be fetched for seed '%s'.\n"
            "  • Verify the identifier is correct.\n"
            "  • Check your network connection.\n"
            "  • If you hit rate limits, pass --api-key to raise the quota.",
            seed,
        )
        sys.exit(1)

    return graph


def parse_args():
    parser = argparse.ArgumentParser(description="Research Paper Citation Explorer")
    parser.add_argument("--mode", choices=["sample", "live"], default="sample",
                        help="'sample' uses bundled data; 'live' fetches from Semantic Scholar")
    parser.add_argument("--seed", default="P1",
                        help="Seed paper identifier for live mode "
                             "(DOI, arXiv ID, or S2 paper ID)")
    parser.add_argument("--depth", type=int, default=1,
                        help="BFS depth (1 = seed + its direct references)")
    parser.add_argument("--max-nodes", type=int, default=100,
                        help="Maximum number of papers to add to the graph")
    parser.add_argument("--api-key", default=None,
                        help="Semantic Scholar API key (raises rate-limit quota)")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Enable debug-level logging")
    parser.add_argument(
        "--direction",
        choices=["references", "citations", "both"],
        default="both",
        help="Graph expansion direction: references, citations, or both.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    configure_logging(args.verbose)
    graph = build_graph(
        mode=args.mode,
        seed=args.seed,
        depth=args.depth,
        max_nodes=args.max_nodes,
        api_key=args.api_key,
        direction=args.direction,
    )

    # Fetch seed paper from graph
    seed_paper = graph.get_paper(args.seed)

    if seed_paper:
        print("\n=== Seed Paper (Loaded Graph Root) ===")

        print(f"ID: {seed_paper.paper_id}")

        if getattr(seed_paper, "doi", None):
            print(f"DOI: {seed_paper.doi}")

        if getattr(seed_paper, "arxiv_id", None):
            print(f"arXiv: {seed_paper.arxiv_id}")

        print(f"Title: {seed_paper.title}")
        print(f"Authors: {', '.join(seed_paper.author_names()) or 'Unknown'}")
        print(f"Year: {seed_paper.year}")
        print(f"Venue: {seed_paper.venue or 'N/A'}")
        print(f"Citation Count: {seed_paper.citation_count}")

        if getattr(seed_paper, "url", None):
            print(f"URL: {seed_paper.url}")

        if getattr(seed_paper, "abstract", None):
            abstract = seed_paper.abstract
            print(f"Abstract: {abstract[:400]}{'...' if len(abstract) > 400 else ''}")

        print("\n--------------------------------------\n")

    else:
        print("Warning: Seed paper not found in graph.")

    run_cli(graph, seed_id=args.seed)


if __name__ == "__main__":
    main()
