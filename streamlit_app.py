from __future__ import annotations

from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from src.api.semantic_scholar import SemanticScholarClient
from src.services.graph_builder import GraphBuilder
from src.services.ranking import top_papers_by_in_degree
from src.services.visualization import (
    export_interactive_html,
    export_neighborhood_html,
    export_shortest_path_html,
)
from src.utils.helpers import data_path


DEFAULT_LIVE_SEED = "204e3073870fae3d05bcbc2f6a8e263d9b72e776"

st.set_page_config(page_title="Research Paper Citation Explorer", layout="wide")
st.title("Research Paper Citation Explorer")

mode = st.sidebar.selectbox("Data mode", ["sample", "live"], index=0)
depth = st.sidebar.slider("Graph depth", min_value=1, max_value=5, value=3)
max_nodes = st.sidebar.slider("Max nodes", min_value=5, max_value=300, value=100)

seed_default = "P1" if mode == "sample" else DEFAULT_LIVE_SEED
seed = st.sidebar.text_input("Seed paper ID", value=seed_default)

api_key = st.sidebar.text_input("Semantic Scholar API key optional", type="password")


@st.cache_resource
def load_graph(
    selected_mode: str,
    selected_seed: str,
    selected_depth: int,
    selected_max_nodes: int,
    selected_api_key: str | None,
):
    if selected_mode == "sample":
        sample = SemanticScholarClient.load_sample_dataset(data_path("sample_data.json"))
        builder = GraphBuilder()
        return builder.build_from_sample(sample)

    client = SemanticScholarClient(
        cache_path=data_path("cache.json"),
        api_key=selected_api_key or None,
    )
    builder = GraphBuilder(client=client)
    return builder.build_from_api(
        selected_seed,
        depth=selected_depth,
        max_nodes=selected_max_nodes,
    )


graph = load_graph(mode, seed, depth, max_nodes, api_key)
node_count, edge_count = graph.size()

col1, col2 = st.columns(2)
col1.metric("Papers", node_count)
col2.metric("Citation edges", edge_count)

st.caption("Live mode accepts a Semantic Scholar paper ID")


st.subheader("Interactive Citation Graph")

output_dir = Path("output")
output_dir.mkdir(exist_ok=True)

full_graph_path = output_dir / "graph.html"
export_interactive_html(graph, full_graph_path, max_labels=10, seed_id=seed,)

with open(full_graph_path, "r", encoding="utf-8") as f:
    html_data = f.read()

components.html(html_data, height=850, scrolling=True)

st.subheader("Paper Neighborhood")

center_default = "P1" if mode == "sample" else seed
center_id = st.text_input("Paper ID or DOI for neighborhood view", value=center_default)

if center_id:
    neighborhood_path = output_dir / "neighborhood_graph.html"
    result = export_neighborhood_html(graph, center_id, neighborhood_path)

    if result is None:
        st.warning("Paper ID not found in the current graph.")
    else:
        with open(neighborhood_path, "r", encoding="utf-8") as f:
            neighborhood_html = f.read()

        components.html(neighborhood_html, height=800, scrolling=True)

st.subheader("Shortest Citation Path")

path_col1, path_col2 = st.columns(2)
start_default = "P1" if mode == "sample" else seed
end_default = "P5" if mode == "sample" else ""

start_id = path_col1.text_input("Start paper ID / DOI", value=start_default)
end_id = path_col2.text_input("End paper ID / DOI", value=end_default)

path = graph.shortest_path(start_id, end_id) if start_id and end_id else None

if path:
    st.write("Path:", " → ".join(path))

    shortest_path_file = output_dir / "shortest_path_graph.html"
    result = export_shortest_path_html(graph, path, shortest_path_file)

    if result is not None:
        with open(shortest_path_file, "r", encoding="utf-8") as f:
            shortest_html = f.read()

        components.html(shortest_html, height=750, scrolling=True)

elif end_id:
    st.info("No path found for the selected papers.")

st.subheader("Search papers")
query = st.text_input("Enter title keyword")

if query:
    results = graph.search_by_title(query)
    if results:
        for paper in results[:10]:
            doi_text = f" | DOI: {paper.doi}" if paper.doi else ""
            authors = ", ".join(paper.author_names())
            st.write(f"**{paper.title}**")
            st.write(
                f"ID: `{paper.paper_id}`{doi_text} | "
                f"Year: {paper.year} | Authors: {authors}"
            )
    else:
        st.info("No papers found.")

st.subheader("Top influential papers")
for title, score in top_papers_by_in_degree(graph, n=5):
    st.write(f"- {title} — cited by {score} paper(s) in this graph")



st.subheader("Loaded Papers")

for paper in list(graph.nodes.values())[: min(25, len(graph.nodes))]:
    doi_text = f" | DOI: {paper.doi}" if paper.doi else ""
    st.write(f"- **{paper.title}** — `{paper.paper_id}`{doi_text}")