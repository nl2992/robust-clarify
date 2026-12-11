# Related work: verified references (2026-12-04)

Verification levels. **A**: checked on 2026-11-29 against the local PDF first page plus the official record, entry in `paper/refs.bib`. **B**: checked today against CrossRef or OpenAlex (title, authors, venue, year, DOI). **C**: in `papers/manifest.csv` but no bibliographic check yet; do not cite until checked. The Semantic Scholar API rate-limited every call, so it was not used; arXiv title search returned nothing for two queries, so those entries rest on OpenAlex.

## A. Clarification policies and benchmarks (closest work)
| Key | Reference | Level | Relation to this paper |
|---|---|---|---|
| dong2026voi | Dong, Hu, Hui, Zhang, Vulic, Bobu, Collier. Value of Information: A Framework for Human-Agent Communication. Venue in refs.bib: arXiv 2601.06407; OpenAlex (2026-12-04) lists ACL 2026 long, doi 10.18653/v1/2026.acl-long.1987. Venue confirmed 2026-12-07 against the Crossref record (ACL 2026 long, pp. 42879-42896); refs_v1.bib updated. | A (venue B, confirmed) | Closest framing: value of information for deciding to ask. We study the estimation step of the reply channel it needs. |
| sage2026 | Suri, Mathur, Lipka, Dernoncourt, Rossi, Manocha. Structured Uncertainty guided Clarification for LLM Agents. Findings of ACL 2026, pp. 40811-40838, doi 10.18653/v1/2026.findings-acl.2028 | A | Introduces ClarifyBench and an expected-value-of-perfect-information rule; our initial benchmark. |
| regretbench | Ta, Nguyen, Nguyen, Wang, Nakov. One More Turn, Less Regret: A Regret-Based Multi-Turn Benchmark for LLMs' Clarification Policies. arXiv 2607.21143 (2026) | A | Source of ProductRecommendation and OpenDomainQA. |
| deng2026 | Deng, Li, Li, Zhu, Zhao, Guo, Wang. Uncertainty-Aware Clarification in LLM Agents with Information Gain. ICML 2026 (PMLR 306), pp. 24083-24102 | A | Information-gain clarification; uses model uncertainty as the signal. |
| cigask | Li, Wu, Meng. When and How Should an Agent Clarify? CIGAsk. Findings of EMNLP 2026, pp. 6634-6646 | A | Counterfactual information gain training. |
| askbench | Zhao, Fang, Cheng. When and What to Ask: AskBench and Rubric-Guided RLVR for LLM Clarification. Findings of ACL 2026, pp. 17120-17140, doi 10.18653/v1/2026.findings-acl.845 | A | When-and-what-to-ask benchmark and training. |
| dialoggrpo | Zhang, Bao, Zhang, Du, Xu, Zhou, et al. Don't Guess, Ask Wisely. EMNLP 2026 main, pp. 31257-31282 | A | Proactive elicitation training. |
| clarifymt | Luo, Huang, Li, Meng, Liu, Hu, Feng, Liu. ClarifyMT-Bench. arXiv 2512.21120 (2025) | A | Multi-turn clarification benchmark with personas. |
| ask2decide | Tang, Fan, Zou, Mo, Cui, Qu, Zheng, Yu, Jiang, Koutsopoulos, et al. From Questions to Decisions. arXiv 2611.13015 (2026) | A | Motivates human versus simulated replies, as in our small human check. |

## B. Ambiguity datasets and early clarification work (checked today)
| Reference | Level | Relation |
|---|---|---|
| Rao, Daume. Learning to Ask Good Questions: Ranking Clarification Questions using Neural Expected Value of Perfect Information. ACL 2018, doi 10.18653/v1/p18-1255 | B | Origin of the expected-value-of-perfect-information view of clarification questions. |
| Min, Michael, Hajishirzi, Zettlemoyer. AmbigQA: Answering Ambiguous Open-domain Questions. EMNLP 2020, doi 10.18653/v1/2020.emnlp-main.466 | B | Ambiguity dataset. |
| Aliannejadi, Zamani, Crestani, Croft. Asking Clarifying Questions in Open-Domain Information-Seeking Conversations. SIGIR 2019, doi 10.1145/3331184.3331265 | B | Early clarification-question work in IR. |
| Lee, Ye, Choi. AmbigDocs: Reasoning across Documents on Different Entities under the Same Name. arXiv 2404.12447 (2024) | B | Source of the OpenDomainQA ambiguity records (per its data card). |
| Li, Li, Xie, Qin. CondAmbigQA: A Benchmark and Dataset for Conditional Ambiguous Question Answering. EMNLP 2025 main, doi 10.18653/v1/2025.emnlp-main.115 | B | Other source component of OpenDomainQA (lineage partial per its data card). |

