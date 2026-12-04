"""Run the LLM forecaster on the human reply pack (all intents of the pack tasks, question 0, m samples) and compare with human replies.
Local model only, hard cap. Writes experiments/llm_dev/pack_forecast_<model>.json and the call ledger.
  ..\linguarisk\.venv\Scripts\python.exe scripts\run_pack_forecast.py --model Qwen/Qwen2.5-1.5B-Instruct --m 5 --max-calls 500
"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "src"))
from rclarify.adapters.regretbench import load  # noqa: E402
from rclarify.llm_forecast import BudgetExceeded, CallLedger, forecast_question  # noqa: E402
from run_dev_forecast import HFBackend  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True); ap.add_argument("--m", type=int, default=5)
    ap.add_argument("--max-calls", type=int, required=True); ap.add_argument("--min-free-mb", type=int, default=5000)
    a = ap.parse_args()
    import torch
    free = torch.cuda.mem_get_info()[0] / 2**20
    if free < a.min_free_mb: raise SystemExit(f"free GPU {free:.0f} MB < {a.min_free_mb}")
    key = json.loads((ROOT / "experiments/human_reply_pack/key.json").read_text(encoding="utf-8"))
    by_task = {}
    for iid, k in key.items(): by_task.setdefault(k["task"], {})[k["theta"]] = iid
    tasks = {t.task_id: t for t, _ in load(ROOT / "external/RegretBench/data/ProductRecommendation/test")[0]}
    need = sum(len(v) for v in by_task.values()) * a.m
    if need > a.max_calls: raise SystemExit(f"need {need} calls > cap {a.max_calls}")
    be = HFBackend(a.model); led = CallLedger(a.max_calls, "dev", "human_pack"); out = {}; t0 = time.time()
    try:
        for tid, thetas in by_task.items():
            f = forecast_question(tasks[tid], 0, be, led, m=a.m)
            for th, iid in thetas.items():
                out[iid] = {"K": f.K[th].tolist(), "samples": f.samples[th], "mode": int(np.argmax(f.K[th][:-1])), "null": float(f.K[th][-1])}
    except BudgetExceeded as e:
        print("STOPPED AT CAP:", e)
    tag = a.model.split("/")[-1]; d = ROOT / "experiments/llm_dev"; d.mkdir(parents=True, exist_ok=True)
    led.dump(d / f"pack_ledger_{tag}.jsonl")
    (d / f"pack_forecast_{tag}.json").write_text(json.dumps({"model": a.model, "calls": led.used, "cap": a.max_calls, "wall_sec": round(time.time() - t0, 1), "items": out}), encoding="utf-8")
    print("done", led.used, "calls", round(time.time() - t0), "s;", len(out), "items")
