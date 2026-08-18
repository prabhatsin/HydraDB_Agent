"""
Run this once (or whenever data/ changes) to provision the HydraDB database
and ingest the demo company's knowledge: employees, projects, GitHub issues,
Slack threads, docs, and customers.

    python setup_hydra.py
"""
import json
from pathlib import Path

import config
import hydra_client as hydra

DATA_DIR = Path(__file__).parent / "data"


def _load_json(name: str) -> list:
    with open(DATA_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def ingest_employees():
    for e in _load_json("employees.json"):
        text = (
            f"Employee: {e['name']}\nRole: {e['role']}\nTeam: {e['team']}\n"
            f"Manager: {e.get('manager') or 'None'}\nStart date: {e['start_date']}\n\n"
            f"{e['bio']}"
        )
        hydra.ingest_document(
            text=text,
            title=e["name"],
            collection=config.COLLECTIONS["employees"],
            source_id=e["id"],
            extra_metadata={"record_type": "employee", "team": e["team"]},
        )
    print(f"[setup] ingested {len(_load_json('employees.json'))} employees")


def ingest_projects():
    projects = _load_json("projects.json")
    for p in projects:
        text = (
            f"Project: {p['name']}\nStatus: {p['status']}\nOwner: {p['owner']}\n"
            f"Contributors: {', '.join(p['contributors'])}\n"
            f"Last deploy: {p.get('last_deploy_date') or 'N/A'}\n\n{p['description']}"
        )
        hydra.ingest_document(
            text=text,
            title=p["name"],
            collection=config.COLLECTIONS["projects"],
            source_id=p["id"],
            extra_metadata={"record_type": "project", "status": p["status"]},
        )
    print(f"[setup] ingested {len(projects)} projects")


def ingest_issues():
    issues = _load_json("github_issues.json")
    for i in issues:
        text = (
            f"GitHub Issue #{i['number']}: {i['title']}\n"
            f"Author: {i['author']} | Assignee: {i['assignee']} | Status: {i['status']}\n"
            f"Labels: {', '.join(i['labels'])}\nCreated: {i['created_date']}\n\n{i['body']}"
        )
        hydra.ingest_document(
            text=text,
            title=f"Issue #{i['number']}: {i['title']}",
            collection=config.COLLECTIONS["issues"],
            source_id=i["id"],
            extra_metadata={"record_type": "github_issue", "status": i["status"]},
        )
    print(f"[setup] ingested {len(issues)} GitHub issues")


def ingest_slack():
    threads = _load_json("slack_messages.json")
    for t in threads:
        text = f"Slack thread in {t['channel']} on {t['date']}\n\n{t['text']}"
        hydra.ingest_document(
            text=text,
            title=f"{t['channel']} — {t['date']}",
            collection=config.COLLECTIONS["slack"],
            source_id=t["id"],
            extra_metadata={"record_type": "slack", "channel": t["channel"]},
        )
    print(f"[setup] ingested {len(threads)} Slack threads")


def ingest_docs():
    doc_path = DATA_DIR / "documentation.md"
    text = doc_path.read_text(encoding="utf-8")
    hydra.ingest_document(
        text=text,
        title="payment-service Engineering Documentation",
        collection=config.COLLECTIONS["docs"],
        source_id="doc_payment_service",
        extra_metadata={"record_type": "documentation"},
    )
    print("[setup] ingested documentation.md")


def ingest_customers():
    customers = _load_json("customers.json")
    for c in customers:
        text = f"Customer: {c['name']}\nPlan: {c['plan']}\n\n{c['notes']}"
        hydra.ingest_document(
            text=text,
            title=c["name"],
            collection=config.COLLECTIONS["customers"],
            source_id=c["id"],
            extra_metadata={"record_type": "customer", "plan": c["plan"]},
        )
    print(f"[setup] ingested {len(customers)} customers")


def main():
    config.require_keys()
    print(f"[setup] provisioning database '{config.HYDRA_DATABASE}' ...")
    hydra.ensure_database()

    ingest_employees()
    ingest_projects()
    ingest_issues()
    ingest_slack()
    ingest_docs()
    ingest_customers()

    print("[setup] done. HydraDB is seeded and ready for the agent.")


if __name__ == "__main__":
    main()
