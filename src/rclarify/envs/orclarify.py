"""OR-Clarify adapter (AIOR-Research/OR-Clarify, CC BY-NC 4.0; data in data/raw/orclarify/).

Each case is an incomplete optimisation brief (`public_brief`) with 1-5 withheld requirements
(`hidden_slots`, severity P0/P1/P2). The hidden slots are the user's intent. The agent sees
only the brief and the dialogue; it asks questions or declares it is ready to model.

User simulator (fact-bounded, as in the benchmark): a cheap LLM *router* maps each question
to the hidden slots it targets, using each slot's `semantic_hit_rule` (one call per
question). The reply is then built from the slots' `simulator_answer` texts, so no
free-form generation is needed for truthful replies. Our reply channel sits in between:
  * prob 1 - s       canned non-answer (NULL); no slot is resolved;
  * prob s * eta     a confident WRONG value for the targeted slot (LLM, one call); the slot
                     is marked corrupted (a silent wrong assumption downstream);
  * terse            only the first targeted slot is answered;
  * otherwise        the true `simulator_answer`(s).
The draw is persistent per case (seeded by case_id), as in clarifybench.py.

Scoring needs no judge beyond the router:
  * asked     a question hit the slot (the benchmark's recovery criterion);
  * resolved  the slot was asked AND truthfully answered;
  * corrupted the slot was answered with a wrong value.
Decision cost = sum over slots not resolved of SEVERITY_LOSS[severity] + c * questions.
OR-Clarify has no solver ground truth (no optimal objective per case), so plan regret is
not available; slot recovery weighted by severity is the outcome measure.
"""
from __future__ import annotations

import json
import random
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from .clarifybench import NULL_REPLIES, ReplyChannelConfig
from .ravoi_agent import is_non_answer
from .baseline_agents import PERSONA_NOTE

DATA = Path(__file__).resolve().parents[3] / "data" / "raw" / "orclarify" / "data" / "or_clarify.jsonl"
SEVERITY_LOSS = {"P0": 10.0, "P1": 5.0, "P2": 2.0}
NO_INFO_REPLY = "I don't have anything to add on that beyond what is in the brief."


