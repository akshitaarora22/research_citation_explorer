# 📚 Research Paper Citation Explorer

An interactive graph-based tool to explore research papers, their citations and relationships using the Semantic Scholar API.

This project builds a **citation graph** where:
- 📄 Nodes = research papers  
- 🔗 Edges = citation relationships (A → B means A cites B)

It enables exploration of research networks through:
- Graph visualization
- Neighborhood analysis
- Shortest citation paths
- Influence ranking

---

## 🚀 Features

### 🔎 Paper Exploration
- View metadata (title, authors, year, citations, DOI, abstract)
- Search papers by title
- Resolve identifiers (DOI, arXiv, Semantic Scholar ID)

### 📊 Graph-Based Insights
- Full citation graph visualization
- Paper neighborhood (local graph)
- Shortest path between papers
- Influential papers (based on in-degree)

### 🌐 Interactive Visualizations
- Plotly-based interactive graphs
- Hover for metadata
- Click nodes to open papers
- Color = publication year
- Size = citation count

---

## 🧠 Example Visualizations

### 📌 Full Citation Graph
![Citation Graph](./assets/citation_graph.png)

---

### 📍 Paper Neighborhood
![Neighborhood Graph](./assets/neighborhood_graph.png)

---

## 🏗️ Project Structure

```
.
├── src/
│   ├── api/                
│   ├── models/             
│   ├── graph/              
│   ├── services/           
│   ├── cli/                
│   └── utils/              
├── tests/                  
├── streamlit_app.py        
├── run.py                  
└── README.md
```

---

## ⚙️ Installation

```bash
git clone https://github.com/YOUR_USERNAME/research-citation-explorer.git
cd research-citation-explorer

pip install -r requirements.txt
```

---

## 🔑 Semantic Scholar API Setup

1. Request an API key:
   https://www.semanticscholar.org/product/api

2. Use it when running:

```bash
--api-key YOUR_API_KEY
```

---

## 💻 Usage

---

# ▶️ CLI Mode

### Run the application

```bash
python run.py \
  --mode live \
  --seed YOUR_SEMANTIC_SCHOLAR_ID \
  --depth 1 \
  --max-nodes 50 \
  --direction both \
  --api-key YOUR_KEY
```
### Live mode — Attention Is All You Need
```bash
python run.py --mode live --seed 204e3073870fae3d05bcbc2f6a8e263d9b72e776 --depth 2 --max-nodes 15 --direction both
```
---

### 📌 What the parameters mean

| Argument | Description                          |
|--------|--------------------------------------|
| `--seed` | Starting paper  (S2 ID)              |
| `--depth` | Graph expansion depth                |
| `--max-nodes` | Limit graph size                     |
| `--direction` | `references`, `citations`, or `both` |

---

### 🧭 CLI Menu

```
1. View paper metadata
2. Visualize citation graph
3. Visualize neighborhood graph
4. List influential papers
5. Show citations/references
6. Find shortest path
7. Search papers
8. Exit
```

---

### 📂 Outputs

Visualizations are saved in:

```
output/
├── citation_graph.html
├── paper_neighborhood.html
└── shortest_path.html
```

They automatically open in your browser.

---

# 🌐 Streamlit Mode (Recommended UI)

### Run the app

```bash
streamlit run streamlit_app.py
```

---

### ✨ Features in Streamlit

- Interactive graph visualization inside browser
- Select paper dynamically
- Filter / explore graph
- Rich UI for demonstration

---

### 🧠 Workflow

1. Enter seed paper
2. Build graph
3. Explore:
   - full graph
   - neighborhood
   - shortest path
   - rankings

---

## 🧠 How It Works

### Graph Construction

1. Start from seed paper
2. Fetch:
   - references (older papers)
   - citations (newer papers)
3. Expand using BFS

---

### Graph Representation

- Directed graph
- Edge: `A → B` means A cites B

---

### Visualization Encoding

| Feature | Meaning |
|--------|--------|
| Node size | Citation count |
| Node color | Publication year |
| Y-axis | Time (older → top, newer → bottom) |
| Edge | Citation relationship |

---

## 🧪 Testing

Run all tests:

```bash
pytest
```

---

## 🧩 Key Design Concepts

- Graph-based knowledge representation
- Object-oriented design (Paper, Author)
- API integration with caching
- Interactive visualization (Plotly)
- Multi-modal interaction (CLI + Web UI)

---

## 🚀 Future Improvements

- Dynamic graph expansion in CLI
- Better clustering (communities)
- Semantic similarity edges
- LLM-based paper summaries
- Recommendation system

---

## 🙌 Acknowledgements

- Semantic Scholar API
- NetworkX
- Plotly
- Streamlit

---

## 📬 Contact

Akshita Arora  
University of Michigan  

