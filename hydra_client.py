
"""
Thin, opinionated wrapper around the HydraDB SDK.

HydraDB splits data into two corpora:
  - "knowledge": documents (facts about the company/world) — durable, shared.
  - "memory":    agent memories (things the agent itself learned/decided) —
                 written back by the agent as it works.

This module hides the multipart-upload / JSON-string plumbing the raw SDK
needs and exposes simple python functions the agent's tools call directly.
"""
import io
import json
import time

from hydra_db import HydraDB

import config

_client = None


def get_client() -> HydraDB:
    global _client
    if _client is None:
        config.require_keys()
        _client = HydraDB(token=config.HYDRA_DB_API_KEY)
    return _client


def ensure_database(poll_seconds: float = 2.0, timeout_seconds: float = 120.0) -> None:
    """
    Create the project's HydraDB database if it doesn't exist yet, and block
    until infra provisioning is done. Safe to call every run — creation is
    idempotent-ish (a ConflictError just means it already exists).
    """
    client = get_client()
    existing = client.databases.list()
    db_names = getattr(existing.data, "databases", None) or getattr(existing.data, "tenant_ids", []) or []
    if config.HYDRA_DATABASE not in db_names:
        print(f"[hydra] creating database '{config.HYDRA_DATABASE}' ...")
        client.databases.create(
            database=config.HYDRA_DATABASE,
            embeddings_dimension=config.EMBEDDINGS_DIMENSION,
        )

    # Poll until provisioned so the first ingest call doesn't race infra setup.
    waited = 0.0
    while waited < timeout_seconds:
        status = client.databases.status(database=config.HYDRA_DATABASE)
        state = getattr(status.data, "status", None) or getattr(status.data, "state", None)
        if state and str(state).lower() in ("ready", "active", "provisioned", "ok"):
            print(f"[hydra] database ready (status={state})")
            return
        time.sleep(poll_seconds)
        waited += poll_seconds
    print("[hydra] warning: proceeding without confirmed 'ready' status (timeout)")


def ingest_document(text: str, title: str, collection: str, source_id: str = None,
                     extra_metadata: dict = None) -> str:
    """
    Ingest one piece of knowledge (an employee record, a Slack thread, an
    issue, etc.) as a HydraDB "knowledge" source. HydraDB wants a file
    upload, so we wrap the text as an in-memory text file.
    """
    client = get_client()
    filename = f"{source_id or title}.txt".replace(" ", "_")
    file_obj = io.BytesIO(text.encode("utf-8"))
    file_obj.name = filename

    # The document_metadata array items only accept a fixed set of top-level
    # keys (id, additional_metadata, source_id, etc.) — free-form fields must
    # be nested under "additional_metadata", not spread at the top level.
    additional = {"title": title}
    if extra_metadata:
        additional.update(extra_metadata)

    doc_meta_entry = {"additional_metadata": additional}
    if source_id:
        doc_meta_entry["id"] = source_id

    resp = client.context.ingest(
        database=config.HYDRA_DATABASE,
        documents=file_obj,
        collection=collection,
        type="knowledge",
        document_metadata=json.dumps([doc_meta_entry]),
        upsert="true",
    )
    return str(resp.data)


def ingest_memory(text: str, metadata: dict = None) -> str:
    """
    Write something the AGENT learned/decided back into HydraDB as a memory.
    This is what makes the system agentic rather than static RAG: the agent
    can persist new context for its future self.
    """
    client = get_client()
    item = {"text": text}
    if metadata:
        item["metadata"] = metadata
    resp = client.context.ingest(
        database=config.HYDRA_DATABASE,
        memories=json.dumps([item]),
        type="memory",
    )
    return str(resp.data)


def _extract_triplets(data) -> list:
    """
    Parse the raw graph_context (a pydantic object with chunk_relations,
    among other fields) into flat, readable relationship triplets. The raw
    shape is deeply nested (SearchScoredPathResponse -> triplets ->
    SearchPathTriplet -> relation/source/target dicts) — this flattens it
    to what's actually useful: who's connected to whom, and how.
    """
    graph_ctx = getattr(data, "graph_context", None)
    if not graph_ctx:
        return []
    chunk_relations = getattr(graph_ctx, "chunk_relations", None) or []
    out = []
    for path in chunk_relations:
        for t in getattr(path, "triplets", None) or []:
            rel = getattr(t, "relation", {}) or {}
            src = getattr(t, "source", {}) or {}
            tgt = getattr(t, "target", {}) or {}
            out.append({
                "source_name": src.get("name"),
                "source_type": src.get("type"),
                "target_name": tgt.get("name"),
                "target_type": tgt.get("type"),
                "predicate": rel.get("canonical_predicate") or rel.get("raw_predicate"),
                "context": getattr(path, "combined_context", None),
                "score": getattr(path, "relevancy_score", None),
            })
    return out


