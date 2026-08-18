"""
Render HydraDB's actual knowledge-graph relations for a query as an
interactive, explorable graph (drag nodes, hover for context) in your
browser. This is the real thing — not a mockup — built from the same
triplets hydra_client.search() returns to the agent.

    python visualize_graph.py "why was issue 421 created"
    python visualize_graph.py "database scaling" --collection projects
    python visualize_graph.py "payment-service" --type all
"""
import argparse
import json
import webbrowser
from pathlib import Path

import config
import hydra_client as hydra

OUTPUT_PATH = Path(__file__).parent / "graph_output.html"

HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>HydraDB relationship graph</title>
<script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
<style>
  body {{ font-family: -apple-system, sans-serif; margin: 0; }}
  #header {{ padding: 14px 20px; background: #1e1e2e; color: #fff; }}
  #header h2 {{ margin: 0 0 4px; font-size: 16px; }}
  #header p {{ margin: 0; font-size: 13px; color: #aaa; }}
  #graph {{ width: 100%; height: 88vh; border-top: 1px solid #ddd; }}
</style>
</head>
<body>
<div id="header">
  <h2>HydraDB relationship graph</h2>
  <p>Query: "{query}" &mdash; {n_edges} relations across {n_nodes} entities. Drag nodes, hover an edge for full context.</p>
</div>
<div id="graph"></div>
<script>
  const nodes = new vis.DataSet({nodes_json});
  const edges = new vis.DataSet({edges_json});
  const container = document.getElementById('graph');
  const data = {{ nodes: nodes, edges: edges }};
  const options = {{
    nodes: {{ shape: 'box', margin: 10, font: {{ size: 14 }} }},
    edges: {{ arrows: 'to', font: {{ size: 11, align: 'top' }}, smooth: {{ type: 'dynamic' }} }},
    physics: {{ stabilization: true, barnesHut: {{ gravitationalConstant: -8000, springLength: 150 }} }},
    groups: {{
      PERSON:       {{ color: {{ background: '#CECBF6', border: '#534AB7' }} }},
      EMPLOYEE:     {{ color: {{ background: '#CECBF6', border: '#534AB7' }} }},
      ORGANIZATION: {{ color: {{ background: '#F4C0D1', border: '#993556' }} }},
      EVENT:        {{ color: {{ background: '#F5C4B3', border: '#993C1D' }} }},
      PROJECT:      {{ color: {{ background: '#9FE1CB', border: '#0F6E56' }} }},
      PRODUCT:      {{ color: {{ background: '#9FE1CB', border: '#0F6E56' }} }},
      ERROR_CODE:   {{ color: {{ background: '#F0997B', border: '#712B13' }} }},
      OTHER:        {{ color: {{ background: '#D3D1C7', border: '#5F5E5A' }} }}
    }}
  }};
  new vis.Network(container, data, options);
</script>
</body>
</html>
"""


def build_graph(query: str, collection: str = None, type_: str = "knowledge"):
    result = hydra.search(query=query, type=type_, collection=collection, max_results=10)
    triplets = result["relations"]

    nodes = {}
    edges = []

    def add_node(name, type_label):
        if not name:
            return None
        key = name.strip().lower()
        if key not in nodes:
            nodes[key] = {
                "id": key,
                "label": name,
                "group": (type_label or "OTHER").upper(),
            }
        return key

    for t in triplets:
        src_id = add_node(t.get("source_name"), t.get("source_type"))
        tgt_id = add_node(t.get("target_name"), t.get("target_type"))
        if src_id and tgt_id:
            edges.append({
                "from": src_id,
                "to": tgt_id,
                "label": t.get("predicate") or "",
                "title": t.get("context") or "",
            })

    return list(nodes.values()), edges, triplets


def main():
    parser = argparse.ArgumentParser(description="Visualize HydraDB's real relationship graph for a query.")
    parser.add_argument("query", help="Search query, e.g. 'why was issue 421 created'")
    parser.add_argument("--collection", default=None, help="Optional collection to scope to")
    parser.add_argument("--type", default="knowledge", choices=["knowledge", "memory", "all"])
    args = parser.parse_args()

    config.require_keys()
    nodes, edges, triplets = build_graph(args.query, collection=args.collection, type_=args.type)

    if not triplets:
        print("No relations found for this query — try a broader query, drop --collection, or use --type all.")
        return

    html = HTML_TEMPLATE.format(
        query=args.query,
        n_edges=len(edges),
        n_nodes=len(nodes),
        nodes_json=json.dumps(nodes),
        edges_json=json.dumps(edges),
    )
    OUTPUT_PATH.write_text(html, encoding="utf-8")
    print(f"Wrote {len(nodes)} nodes / {len(edges)} edges to {OUTPUT_PATH}")

    try:
        webbrowser.open(f"file://{OUTPUT_PATH.resolve()}")
    except Exception:
        print(f"Couldn't auto-open a browser — open this file manually: {OUTPUT_PATH.resolve()}")


if __name__ == "__main__":
    main()


