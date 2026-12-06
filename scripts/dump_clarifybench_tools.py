"""Dump the tool names each upstream plugin exposes (runs upstream plugin code; no LLM, no network).

    python scripts/dump_clarifybench_tools.py
Run with the repo venv; writes data/processed/clarifybench_tools.json.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "external" / "ClarifyBench"
API_TO_PLUGIN = {"GorillaFileSystem": "gfs", "TravelAPI": "travel", "TradingBot": "trading",
                 "VehicleControlAPI": "vehicle", "DocumentPlugin": "document"}

if __name__ == "__main__":
    os.chdir(UP)
    sys.path.insert(0, str(UP))
    from core.plugin_manager import PluginManager
    out = {}
    for api, name in API_TO_PLUGIN.items():
        pm = PluginManager(plugin_config_dir="config/plugins")
        loaded = pm.load_plugin(name)
        registered = list(pm.plugins)
        plug = pm.plugins[registered[0]] if registered else None
        out[api] = {"main_py_name": name, "registered_as": registered[0] if registered else None,
                    "get_plugin_by_main_py_name": pm.get_plugin(name) is not None, "loaded": bool(loaded),
                    "tools": sorted(t["name"] for t in plug.get_tools()) if plug else []}
    dest = ROOT / "data" / "processed" / "clarifybench_tools.json"
    dest.write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
    print({k: (len(v["tools"]), v["registered_as"], v["get_plugin_by_main_py_name"]) for k, v in out.items()})
