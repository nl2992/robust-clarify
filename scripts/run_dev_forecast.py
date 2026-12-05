"""Capped LOCAL dev run of the LLM reply-channel forecaster (pilot v5, role=dev). No API spend.
Dev families only (hash bucket 0). Descriptive output: parse rate, forecast accuracy (mass on the evaluator-side truthful value), s_hat.
Writes the call ledger (jsonl) and a summary json. Run with a torch env:
  PYTHONPATH=src ../linguarisk/.venv/Scripts/python.exe scripts/run_dev_forecast.py --model Qwen/Qwen2.5-1.5B-Instruct --tasks 3 --m 5 --max-calls 60
"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "src"))
from precheck_round2 import family_bucket  # noqa: E402
from rclarify.adapters.regretbench import load  # noqa: E402
from rclarify.llm_forecast import BudgetExceeded, CallLedger, forecast_question  # noqa: E402
from score_local_models import snapshot  # noqa: E402


class HFBackend:
    def __init__(self, name, max_new_tokens=48, temperature=0.7):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        snap = snapshot(name)
        if snap is None:
            raise SystemExit(f"{name}: incomplete download")
        self.name, self.torch, self.mnt, self.temp = name, torch, max_new_tokens, temperature
        self.tok = AutoTokenizer.from_pretrained(snap)
        self.model = AutoModelForCausalLM.from_pretrained(snap, torch_dtype=torch.float16, device_map="cuda")

    def generate(self, prompt, seed):
        torch = self.torch; torch.manual_seed(seed)
        ids = self.tok.apply_chat_template([{"role": "user", "content": prompt}], add_generation_prompt=True, return_tensors="pt", return_dict=True).to("cuda")
        g = self.model.generate(**ids, max_new_tokens=self.mnt, do_sample=True, temperature=self.temp, top_p=0.95)
        return self.tok.decode(g[0, ids["input_ids"].shape[1]:], skip_special_tokens=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True); ap.add_argument("--tasks", type=int, default=3)
    ap.add_argument("--m", type=int, default=5); ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--min-free-mb", type=int, default=5000)
    a = ap.parse_args()
    import torch
    free = torch.cuda.mem_get_info()[0] / 2**20
    if free < a.min_free_mb:
        raise SystemExit(f"free GPU {free:.0f} MB < {a.min_free_mb}")
    tasks = [(t, l) for t, l in load(ROOT / "external/RegretBench/data/ProductRecommendation/test")[0] if family_bucket(t.family_id) == 0][:a.tasks]
    be = HFBackend(a.model); led = CallLedger(a.max_calls, "dev", "dev"); rows = []; t0 = time.time()
    try:
        for t, labels in tasks:
            f = forecast_question(t, 0, be, led, m=a.m)
            acc = float(np.mean([f.K[th, labels[0][th]] for th in range(len(t.hypotheses))]))
            rows.append({"task": t.task_id, "n_theta": len(t.hypotheses), "forecast_acc": acc, "null_mass": float(f.K[:, -1].mean()), "s_hat": f.s_hat})
    except BudgetExceeded as e:
        print("STOPPED AT CAP:", e)
    tag = a.model.split("/")[-1]; out = ROOT / "experiments/llm_dev"; out.mkdir(parents=True, exist_ok=True)
    led.dump(out / f"ledger_{tag}.jsonl")
    summ = {"model": a.model, "calls": led.used, "cap": a.max_calls, "parse_rate": float(np.mean([r["parsed"] for r in led.rows])) if led.rows else None,
            "tasks_done": len(rows), "rows": rows, "wall_sec": round(time.time() - t0, 1)}
    (out / f"summary_{tag}.json").write_text(json.dumps(summ, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in summ.items() if k != "rows"}), *rows, sep="\n")
