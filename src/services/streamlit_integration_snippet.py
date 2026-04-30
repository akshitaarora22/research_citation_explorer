"""
Drop-in Streamlit integration example.

Usage inside your Streamlit app after you already built `graph`:

from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from src.services.visualization import export_interactive_html, streamlit_node_table_data

st.subheader("Interactive citation graph")
html_path = export_interactive_html(graph, Path("output") / "citation_graph.html")
components.html(html_path.read_text(encoding="utf-8"), height=900, scrolling=True)

st.subheader("Papers in current graph")
df = pd.DataFrame(streamlit_node_table_data(graph))
st.dataframe(df, use_container_width=True)

selected_row = st.selectbox("Open a paper", df.to_dict("records"), format_func=lambda r: f"{r['title']} ({r['year']})")
st.markdown(f"[Open paper]({selected_row['url']})")
"""