def search(query: str, type: str = "all", collection: str = None,
           max_results: int = 8, graph_context: bool = True,
           metadata_filters: dict = None) -> dict:
    """
    The core retrieval call. type: "knowledge" | "memory" | "all".
    Returns a plain dict (chunks + graph context) that's easy to hand to
    Gemini as a tool result.
    """
    client = get_client()
    kwargs = dict(
        query=query,
        database=config.HYDRA_DATABASE,
        type=type,
        query_by="hybrid",
        mode="auto",
        max_results=max_results,
        graph_context=graph_context,
    )
    if collection:
        kwargs["collection"] = collection
    if metadata_filters:
        kwargs["metadata_filters"] = metadata_filters

    result = client.query(**kwargs)
    data = result.data

    chunks = []
    for c in getattr(data, "chunks", []) or []:
        chunks.append({
            "text": getattr(c, "text", None) or getattr(c, "content", None) or str(c),
            "source_id": getattr(c, "source_id", None),
            "title": getattr(c, "title", None),
            "score": getattr(c, "score", None),
        })

    relations = _extract_triplets(data)

    return {"chunks": chunks, "relations": relations, "raw": str(data)}


def list_sources(collection: str = None, type: str = "knowledge", page_size: int = 50) -> list:
    """
    List sources (type="knowledge") or memories (type="memory"). HydraDB
    returns these under different field names depending on type:
    resp.data.sources for knowledge, resp.data.user_memories for memory.
    """
    client = get_client()
    kwargs = dict(database=config.HYDRA_DATABASE, type=type, page=1, page_size=page_size)
    if collection:
        kwargs["collection"] = collection
    resp = client.context.list(**kwargs)
    if type == "memory":
        items = getattr(resp.data, "user_memories", None) or []
    else:
        items = getattr(resp.data, "sources", None) or []
    return [str(s) for s in items]


def search_all_collections(query: str, max_results_per_collection: int = 4) -> dict:
    """
    Deterministic fan-out search: hits every knowledge collection PLUS memory
    with the same query and merges results, instead of relying on a single
    hybrid search call (which tends to surface only the single most-similar
    chunk — often just one memory — and starve out everything else). Use
    this for "summarize/tell me everything about X" style questions where
    comprehensive coverage matters more than top-1 precision.
    """
    merged = {"chunks": [], "relations": [], "by_collection": {}}
    for label, collection in config.COLLECTIONS.items():
        result = search(
            query=query, type="knowledge", collection=collection,
            max_results=max_results_per_collection,
        )
        if result["chunks"]:
            merged["by_collection"][label] = result["chunks"]
            merged["chunks"].extend(result["chunks"])
            merged["relations"].extend(result["relations"])

    memory_result = search(query=query, type="memory", max_results=max_results_per_collection)
    if memory_result["chunks"]:
        merged["by_collection"]["memory"] = memory_result["chunks"]
        merged["chunks"].extend(memory_result["chunks"])

    return merged


def list_memories(page_size: int = 50) -> list:
    """
    List memories as plain dicts (unlike list_sources, which stringifies
    everything for generic display). Use this when you need to actually
    work with the fields — e.g. pull out memory_id to fetch full text.
    """
    client = get_client()
    resp = client.context.list(database=config.HYDRA_DATABASE, type="memory", page=1, page_size=page_size)
    return getattr(resp.data, "user_memories", None) or []


def get_memory_text(memory_id: str) -> str:
    """
    Fetch the full text of one specific memory by ID. `context.list` only
    returns metadata (id, timestamp, tags) — the actual stored text has to
    be pulled via a query scoped with `ids`, which does a hard id-match
    pre-filter rather than a similarity search.
    """
    client = get_client()
    result = client.query(
        query=memory_id,          # ignored for ranking since `ids` pre-filters exactly
        database=config.HYDRA_DATABASE,
        type="memory",
        ids=[memory_id],
        max_results=1,
        graph_context=False,
    )
    chunks = getattr(result.data, "chunks", []) or []
    if not chunks:
        return "(no text found)"
    c = chunks[0]
    return getattr(c, "text", None) or getattr(c, "content", None) or str(c)