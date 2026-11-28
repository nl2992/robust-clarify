"""Fetch public datasets into data/raw/<name>/ via the Hugging Face Hub.

Usage: python -I scripts/fetch_data.py askbench orclarify
ClarifyBench data ships inside external/ClarifyBench/ClarifyBench/ (A, E, I splits).
CAmbigNQ: source not yet confirmed (see notes/literature.md).
"""
import sys
from pathlib import Path

from huggingface_hub import snapshot_download

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "askbench": "jialeuuz/askbench_bench",
    "orclarify": "AIOR-Research/OR-Clarify",
}

for name in sys.argv[1:] or SOURCES:
    dest = ROOT / "data" / "raw" / name
    print(f"-> {SOURCES[name]} into {dest}")
    snapshot_download(repo_id=SOURCES[name], repo_type="dataset", local_dir=dest)
