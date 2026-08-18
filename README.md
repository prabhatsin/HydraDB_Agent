# HydraDB AI Engineering Assistant

An AI agent that uses **HydraDB** as its persistent memory / knowledge
layer, built with **Gemini** function calling. Goes beyond static RAG:
the agent *decides* when to query HydraDB, cross-references multiple
sources, and *writes new conclusions back into memory* for next time.

## How it satisfies the brief

| Requirement | Where |
|---|---|
| Ingest into HydraDB | `setup_hydra.py` -> `hydra_client.ingest_document` / `ingest_memory` |
| Retrieve relevant info | `hydra_client.search` (hybrid vector + full-text + knowledge-graph) |
| Decide when to query memory | Gemini tool-calling — the model chooses to call a tool, not the app |
| Reason over retrieved info | `agent/gemini_agent.py`'s multi-hop tool loop |
| Store useful info back | `store_memory` tool -> HydraDB `type="memory"` corpus |

HydraDB is a genuine **tool** the agent can invoke mid-reasoning, not a
retrieval step hardcoded before the LLM call.

## Setup

```bash
cd hydra-agent
pip install -r requirements.txt
cp .env.example .env
# edit .env: HYDRA_DB_API_KEY=..., GEMINI_API_KEY=...
# (NEATLOGS_API_KEY is optional — leave blank to skip tracing entirely)

# 1. Provision the HydraDB database + ingest the seed dataset
python setup_hydra.py

# 2. Chat with the agent
python cli.py
```

## Demo questions

- "Who worked on the payment service last month?"
- "Why was issue #421 created?"
- "Which customers were affected by the last deployment?"
- "Find previous discussions about database scaling."
- "Summarize everything we know about payment-service."

Ask two related questions back to back — the second time, watch for the
agent hitting `type="memory"` first because it stored its own conclusion
after the first answer.

## Utility scripts (beyond the core chat)

- `python inspect_hydra.py` — prints everything currently stored in
  HydraDB, grouped by collection, plus full memory text (not just
  metadata). Useful for verifying ingestion actually worked and seeing
  exactly what the agent has chosen to remember.
- `python visualize_graph.py "<query>" [--collection X] [--type knowledge|memory|all]`
  — opens an interactive, draggable HTML graph (via vis.js) of the real
  relationship triplets HydraDB returns for a query — entities, typed
  nodes (PERSON/ORGANIZATION/EVENT/...), and labeled predicate edges.
  Requires internet (loads vis.js from a CDN).

## Project layout