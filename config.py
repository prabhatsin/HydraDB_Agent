"""
Central configuration for the HydraDB AI Memory & Knowledge Agent.
Loads secrets/settings from .env — nothing else in the project should
read os.environ directly, so we only have one place to change things.
"""
import os
from dotenv import load_dotenv

load_dotenv()

HYDRA_DB_API_KEY = os.environ.get("HYDRA_DB_API_KEY", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

# HydraDB "database" == an isolated tenant. One per project/company.
HYDRA_DATABASE = os.environ.get("HYDRA_DATABASE", "hackathon-eng-assistant")

# Collections (sub-tenants) used to namespace the different data sources
# we ingest, so we can scope/weight retrieval per source type if needed.
COLLECTIONS = {
    "employees": "employees",
    "projects": "projects",
    "issues": "github_issues",
    "slack": "slack",
    "docs": "documentation",
    "customers": "customers",
}

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

EMBEDDINGS_DIMENSION = 1536


def require_keys():
    missing = []
    if not HYDRA_DB_API_KEY:
        missing.append("HYDRA_DB_API_KEY")
    if not GEMINI_API_KEY:
        missing.append("GEMINI_API_KEY")
    if missing:
        raise RuntimeError(
            f"Missing required env vars: {', '.join(missing)}. "
            f"Copy .env.example to .env and fill them in."
        )
