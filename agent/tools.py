"""
The tools Gemini can call. Each plain python function here becomes a
function-calling tool (google-genai builds the schema from the type hints
+ docstring). This is the piece that makes HydraDB an *active* part of the
agent's reasoning loop instead of a passive lookup the app does for it.
"""
from typing import Optional

import hydra_client as hydra


def search_hydra(query: str, type: str = "all", collection: Optional[str] = None,
                  max_results: int = 8) -> dict:
    """Search the company's HydraDB knowledge base and/or agent memory.

    Use this whenever you need company-specific facts: people, projects,
    GitHub issues, Slack discussions, documentation, or customers. It runs
    a hybrid (vector + full-text) search enriched with knowledge-graph
    context, so results include how entities relate to each other, not
    just text that merely looks similar.

    Args:
        query: Natural language search query, e.g. "who worked on the
            payment service last month" or "why was issue 421 created".
        type: Which corpus to search — "knowledge" (documents: employees,
            projects, issues, slack, docs, customers), "memory" (things
            previously stored with store_memory), or "all" (both, default).
        collection: Optional — restrict to one collection: "employees",
            "projects", "github_issues", "slack", "documentation",
            "customers". Leave empty to search everything.
        max_results: Max number of results to return (default 8).

    Returns:
        A dict with "chunks" (list of {text, source_id, title, score}) and
        "relations" (knowledge-graph relations connecting the results).
    """
    return hydra.search(
        query=query, type=type, collection=collection, max_results=max_results,
    )


def store_memory(text: str, tags: Optional[str] = None) -> str:
    """Persist a useful conclusion or fact into HydraDB agent memory.

    Call this after you've synthesized an answer across multiple sources
    (not for trivial single-fact lookups) so future questions can be
    answered instantly from memory instead of re-deriving the answer.

    Args:
        text: A concise, self-contained statement of what you learned or
            concluded, written so it makes sense out of context later
            (include names, dates, issue numbers — don't say "this issue",
            say "issue #421").
        tags: Optional comma-separated tags, e.g. "payments,incident".

    Returns:
        Confirmation string from HydraDB.
    """
    metadata = {"tags": tags} if tags else None
    return hydra.ingest_memory(text=text, metadata=metadata)


def list_recent_sources(collection: Optional[str] = None, type: str = "knowledge") -> list:
    """List known sources/memories in HydraDB, optionally scoped to one collection.

    Useful when you need an overview of what exists (e.g. "what projects do
    we track?") rather than a targeted search.

    Args:
        collection: Optional collection name to scope the listing to.
        type: "knowledge" or "memory".

    Returns:
        List of source summaries.
    """
    return hydra.list_sources(collection=collection, type=type)


ALL_TOOLS = [search_hydra, store_memory, list_recent_sources]








#! Learning 
# Why such big docstrings , ?? 

'''

This is the key idea of the whole file: you write a normal Python function, and the google-genai 
SDK automatically converts its signature (parameter names, types, defaults) and its docstring 
(the description) into a JSON schema that Gemini can read. You never manually write "here's 
a tool called X that takes Y" — the SDK inspects your function and builds that for you. 
That's why the docstrings here are so detailed — Gemini literally reads them to decide when and 
how to call each function.

'''