## C. Decision theory and estimation error (checked today)
| Reference | Level | Relation |
|---|---|---|
| Howard. Information Value Theory. IEEE Transactions on Systems Science and Cybernetics 2(1):22-26, 1966, doi 10.1109/TSSC.1966.300074 | B | Value of information. |
| Smith, Winkler. The Optimizer's Curse: Skepticism and Postdecision Surprise in Decision Analysis. Management Science 52(3):311-322, 2006, doi 10.1287/mnsc.1050.0451 | B | Selecting the best of several noisy estimates inflates its value; our penalty and the exact-channel control relate to this. |
| Nilim, El Ghaoui. Robust Control of Markov Decision Processes with Uncertain Transition Matrices. Operations Research 53(5):780-798, 2005, doi 10.1287/opre.1050.0216 | B (A in refs.bib) | Rectangular uncertainty sets; basis of our total-variation controller. |

## D. User simulators (checked today)
| Reference | Level | Relation |
|---|---|---|
| Davidson, Romeo, Shu, Gung, Gupta, Mansour, et al. User Simulation with Large Language Models for Evaluating Task-Oriented Dialogue. arXiv 2309.13233 (2023) | B | LLM user simulators for evaluation. |
| Mehri, Yang, Kim, Tur, Mehri, Hakkani-Tur. Goal Alignment in LLM-Based User Simulators for Conversational AI. TACL 2026, doi 10.1162/tacl.a.687 | B | Studies goal alignment of LLM user simulators (judged from title and venue record only; abstract not read); relevant to our label-underdetermination finding. |

## E. In the library, not yet checked (do not cite before checking)
kuhn2022clam, zhang2025futureturns, clarify_when_necessary2025, cambignq2023, angelopoulos2021ltt, yadkori2024conformalabstention, tayebati2025cap, angelopoulos2022crc, osogami2015robustpomdp, rainforth2023bed, li2023gate, andukuri2024stargate, hu2024uot, wu2025collabllm, chen2024acteval, handa2024bayespref, piriyakulkij2023activepref, kobalczyk2025disambiguation, yao2024taubench, barres2025tau2.

## Not found, searched
No verified reference yet for: (1) calibration of LLM-sampled outcome distributions for decisions, (2) a study comparing LLM user simulators with real replies specifically for clarification answers (Ask2Decide is the nearest). State these as gaps only after a wider search.

## Draft prose for Section 9 (uses level A and B references only)
Clarification for language-model agents has moved from ranking candidate questions to deciding when to ask. Rao and Daume scored questions by the expected value of a perfect answer. Later work builds benchmarks and training signals for when and what to ask. Some use information-gain or uncertainty rules (Suri et al.; Deng et al.; Li et al.; Zhao et al.). Others add regret-based multi-turn evaluation (Ta et al.) or persona-based multi-turn tests (Luo et al.). Dong et al. frame the ask decision as value of information. These methods take the reply model as given. We study what happens when the reply model is itself estimated from a few samples.

The ask-or-stop rule is a value-of-information calculation (Howard). Choosing the largest of several noisy estimates inflates its apparent value, which Smith and Winkler call the optimizer's curse. A penalty on the estimated gain and a worst-case ball over channels (Nilim and El Ghaoui) are two ways to correct it; we compare both.

Evaluations often replace the user with a language model (Davidson et al.). Mehri et al. study goal alignment in such simulators, and Tang et al. benchmark how agents acquire decision-relevant information from human beings. Our small human check adds that a benchmark's own reference reply can be unrecoverable from the stated goal.

## Reading log (2026-12-04, fix 2 of Codex r4)
Text extracted with pdftotext from `papers/pdf/`. Findings that changed the draft:
- **Dong et al. (dong2026voi), read Sections 1-7**: the reply likelihood p(y|q,theta) is *estimated* by prompting an LLM, averaging sampled replies (Algorithm 1, K samples). Calibration is reported for the belief b(theta) (argmax against ground truth), not for the reply likelihoods. No analysis of reply-likelihood estimation error on the ask decision was seen. The earlier draft claim "these methods take the reply model as given" was wrong for this paper and was removed.
- **Deng et al. (deng2026)**: information-gain reward estimated on-policy by Monte Carlo over replies from a strict user simulator; states belief updates depend on simulator quality. Skimmed method section, not the experiments.
- **Rao and Daume (rao2018)**: learns an answer model P[a|p,q] and a utility calculator from data. Skimmed Sections 2-3.
- **Suri et al. (sage2026)**: EVPI over structured tool-parameter uncertainty with an LLM user simulator in ClarifyBench. Read abstract and skimmed; method details not checked.
- **Tang et al. (ask2decide)**: abstract-level: human replies omit the correcting fact 43% of the time against 7% for an uncalibrated simulated user; they calibrate a simulated operator on 79 sessions from 19 participants.
- Not read beyond abstracts or titles: CIGAsk, AskBench, DialogGRPO, ClarifyMT, Min, Mehri, Aliannejadi, Smith and Winkler, Nilim and El Ghaoui.
