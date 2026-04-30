from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import networkx as nx
import plotly.graph_objects as go
import plotly.io as pio


def _safe_year(paper: Any) -> int | None:
    year = getattr(paper, "year", None)
    return year if isinstance(year, int) else None


def _safe_citation_count(paper: Any) -> int:
    count = getattr(paper, "citation_count", None)
    return count if isinstance(count, int) and count >= 0 else 0


def _paper_url(paper: Any, fallback_id: str) -> str:
    url = getattr(paper, "url", "") or ""
    doi = getattr(paper, "doi", None)
    arxiv_id = getattr(paper, "arxiv_id", None)

    if url:
        return url
    if doi:
        return f"https://doi.org/{doi}"
    if arxiv_id:
        return f"https://arxiv.org/abs/{arxiv_id}"
    return f"https://www.semanticscholar.org/paper/{fallback_id}"


def _paper_to_node_attrs(paper: Any, paper_id: str) -> dict[str, Any]:
    return {
        "label": getattr(paper, "title", "") or paper_id,
        "year": _safe_year(paper),
        "citation_count": _safe_citation_count(paper),
        "url": _paper_url(paper, paper_id),
        "doi": getattr(paper, "doi", None),
        "venue": getattr(paper, "venue", "") or "",
    }


def to_networkx(citation_graph: Any, seed_id: str | None = None) -> nx.DiGraph:
    graph_nx = nx.DiGraph()
    seed_resolved = citation_graph.resolve_identifier(seed_id) if seed_id else None

    # for paper_id, paper in citation_graph.nodes.items():
    #     graph_nx.add_node(paper_id, **_paper_to_node_attrs(paper, paper_id))
    #
    # for citing_id, cited_ids in citation_graph.edges.items():
    #     for cited_id in cited_ids:
    #         if citing_id in citation_graph.nodes and cited_id in citation_graph.nodes:
    #             graph_nx.add_edge(citing_id, cited_id)
    for paper_id, paper in citation_graph.nodes.items():
        graph_nx.add_node(
            paper_id,
            label=getattr(paper, "title", "") or paper_id,
            year=_safe_year(paper),
            citation_count=_safe_citation_count(paper),
            url=_paper_url(paper, paper_id),
            is_seed=(paper_id == seed_resolved),
        )

    for citing_id, cited_ids in citation_graph.edges.items():
        for cited_id in cited_ids:
            if cited_id in citation_graph.nodes:
                graph_nx.add_edge(citing_id, cited_id)

    return graph_nx


def neighborhood_to_networkx(citation_graph: Any, center_paper_id: str) -> nx.DiGraph | None:
    resolved_id = citation_graph.resolve_identifier(center_paper_id)
    if resolved_id is None or resolved_id not in citation_graph.nodes:
        return None

    graph_nx = nx.DiGraph()
    center_paper = citation_graph.nodes[resolved_id]
    graph_nx.add_node(resolved_id, **_paper_to_node_attrs(center_paper, resolved_id), is_center=True)

    for neighbor_id in citation_graph.get_neighbors(resolved_id):
        if neighbor_id in citation_graph.nodes:
            paper = citation_graph.nodes[neighbor_id]
            graph_nx.add_node(neighbor_id, **_paper_to_node_attrs(paper, neighbor_id), is_center=False)
            graph_nx.add_edge(resolved_id, neighbor_id)

    if hasattr(citation_graph, "get_citers"):
        for citer_id in citation_graph.get_citers(resolved_id):
            if citer_id in citation_graph.nodes:
                paper = citation_graph.nodes[citer_id]
                graph_nx.add_node(citer_id, **_paper_to_node_attrs(paper, citer_id), is_center=False)
                graph_nx.add_edge(citer_id, resolved_id)

    return graph_nx


def path_to_networkx(citation_graph: Any, path: list[str]) -> nx.DiGraph | None:
    if not path:
        return None

    graph_nx = nx.DiGraph()
    canonical_path: list[str] = []

    for identifier in path:
        paper = citation_graph.get_paper(identifier)
        if paper is None:
            continue
        paper_id = paper.paper_id
        canonical_path.append(paper_id)
        graph_nx.add_node(paper_id, **_paper_to_node_attrs(paper, paper_id), is_center=False)

    for source, target in zip(canonical_path, canonical_path[1:]):
        graph_nx.add_edge(source, target)

    return graph_nx


