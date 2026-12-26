# How much of an RCA agent's score could be guessing?

When a system breaks, someone has to work out which component failed, why, and when. That is root cause analysis (RCA), and there is growing interest in handing it to LLM agents.

[OpenRCA](https://github.com/microsoft/OpenRCA) (ICLR 2025) is one benchmark for this. It has 335 questions over telemetry from a bank, a telecom database system and two deployments of an online shop (called Market). A typical question says that a failure happened within a 30-minute window and asks for the component and the reason. A question counts as passed only if every field asked for is right. The time must be within one minute.

The repository includes the results of one run of its RCA-agent: 38 of 335 passed, or **11.34%**.

Is that good? A percentage like this means little until you know what you would get without looking at the data.

## The objection that started this

In July 2026, [an issue on the repository](https://github.com/microsoft/OpenRCA/issues/23) showed that a constant answer, the most common component and reason for each system plus the middle of the window, scores 7.46%. That is uncomfortably close to 11.34%.

A maintainer replied that the comparison is not fair. To know which answer is most common, you have to count the answers of other evaluation questions, which the agent never sees. The reply also noted that the OpenRCA paper discusses random guessing for individual fields (Appendix D).

The objection is reasonable. So what is the floor if the guesser may use only what the agent is also given?

## A floor with no labels

The guesser knows:

- the list of candidate components and reasons that appear in the agent's prompt,
- the time window in the question,
- the number of failures, which I take from the scoring points.

It picks a component and a reason at random and always answers with the middle of the window. It reads no telemetry and no answers. Its expected score can be calculated exactly, including questions with two failures, where either order is accepted.

| System | Questions | RCA-agent | Guessing | Passes: agent | Passes expected by guessing | p-value |
|---|---:|---:|---:|---:|---:|---:|
| Bank | 136 | 14.71% | 4.57% | 20 | 6.22 | < 0.001 |
| Telecom | 51 | 23.53% | 6.15% | 12 | 3.13 | < 0.001 |
| Market cloudbed-1 | 70 | 4.29% | 0.83% | 3 | 0.58 | 0.018 |
| Market cloudbed-2 | 78 | 3.85% | 0.96% | 3 | 0.75 | 0.036 |
| **All** | **335** | **11.34%** | **3.19%** | **38** | **10.68** | **< 0.001** |

The p-value is the chance that guessing alone would pass at least as many questions as the agent did.

**The agent is above the floor.** Overall it passes about 3.5 times as many questions as guessing would.

**On Market, the margin is very small in absolute terms.** The two deployments together make up 148 questions, 44% of the benchmark. The agent passed 6 of them, where guessing would pass about 1. That difference is unlikely to be luck (p = 0.002 for the two combined, a grouping I chose after seeing the results). Taken one at a time, the evidence is weaker: with four systems tested, neither Market result clears a Bonferroni-corrected threshold of 0.0125. Either way, the agent failed 142 of the 148.

A single overall number hides this. Telecom is at 23.53% and Market is near 4%.

## Do simple rules do as well as the agent?

Beating random guessing is a low bar. A harder question is whether a few lines of code that read the metrics could match the agent. I tried this on Telecom only.

The rules score how far each component's metrics move during the window compared with the rest of the data for that day, pick the component that moved most, and choose a reason from keywords in the metric's name. There is no AI and there are no traces.

I wrote these rules after reading the metric files and before scoring them. I had seen one Telecom answer while inspecting the result files. I scored the rules once and did not tune them afterwards.

| Method (Telecom, 51 questions) | Passed | Component | Reason | Time |
|---|---:|---:|---:|---:|
| RCA-agent | 23.53% | 3/23 | 12/33 | 4/31 |
| Hand-written metric rules | 5.88% | 3/23 | 7/33 | 3/31 |
| Guessing | 6.15% | | | |

**The rules did no better than guessing.** The agent is clearly ahead of them. An earlier, cruder version, "blame the biggest jump", passed nothing, because metrics that are normally flat turned any small blip into a huge score.

This does not show that no simple method could work. It is one set of rules, on one system, using metrics only. It does show that the agent's Telecom score is not explained by the most obvious shortcut.

## What this does not tell us

- The agent numbers come from **one archived run of one agent**. Other models, other agents and repeated runs may differ.
- The per-system counts are small. Three passes against half a pass is thin evidence.
- The floor is told the number of failures.
- The floor is not a claim about what a good non-AI method can reach. Others have studied that: [a 2026 paper](https://arxiv.org/html/2607.13548) reports label-free baselines on Market at the component level, and [an open-source localizer](https://github.com/hardikashah-eng/AIInfraTools/pull/196) reports results on Bank.

## What I would suggest

If you report an RCA score:

1. Put a floor next to it, and say what the floor was allowed to know.
2. Report each system separately, with pass counts and not only percentages.
3. Say how many runs the number comes from.

None of this needs new research. It takes a few lines in an evaluation script.

## Reproduce it

Python 3.10 or later, no other packages. The download steps fetch only the files they need.

```bash
python3 fetch.py
python3 fetch_dataset.py
python3 run.py --dataset data/dataset
python3 significance.py
python3 fetch_dataset.py --metrics Telecom
python3 score_telemetry.py
```

Code: [github.com/harshilshah2501/rca_floor](https://github.com/harshilshah2501/rca_floor)
