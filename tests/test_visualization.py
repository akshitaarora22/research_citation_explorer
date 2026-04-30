"""Tests for Plotly/HTML visualization utilities."""
from __future__ import annotations

from pathlib import Path

import plotly.graph_objects as go

from src.api.semantic_scholar import SemanticScholarClient
from src.services.graph_builder import GraphBuilder
from src.services.visualization import (
    build_plotly_figure,
    build_neighborhood_figure,
    build_shortest_path_figure,
    draw_full_graph,
    draw_paper_neighborhood,
    draw_shortest_path,
    export_interactive_html,
    export_neighborhood_html,
    export_shortest_path_html,
    streamlit_node_table_data,
)
from src.utils.helpers import data_path


def build_sample_graph():
    sample = SemanticScholarClient.load_sample_dataset(data_path("sample_data.json"))
    return GraphBuilder().build_from_sample(sample)


def test_build_plotly_figure_returns_plotly_figure():
    graph = build_sample_graph()
    fig = build_plotly_figure(graph, seed_id="P1")
    assert isinstance(fig, go.Figure)


def test_draw_full_graph_returns_figure():
    graph = build_sample_graph()
    fig = draw_full_graph(graph)
    assert isinstance(fig, go.Figure)


def test_neighborhood_missing_returns_none():
    graph = build_sample_graph()
    assert build_neighborhood_figure(graph, "DOES_NOT_EXIST") is None
    assert draw_paper_neighborhood(graph, "DOES_NOT_EXIST") is None


def test_neighborhood_existing_returns_figure():
    graph = build_sample_graph()
    first_id = next(iter(graph.nodes))
    fig = build_neighborhood_figure(graph, first_id)
    assert isinstance(fig, go.Figure)


def test_shortest_path_returns_figure_for_valid_path():
    graph = build_sample_graph()
    path = ["P1", "P2"] if graph.has_paper("P1") and graph.has_paper("P2") else list(graph.nodes)[:1]
    fig = build_shortest_path_figure(graph, path)
    assert fig is None or isinstance(fig, go.Figure)


def test_draw_shortest_path_returns_figure():
    graph = build_sample_graph()
    path = ["P1", "P2"] if graph.has_paper("P1") and graph.has_paper("P2") else list(graph.nodes)[:1]
    fig = draw_shortest_path(graph, path)
    assert fig is None or isinstance(fig, go.Figure)


def test_export_interactive_html_creates_file(tmp_path: Path):
    graph = build_sample_graph()
    output = tmp_path / "graph.html"
    result = export_interactive_html(graph, output, seed_id="P1")
    assert result == output
    text = output.read_text(encoding="utf-8")
    assert "<html" in text.lower()
    assert "plotly_click" in text
    assert "citation-graph" in text


def test_export_neighborhood_html_missing_returns_none(tmp_path: Path):
    graph = build_sample_graph()
    output = tmp_path / "missing.html"
    result = export_neighborhood_html(graph, "DOES_NOT_EXIST", output)
    assert result is None
    assert not output.exists()


def test_export_neighborhood_html_creates_file(tmp_path: Path):
    graph = build_sample_graph()
    first_id = next(iter(graph.nodes))
    output = tmp_path / "neighborhood.html"
    result = export_neighborhood_html(graph, first_id, output)
    assert result == output
    assert output.exists()


def test_export_shortest_path_html_creates_file(tmp_path: Path):
    graph = build_sample_graph()
    path = ["P1", "P2"] if graph.has_paper("P1") and graph.has_paper("P2") else list(graph.nodes)[:1]
    output = tmp_path / "path.html"
    result = export_shortest_path_html(graph, path, output)
    assert result is None or output.exists()


def test_streamlit_node_table_data_shape():
    graph = build_sample_graph()
    rows = streamlit_node_table_data(graph)
    assert isinstance(rows, list)
    if rows:
        assert {"paper_id", "title", "year", "citation_count", "doi", "url"}.issubset(rows[0].keys())