def _compute_year_layout(graph_nx: nx.DiGraph) -> tuple[dict[str, tuple[float, float]], list[int]]:
    year_groups: dict[int, list[str]] = {}
    unknown_nodes: list[str] = []

    for node_id, data in graph_nx.nodes(data=True):
        year = data.get("year")
        if year is None:
            unknown_nodes.append(node_id)
        else:
            year_groups.setdefault(year, []).append(node_id)

    sorted_years = sorted(year_groups)
    pos: dict[str, tuple[float, float]] = {}

    for y_index, year in enumerate(sorted_years):
        nodes = sorted(
            year_groups[year],
            key=lambda n: (
                -graph_nx.nodes[n].get("citation_count", 0),
                graph_nx.nodes[n].get("label", ""),
            ),
        )
        width = len(nodes)
        xs = [i - (width - 1) / 2 for i in range(width)] if width > 1 else [0.0]
        for x, node_id in zip(xs, nodes):
            pos[node_id] = (x, -float(y_index))

    if unknown_nodes:
        y_index = len(sorted_years)
        nodes = sorted(
            unknown_nodes,
            key=lambda n: (
                -graph_nx.nodes[n].get("citation_count", 0),
                graph_nx.nodes[n].get("label", ""),
            ),
        )
        width = len(nodes)
        xs = [i - (width - 1) / 2 for i in range(width)] if width > 1 else [0.0]
        for x, node_id in zip(xs, nodes):
            pos[node_id] = (x, -float(y_index))

    return pos, sorted_years


def _compute_node_sizes(graph_nx: nx.DiGraph, min_size: float = 14, max_size: float = 48) -> list[float]:
    counts = [graph_nx.nodes[n].get("citation_count", 0) for n in graph_nx.nodes]
    if not counts:
        return []

    transformed = [math.sqrt(max(c, 0)) for c in counts]
    lo = min(transformed)
    hi = max(transformed)

    if hi == lo:
        return [min_size for _ in transformed]

    return [min_size + (v - lo) * (max_size - min_size) / (hi - lo) for v in transformed]


def _build_hover_text(node_data: dict[str, Any]) -> str:
    title = node_data.get("label", "Untitled")
    year = node_data.get("year") or "Unknown"
    citation_count = node_data.get("citation_count", 0)
    venue = node_data.get("venue", "")
    doi = node_data.get("doi") or ""
    url = node_data.get("url", "")

    parts = [
        f"<b>{title}</b>",
        f"Year: {year}",
        f"Citations: {citation_count}",
    ]
    if venue:
        parts.append(f"Venue: {venue}")
    if doi:
        parts.append(f"DOI: {doi}")
    parts.append(f"URL: {url}")
    parts.append("<i>Click node to open paper</i>")
    return "<br>".join(parts)


def _edge_traces(
    graph_nx: nx.DiGraph,
    pos: dict[str, tuple[float, float]],
    highlighted_edges: set[tuple[str, str]] | None = None,
) -> list[go.Scatter]:
    highlighted_edges = highlighted_edges or set()

    normal_x: list[float] = []
    normal_y: list[float] = []
    highlight_x: list[float] = []
    highlight_y: list[float] = []

    for source, target in graph_nx.edges():
        if source not in pos or target not in pos:
            continue
        x0, y0 = pos[source]
        x1, y1 = pos[target]

        if (source, target) in highlighted_edges:
            highlight_x.extend([x0, x1, None])
            highlight_y.extend([y0, y1, None])
        else:
            normal_x.extend([x0, x1, None])
            normal_y.extend([y0, y1, None])

    traces: list[go.Scatter] = [
        go.Scatter(
            x=normal_x,
            y=normal_y,
            mode="lines",
            line=dict(width=1, color="rgba(120,120,120,0.35)"),
            hoverinfo="none",
            name="Citation edge",
        )
    ]

    if highlight_x:
        traces.append(
            go.Scatter(
                x=highlight_x,
                y=highlight_y,
                mode="lines",
                line=dict(width=4, color="rgba(30,30,30,0.85)"),
                hoverinfo="none",
                name="Highlighted path",
            )
        )

    return traces