def load_cases(path: Path = DATA) -> List[Dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _json(text: str) -> Dict[str, Any]:
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


# ------------------------------------------------------------------ simulated user
ROUTER_PROMPT = """You are grading which withheld requirements an assistant's clarifying question targets.

Business brief shown to the assistant:
{brief}

Withheld requirements (id: rule for a hit):
{rules}

Assistant's question:
"{question}"

A requirement is hit only if the question satisfies its rule. Respond in JSON:
{{"hit": [list of requirement ids, possibly empty]}}"""

WRONG_PROMPT = """You are a business stakeholder answering a consultant's question about an optimisation problem,
but you are mistaken about one fact.

The TRUE fact is: {truth}

Question: "{question}"

Answer confidently in one or two sentences, but state a plausible DIFFERENT value or rule instead of the true one.
Do not hedge and do not mention that you might be wrong."""


@dataclass
class OrClarifyUser:
    case: Dict[str, Any]
    llm: Any                                  # .generate_text(prompt) -> str
    channel: ReplyChannelConfig = ReplyChannelConfig()
    events: List[Dict[str, Any]] = field(default_factory=list)

    def __post_init__(self):
        self.slots = {s["slot_id"]: s for s in self.case["hidden_slots"]}
        self.status = {sid: "open" for sid in self.slots}         # open | asked_null | resolved | corrupted
        self.asked = set()
        self._rng = random.Random(f"{self.channel.seed}|{self.case['case_id']}")

    def route(self, question: str) -> List[str]:
        rules = "\n".join(f"{sid}: {s['semantic_hit_rule']}" for sid, s in self.slots.items())
        out = _json(self.llm.generate_text(ROUTER_PROMPT.format(brief=self.case["public_brief"], rules=rules,
                                                                question=question)))
        return [h for h in out.get("hit", []) if h in self.slots]

    def answer(self, question: str) -> str:
        hits = self.route(question)
        self.asked.update(hits)
        clean = self.channel.is_clean
        s_eff = self.channel.s
        if self.channel.s_closed is not None and is_closed_question(question):
            s_eff = self.channel.s_closed      # realistic client: closed questions are easier to answer
        if not clean and self._rng.random() >= s_eff:
            reply, kind = self._rng.choice(NULL_REPLIES), "null"
            for h in hits:
                if self.status[h] == "open":
                    self.status[h] = "asked_null"
        elif not hits:
            reply, kind = NO_INFO_REPLY, "no_slot"
        elif not clean and self._rng.random() < self.channel.eta:
            h = hits[0]
            reply = self.llm.generate_text(WRONG_PROMPT.format(truth=self.slots[h]["simulator_answer"],
                                                               question=question)).strip()
            kind = "wrong"
            if self.status[h] != "resolved":
                self.status[h] = "corrupted"
        else:
            used = hits[:1] if self.channel.terse else hits
            reply = " ".join(self.slots[h]["simulator_answer"] for h in used)
            kind = "terse" if self.channel.terse and len(hits) > 1 else "normal"
            for h in used:
                self.status[h] = "resolved"
        self.events.append({"kind": kind, "question": question, "hits": hits, "reply": reply})
        return reply


# ------------------------------------------------------------------ agents
AGENT_PROMPT = """You are an operations-research consultant. Before writing an optimisation model you may ask the
client clarifying questions about requirements that are missing from the brief and would change the model.
Ask one focused question at a time. Stop as soon as you believe the specification is complete enough to model.

Business brief:
{brief}

Dialogue so far:
{dialogue}
{note}
Respond in JSON, either {{"action": "ask", "question": "..."}} or {{"action": "ready"}}."""

PLAN_PROMPT = """You are an operations-research consultant reading an incomplete business brief before modelling it.

Business brief:
{brief}

List the requirements that are MISSING from the brief and that could change the optimisation model
(constraints, objective terms, data, operating rules). Do not list facts the brief already states.
Respond in JSON: {{"missing": ["short description", ...]}} with at most 6 items, most important first."""

SCAFFOLD_NOTE = ("\nRequirements you identified as possibly missing before the dialogue (ask about these first, "
                 "skip any the brief or the client has already settled):\n{items}\n")

GATE_NOTE = ("\nNOTE: The client has not been able to answer clarifying questions. Do not ask further questions "
             "unless one is essential; prefer {\"action\": \"ready\"} with reasonable assumptions.\n")


CLOSED_NOTE = ("\nThe client could not answer an open question. If you still need information, ask a CLOSED question: "
               "either a yes/no question or a choice between 2-4 explicit options that list plausible values "
               "(for example: \"Is it A, B or C?\").\n")

_CLOSED = re.compile(r"^\s*(is|are|do|does|did|can|could|will|would|should|shall|has|have|had|was|were|must|may)\b"
                     r"|\byes or no\b|\b(either|whether)\b|\(?\b[a-d1-4]\)\s|\bor\b[^?]*\?", re.I)


SWITCH_NOTE = ("\nThe client could not answer your last question. Do not stop yet: ask exactly ONE closed question "
               "about the most important missing requirement, either yes/no or a choice between 2-4 explicit "
               "plausible values. Only answer {\"action\": \"ready\"} if no requirement is still missing.\n")


def reask_note(last_question: str, plan: List[str]) -> str:
    """Point the closed question at the requirement the unanswered open question targeted (answerability fix 4)."""
    note = ("\nYour last question was not answered: \"" + last_question + "\". Re-ask about the SAME requirement, "
            "this time as a closed question (yes/no, or 2-4 explicit plausible values).")
    if plan:
        note += " Take the candidate values from the requirements you listed as possibly missing."
    return note + "\n"


def is_closed_question(q: str) -> bool:
    """Yes/no questions and questions offering explicit options count as closed (answerability R031)."""
    return bool(_CLOSED.search(q or ""))


@dataclass
class OrClarifyAgent:
    llm: Any
    kind: str = "baseline"          # baseline | ravoi | cap1 | persona | ravoi_switch
    max_questions: int = 8
    a0: float = 1.5
    b0: float = 0.5
    tau: float = 0.6
    scaffold: bool = False          # shared planning step (identical for every agent kind)
    log: List[Dict[str, Any]] = field(default_factory=list)

    def plan(self, case: Dict[str, Any]) -> List[str]:
        out = _json(self.llm.generate_text(PLAN_PROMPT.format(brief=case["public_brief"])))
        items = out.get("missing", [])
        return [str(x).strip() for x in items if str(x).strip()][:6] if isinstance(items, list) else []

    def run(self, case: Dict[str, Any], user: OrClarifyUser) -> Dict[str, Any]:
        dialogue: List[Dict[str, str]] = []
        n_ans, n_null = 0, 0
        counts = {"open": [0, 0], "closed": [0, 0]}     # ravoi_switch: [answered, non-answers] per question type
        reprompted_at = -1                                 # ravoi_switch: dialogue length at the last switch re-prompt
        e = {"open": 1.0, "closed": 1.0}
        stop_reason = "max_questions"
        plan = self.plan(case) if self.scaffold else []
        plan_note = SCAFFOLD_NOTE.format(items="\n".join(f"- {x}" for x in plan)) if plan else ""
        while len(dialogue) < self.max_questions:
            if self.kind == "cap1" and len(dialogue) >= 1:
                stop_reason = "cap"
                break
            note = plan_note + (PERSONA_NOTE + "\n" if self.kind in ("persona", "ravoi_switch") else "")
            if self.kind == "ravoi_switch":
                # separate answer-propensity beliefs for open and closed questions; switch to closed after open NULLs
                e = {t: (self.a0 + c[0]) / (self.a0 + c[0] + self.b0 + c[1]) for t, c in counts.items()}
                if e["open"] <= self.tau:
                    if e["closed"] <= self.tau:
                        stop_reason = "gate"
                        self.log.append({"event": "blocked"})
                        break
                    note += CLOSED_NOTE
                    if dialogue and is_non_answer(dialogue[-1]["a"]):
                        note += reask_note(dialogue[-1]["q"], plan)
            if self.kind == "ravoi" and (self.a0 + n_ans) / (self.a0 + n_ans + self.b0 + n_null) <= self.tau:
                stop_reason = "gate"
                self.log.append({"event": "blocked"})
                break
            text = "\n".join(f"Consultant: {d['q']}\nClient: {d['a']}" for d in dialogue) or "(none yet)"
            out = _json(self.llm.generate_text(AGENT_PROMPT.format(brief=case["public_brief"], dialogue=text, note=note)))
            wants_stop = out.get("action") != "ask" or not str(out.get("question", "")).strip()
            if (wants_stop and self.kind == "ravoi_switch" and dialogue and is_non_answer(dialogue[-1]["a"])
                    and e["closed"] > self.tau and reprompted_at != len(dialogue)):
                # the agent tends to stop right after a non-answer; offer the closed-question switch once
                reprompted_at = len(dialogue)
                self.log.append({"event": "switch_reprompt"})
                out = _json(self.llm.generate_text(AGENT_PROMPT.format(
                    brief=case["public_brief"], dialogue=text,
                    note=note + SWITCH_NOTE + reask_note(dialogue[-1]["q"], plan))))
                wants_stop = out.get("action") != "ask" or not str(out.get("question", "")).strip()
            if wants_stop:
                stop_reason = "ready"
                break
            q = str(out["question"]).strip()
            a = user.answer(q)
            null = is_non_answer(a)
            if null:
                n_null += 1
            else:
                n_ans += 1
            counts["closed" if is_closed_question(q) else "open"][1 if null else 0] += 1
            dialogue.append({"q": q, "a": a})
        return {"dialogue": dialogue, "stop_reason": stop_reason, "plan": plan}


def score(case: Dict[str, Any], user: OrClarifyUser, n_questions: int, c: float = 1.0) -> Dict[str, Any]:
    sev = {s["slot_id"]: s["severity"] for s in case["hidden_slots"]}
    core = [sid for sid, v in sev.items() if v in ("P0", "P1")]
    unresolved_loss = sum(SEVERITY_LOSS[sev[sid]] for sid, st in user.status.items() if st != "resolved")
    return {
        "n_slots": len(sev), "n_core": len(core),
        "asked_all": int(all(sid in user.asked for sid in sev)),
        "resolved_all": int(all(st == "resolved" for st in user.status.values())),
        "resolved_core": int(all(user.status[sid] == "resolved" for sid in core)) if core else None,
        "resolved_rate": sum(st == "resolved" for st in user.status.values()) / len(sev),
        "corrupted": sum(st == "corrupted" for st in user.status.values()),
        "questions": n_questions,
        "unresolved_loss": unresolved_loss,
        "decision_cost": unresolved_loss + c * n_questions,
    }
