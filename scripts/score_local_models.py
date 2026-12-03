"""Capped local smoke score of candidate pilot backbones (throughput, VRAM, JSON compliance). No API spend.

For each model: at most --max-calls (hard cap 8) greedy generations on RegretBench controlled tasks asking for a
JSON belief over the public hypotheses. Reports parse rate, truncation rate, tokens/s, peak VRAM, and the
probability mass the model puts on the true intent (descriptive only; 8 tasks is a smoke test, not evidence).
Skips a model whose snapshot is incomplete or when free GPU memory is below --min-free-mb. Run with a torch env:

    kpes-knowledge-collapse/.venv/Scripts/python.exe scripts/score_local_models.py --models all
"""
import argparse
import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HUB = Path.home() / ".cache" / "huggingface" / "hub"
CANDIDATES = ["microsoft/Phi-4-mini-instruct", "Qwen/Qwen2.5-3B-Instruct", "Qwen/Qwen3-1.7B",
              "HuggingFaceTB/SmolLM3-3B", "HuggingFaceTB/SmolLM2-1.7B-Instruct", "Qwen/Qwen2.5-1.5B-Instruct",
              "tiiuae/Falcon3-3B-Instruct"]
HARD_CAP = 8


def snapshot(name):
    d = HUB / ("models--" + name.replace("/", "--"))
    if not d.exists() or list(d.rglob("*.incomplete")) or not list((d / "snapshots").glob("*/config.json")):
        return None
    return next((d / "snapshots").iterdir())


def prompt(task):
    h = "\n".join(f"{i}: {d}" for i, d in enumerate(task.hypotheses))
    return (f"A user asked: {task.query}\nThe user's intent is one of:\n{h}\n"
            f'Reply with ONLY JSON like {{"belief": [p0, p1, ...]}} giving your probability for each intent (sums to 1).')


def parse(txt, n):
    m = re.search(r"\{.*?\}", txt, re.S)
    try:
        b = json.loads(m.group(0))["belief"]
        return b if len(b) == n and abs(sum(b) - 1) < 0.05 and min(b) >= 0 else None
    except Exception:
        return None


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="all")
    ap.add_argument("--max-calls", type=int, default=HARD_CAP)
    ap.add_argument("--min-free-mb", type=int, default=5000)
    ap.add_argument("--max-new-tokens", type=int, default=256)
    a = ap.parse_args()
    n_calls = min(a.max_calls, HARD_CAP)
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from rclarify.adapters.regretbench import load
    tasks = load(ROOT / "external/RegretBench/data/ProductRecommendation/test")[0][:n_calls]
    out = {}
    for name in (CANDIDATES if a.models == "all" else a.models.split(",")):
        snap = snapshot(name)
        free = torch.cuda.mem_get_info()[0] / 2**20 if torch.cuda.is_available() else 0
        if snap is None or free < a.min_free_mb:
            out[name] = {"skipped": "incomplete download" if snap is None else f"free GPU {free:.0f} MB < {a.min_free_mb}"}
            print(name, out[name]); continue
        tok = AutoTokenizer.from_pretrained(snap)
        model = AutoModelForCausalLM.from_pretrained(snap, torch_dtype=torch.float16, device_map="cuda")
        torch.cuda.reset_peak_memory_stats()
        rows = []
        for task, labels in tasks:
            msgs = [{"role": "user", "content": prompt(task)}]
            ids = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True).to("cuda")
            t0 = time.time()
            g = model.generate(**ids, max_new_tokens=a.max_new_tokens, do_sample=False)
            dt = time.time() - t0
            new = g[0, ids["input_ids"].shape[1]:]
            txt = tok.decode(new, skip_special_tokens=True)
            b = parse(txt, len(task.hypotheses))
            rows.append({"task": task.task_id, "parsed": b is not None, "truncated": len(new) >= a.max_new_tokens,
                         "tok_s": len(new) / dt, "p_true_uniform_ref": 1 / len(task.hypotheses), "belief": b})
        out[name] = {"calls": len(rows), "parse_rate": sum(r["parsed"] for r in rows) / len(rows),
                     "truncation_rate": sum(r["truncated"] for r in rows) / len(rows),
                     "mean_tok_s": sum(r["tok_s"] for r in rows) / len(rows),
                     "peak_vram_mb": torch.cuda.max_memory_allocated() / 2**20, "rows": rows}
        print(name, {k: v for k, v in out[name].items() if k != "rows"})
        del model; torch.cuda.empty_cache()
    dest = ROOT / "experiments" / "model_scoring"; dest.mkdir(parents=True, exist_ok=True)
    (dest / "smoke_2026-12-03.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