def build_plotly_figure_from_nx(
    graph_nx: nx.DiGraph,
    max_labels: int = 12,
    title: str = "Research Paper Citation Graph",
    height: int = 850,
    highlighted_path: list[str] | None = None,
) -> go.Figure:
    pos, sorted_years = _compute_year_layout(graph_nx)

    highlighted_nodes: set[str] = set(highlighted_path or [])
    highlighted_edges: set[tuple[str, str]] = set(zip(highlighted_path, highlighted_path[1:])) if highlighted_path else set()

    edge_traces = _edge_traces(graph_nx, pos, highlighted_edges)

    node_ids = list(graph_nx.nodes())
    node_x = [pos[n][0] for n in node_ids]
    node_y = [pos[n][1] for n in node_ids]
    node_sizes = _compute_node_sizes(graph_nx)
    fallback_year = min(sorted_years) - 1 if sorted_years else 1900
    node_years = [graph_nx.nodes[n].get("year") or fallback_year for n in node_ids]
    hover_text = [_build_hover_text(graph_nx.nodes[n]) for n in node_ids]
    node_urls = [graph_nx.nodes[n].get("url", "") for n in node_ids]

    ranked = sorted(
        node_ids,
        key=lambda n: (
            graph_nx.nodes[n].get("is_center", False),
            graph_nx.nodes[n].get("citation_count", 0),
            graph_nx.nodes[n].get("year") or -1,
        ),
        reverse=True,
    )[:max_labels]

    label_set = set(ranked) | highlighted_nodes
    label_set |= {n for n in node_ids if graph_nx.nodes[n].get("is_center", False)}

    text: list[str] = []
    for node_id in node_ids:
        label = graph_nx.nodes[node_id].get("label", node_id)
        if node_id in label_set:
            text.append((label[:22] + "…") if len(label) > 23 else label)
        else:
            text.append("")
    line_widths = []
    line_colors = []
    for node_id in node_ids:
        if graph_nx.nodes[node_id].get("is_seed", False):
            line_widths.append(5)
            line_colors.append("rgba(220,20,60,1)")  # red outline
        elif graph_nx.nodes[node_id].get("is_center", False):
            line_widths.append(4)
            line_colors.append("rgba(0,0,0,1)")
        elif node_id in highlighted_nodes:
            line_widths.append(3)
            line_colors.append("rgba(0,0,0,0.95)")
        else:
            line_widths.append(0.8)
            line_colors.append("rgba(40,40,40,0.7)")

    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        text=text,
        textposition="top center",
        textfont=dict(size=10),
        hoverinfo="text",
        hovertext=hover_text,
        customdata=node_urls,
        marker=dict(
            size=node_sizes,
            color=node_years,
            colorscale="Viridis",
            showscale=True,
            colorbar=dict(title="Publication Year"),
            line=dict(width=line_widths, color=line_colors),
            opacity=0.95,
        ),
        name="Papers",
    )

    year_tickvals = [-float(i) for i in range(len(sorted_years))]
    year_ticktext = [str(y) for y in sorted_years]

    fig = go.Figure(data=edge_traces + [node_trace])
    fig.update_layout(
        title=title,
        showlegend=False,
        hovermode="closest",
        height=height,
        margin=dict(l=95, r=70, t=95, b=45),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, title=""),
        yaxis=dict(
            showgrid=True,
            gridcolor="rgba(180,180,180,0.2)",
            zeroline=False,
            tickmode="array",
            tickvals=year_tickvals,
            ticktext=year_ticktext,
            title=dict(text="Year (older at top)", standoff=26),
            automargin=True,
        ),
        annotations=[
            dict(
                x=0.5,
                y=1.05,
                xref="paper",
                yref="paper",
                text="Node size = citation count | Node color = publication year | Hover for metadata | Click node to open paper",
                showarrow=False,
                font=dict(size=12),
            )
        ],
    )
    return fig


def build_plotly_figure(
    citation_graph: Any,
    max_labels: int = 12,
    title: str = "Research Paper Citation Graph",
    height: int = 850,
    seed_id: str | None = None,
) -> go.Figure:
    graph_nx = to_networkx(citation_graph, seed_id=seed_id)
    return build_plotly_figure_from_nx(graph_nx, max_labels=max_labels, title=title, height=height)


def build_neighborhood_figure(
    citation_graph: Any,
    center_paper_id: str,
    max_labels: int = 20,
    title: str | None = None,
    height: int = 750,
) -> go.Figure | None:
    graph_nx = neighborhood_to_networkx(citation_graph, center_paper_id)
    if graph_nx is None:
        return None

    center = citation_graph.get_paper(center_paper_id)
    display_title = title or f"Citation Neighborhood: {center.short_title(60) if center else center_paper_id}"
    return build_plotly_figure_from_nx(graph_nx, max_labels=max_labels, title=display_title, height=height)


