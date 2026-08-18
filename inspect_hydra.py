"""
Inspect what's actually stored in HydraDB right now — grouped by collection,
plus everything in the memory corpus (including anything the agent wrote
back during your chat sessions).

    python inspect_hydra.py
"""
import config
import hydra_client as hydra


def main():
    config.require_keys()
    print(f"Database: {config.HYDRA_DATABASE}\n")

    print("=" * 60)
    print("KNOWLEDGE (documents you ingested via setup_hydra.py)")
    print("=" * 60)
    for label, collection in config.COLLECTIONS.items():
        sources = hydra.list_sources(collection=collection, type="knowledge")
        print(f"\n[{label}] ({collection}) — {len(sources)} source(s)")
        for s in sources:
            print(f"  - {s}")

    print("\n" + "=" * 60)
    print("MEMORY (things the agent itself wrote back with store_memory)")
    print("=" * 60)
    memories = hydra.list_memories()
    print(f"\n{len(memories)} memory entrie(s)\n")
    for m in memories:
        mem_id = m.get("memory_id")
        tags = m.get("metadata", {}).get("tags", "")
        timestamp = m.get("timestamp", "")
        text = hydra.get_memory_text(mem_id) if mem_id else "(no id)"
        print(f"  [{timestamp}] tags: {tags}")
        print(f"  {text}\n")


if __name__ == "__main__":
    main()