# Literature map — Paper 4

PDFs are in `papers/pdf/<key>.pdf` (local only). Every title below was checked against the PDF's first page on 2026-11-28. The numbers quoted come from the initial research memo and still need checking against the papers.

| key | paper | why it matters | extract when reading |
|---|---|---|---|
| dong2026voi | Value of Information: A Framework for Human–Agent Communication (ACL 2026) | **subsumes the original idea**; LLM-estimated belief + simulated replies | how b and K are estimated; whether reply noise is modelled; tasks, code |
| sage2026 | Structured Uncertainty guided Clarification for LLM Agents (SAGE-Agent, ACL Findings 2026) | EVPI; 7–39% higher coverage with 1.5–2.7× fewer questions; ClarifyBench (`external/ClarifyBench`) | EVPI computation, aspect structure, user simulator |
| ask2decide2026 | Ask2Decide (arXiv 2611.13015, v2 Nov 15 2026) | **motivation:** humans omit the correcting fact 43% of the time vs 7% for uncalibrated simulators (79 sessions, 19 participants) | are traces released? calibration method for the simulator |
| regretbench2026 | One More Turn, Less Regret (RegretBench, arXiv 2607.21143) | regret-based evaluation | regret definition (reuse in metrics.py) |
| askbench2026 | AskBench + rubric-guided RLVR (ACL Findings 2026; arXiv 2602.11199) | benchmark; judge-simulated users (`external/askbench`) | AskMind vs AskOverconfidence splits |
| deng2026uncertainty | Uncertainty-Aware Clarification in LLM Agents with Information Gain (ICML 2026) | info-gain baseline | robustness to imperfect replies? |
| cigask2026 | CIGAsk (EMNLP Findings 2026) | counterfactual info gain + multi-turn RL | — |
| dialoggrpo2026 | Don't Guess, Ask Wisely (DialogGRPO / VagueBench, EMNLP 2026) | lookahead reward, VagueBench | — |
| kuhn2022clam | CLAM | selective clarification baseline | — |
| zhang2025futureturns | Modeling Future Conversation Turns (ICLR 2025) | future-outcome training | — |
| clarify_when_necessary2025 | Clarify When Necessary (NAACL Findings 2025) | ambiguity ≠ need to clarify | — |
| cambignq2023 | CAmbigNQ (EMNLP Findings 2023) | 5,653 ambiguous open-domain questions | data location |
| clarifymt2025 | ClarifyMT-Bench | heterogeneous personas, useful as an *independent* simulator for E10 | — |
| angelopoulos2021ltt | Learn then Test | calibration baseline for RC-5 | — |
| yadkori2024conformalabstention | Conformal abstention (arXiv 2405.01563) | **verify whether this is the "CAP" paper the memo meant** | — |
| yao2024taubench | τ-bench | executable tool-use outcomes | clarification-enhanced variant? |

## Added 2026-11-28 (second batch, titles verified)
| key | why |
|---|---|
| tayebati2025cap | **the "CAP" paper** (arXiv 2502.06884; ACML 2025, PMLR 304): RL-chosen conformal risk level with answer / set / abstain. yadkori2024 is a separate conformal abstention baseline |
| angelopoulos2022crc | Conformal Risk Control |
| nilim2005robustmdp, osogami2015robustpomdp | robust MDP / POMDP theory baselines |
| rainforth2023bed | Bayesian experimental design review (VoI background) |
| rao2018goodquestions | EVPI for ranking clarification questions (an early VoI precedent) |
| min2020ambigqa, aliannejadi2019clarifying | ambiguity datasets |
| li2023gate, andukuri2024stargate, hu2024uot, wu2025collabllm, chen2024acteval, handa2024bayespref, piriyakulkij2023activepref, kobalczyk2025disambiguation | LLM elicitation and clarification methods (prompting, training, Bayesian) |
| barres2025tau2 | τ²-bench (dual-control environment) |

## Still to obtain
- Iyengar (2005) robust dynamic programming; Wiesemann et al. (2013) robust MDPs (no open PDFs found)
- OR-Clarify (HF `AIOR-Research/OR-Clarify`): confirm licence and size

## Novelty risk checklist
- [x] Does Dong et al. or SAGE already include a noisy or partial-answer reply model? **No** (see `notes/novelty.md`)
- [x] Does Ask2Decide v2 propose a policy, or only measurement plus a calibrated simulator? **Only benchmark + CalOp; no code or traces listed**
- [x] arXiv search: "robust value of information" + clarification / "distributionally robust" + "clarifying questions", 2026 onward. **No robust-channel policy found; RegretBench personas and ClarifyAgent are the closest (see `notes/novelty.md`)**