def build_shortest_path_figure(
    citation_graph: Any,
    path: list[str],
    max_labels: int = 30,
    title: str = "Shortest Citation Path",
    height: int = 700,
) -> go.Figure | None:
    graph_nx = path_to_networkx(citation_graph, path)
    if graph_nx is None:
        return None

    canonical_path = []
    for identifier in path:
        paper = citation_graph.get_paper(identifier)
        if paper is not None:
            canonical_path.append(paper.paper_id)

    return build_plotly_figure_from_nx(
        graph_nx,
        max_labels=max_labels,
        title=title,
        height=height,
        highlighted_path=canonical_path,
    )


# Backward-compatible names. These now return Plotly figures, not matplotlib figures.
def draw_full_graph(citation_graph: Any, max_labels: int = 12, height: int = 850) -> go.Figure:
    return build_plotly_figure(citation_graph, max_labels=max_labels, height=height)


def draw_paper_neighborhood(citation_graph: Any, center_paper_id: str, height: int = 750) -> go.Figure | None:
    return build_neighborhood_figure(citation_graph, center_paper_id=center_paper_id, height=height)


def draw_shortest_path(citation_graph: Any, path: list[str], height: int = 700) -> go.Figure | None:
    return build_shortest_path_figure(citation_graph, path=path, height=height)


def _figure_to_clickable_html(fig: go.Figure, title: str, div_id: str) -> str:
    div = pio.to_html(fig, include_plotlyjs="cdn", full_html=False, div_id=div_id)
    return f"""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>{title}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 0; padding: 0; }}
    .wrap {{ max-width: 1400px; margin: 0 auto; padding: 18px; }}
    .meta {{ color: #444; margin-bottom: 10px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="meta">Hover for metadata. Click a node to open the paper in a new tab.</div>
    {div}
  </div>
  <script>
    const graph = document.getElementById('{div_id}');
    if (graph) {{
      graph.on('plotly_click', function(data) {{
        if (!data || !data.points || !data.points.length) return;
        const url = data.points[0].customdata;
        if (url) window.open(url, '_blank');
      }});
    }}
  </script>
</body>
</html>
"""


def export_interactive_html(
    citation_graph: Any,
    output_filepath: str | Path,
    max_labels: int = 8,
    title: str = "Research Paper Citation Graph",
    height: int = 850,
    seed_id: str | None = None,
) -> Path:
    fig = build_plotly_figure(citation_graph, max_labels=max_labels, title=title, height=height, seed_id=seed_id,)
    html = _figure_to_clickable_html(fig, title=title, div_id="citation-graph")
    output_path = Path(output_filepath)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    return output_path


def export_neighborhood_html(
    citation_graph: Any,
    center_paper_id: str,
    output_filepath: str | Path,
    max_labels: int = 20,
    title: str | None = None,
    height: int = 750,
) -> Path | None:
    fig = build_neighborhood_figure(citation_graph, center_paper_id, max_labels=max_labels, title=title, height=height)
    if fig is None:
        return None
    html_title = title or "Citation Neighborhood"
    html = _figure_to_clickable_html(fig, title=html_title, div_id="citation-neighborhood")
    output_path = Path(output_filepath)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    return output_path


def export_shortest_path_html(
    citation_graph: Any,
    path: list[str],
    output_filepath: str | Path,
    max_labels: int = 30,
    title: str = "Shortest Citation Path",
    height: int = 700,
) -> Path | None:
    fig = build_shortest_path_figure(citation_graph, path, max_labels=max_labels, title=title, height=height)
    if fig is None:
        return None
    html = _figure_to_clickable_html(fig, title=title, div_id="citation-shortest-path")
    output_path = Path(output_filepath)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    return output_path


def streamlit_node_table_data(citation_graph: Any) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for paper_id, paper in citation_graph.nodes.items():
        rows.append(
            {
                "paper_id": paper_id,
                "title": getattr(paper, "title", paper_id),
                "year": getattr(paper, "year", None),
                "citation_count": getattr(paper, "citation_count", None),
                "doi": getattr(paper, "doi", None),
                "url": _paper_url(paper, paper_id),
            }
        )
    rows.sort(key=lambda r: ((r["year"] or 0), (r["citation_count"] or 0)), reverse=True)
    return rows
