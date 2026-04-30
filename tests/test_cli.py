"""Lightweight tests for the CLI menu."""
from __future__ import annotations

from pathlib import Path

from src.api.semantic_scholar import SemanticScholarClient
from src.cli.interface import run_cli
from src.services.graph_builder import GraphBuilder
from src.utils.helpers import data_path


def build_sample_graph():
    sample = SemanticScholarClient.load_sample_dataset(data_path("sample_data.json"))
    return GraphBuilder().build_from_sample(sample)


def test_cli_exits_cleanly(monkeypatch, capsys):
    graph = build_sample_graph()
    monkeypatch.setattr("builtins.input", lambda _: "8")
    run_cli(graph, seed_id="P1")
    captured = capsys.readouterr()
    assert "Goodbye" in captured.out


def test_cli_view_metadata(monkeypatch, capsys):
    graph = build_sample_graph()
    first_id = next(iter(graph.nodes))
    inputs = iter(["1", first_id, "8"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    run_cli(graph, seed_id=first_id)
    captured = capsys.readouterr()
    assert "Paper Metadata" in captured.out
    assert first_id in captured.out


def test_cli_search_loaded_papers(monkeypatch, capsys):
    graph = build_sample_graph()
    first_title = next(iter(graph.nodes.values())).title
    query = first_title.split()[0] if first_title else ""
    inputs = iter(["7", query, "8"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    run_cli(graph, seed_id="P1")
    captured = capsys.readouterr()
    assert "Search Results" in captured.out or "No matching loaded papers found" in captured.out


def test_cli_visualize_full_graph(monkeypatch, tmp_path, capsys):
    graph = build_sample_graph()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("webbrowser.open", lambda *_args, **_kwargs: True)
    inputs = iter(["2", "8"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    run_cli(graph, seed_id="P1")
    captured = capsys.readouterr()
    assert "Opening:" in captured.out
    assert (tmp_path / "output" / "citation_graph.html").exists()
