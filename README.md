# rca-floor

What does an RCA method score on [OpenRCA](https://github.com/microsoft/OpenRCA) when it sees **no labels**?

[Issue #23](https://github.com/microsoft/OpenRCA/issues/23) showed a constant guess scoring 7.46% strict.
A maintainer replied that it estimates label frequencies from the evaluation set, which the protocol
does not allow. This project measures floors that respect that rule.

## Run

Python 3.10+, standard library only. The fetch steps need network access and download only what is used.

```bash
python3 fetch.py                             # archived RCA-agent results (about 220 KB)
python3 fetch_dataset.py                     # query.csv and record.csv, out of the zipped dataset
python3 run.py --dataset data/dataset        # agent vs guessing floor
python3 significance.py                      # exact test
python3 -m unittest discover -s tests -t .   # about a minute
```

`python3 run.py` alone scores a 246-query single-failure subset. The article is in [ARTICLE.md](ARTICLE.md).

## Result (strict accuracy, all 335 queries, 2026-12-25)

| split             |   n | RCA-agent | uniform floor | midpoint floor | agent − midpoint, 95% CI |
|-------------------|----:|----------:|--------------:|---------------:|--------------------------|
| Bank              | 136 |    14.71% |         4.06% |          4.57% | +4.23 to +16.58          |
| Telecom           |  51 |    23.53% |         5.69% |          6.15% | +7.90 to +28.39          |
| Market-cloudbed-1 |  70 |     4.29% |         1.45% |          0.83% | -0.76 to +8.93           |
| Market-cloudbed-2 |  78 |     3.85% |         1.30% |          0.96% | -0.80 to +7.70           |
| All               | 335 |    11.34% |         3.12% |          3.19% | +4.91 to +11.55          |

The RCA-agent column matches the figures in issue #23 (11.34% overall, same per split), and every row agrees
with the archive's stored score. The exact floor agrees with simulation (3.122% vs 3.126% uniform,
3.188% vs 3.186% midpoint). The bootstrap interval includes zero on both Market splits, but it is unreliable with 3 passes each. The exact
test (`python3 significance.py`) puts guessing's chance of matching the agent at 0.018 and 0.036 per split,
0.002 for both together, and below 0.001 overall.

## Limits

- The floor knows the number of failures, taken from the scoring points. The queries usually state it.
- One archived run of one agent; nothing here says how it varies between runs or models.
- Uniform guessing is not new: the OpenRCA paper (Appendix D) discusses it per element.

## Telemetry baseline, no AI (Telecom, 51 queries, metrics only)

```bash
python3 fetch_dataset.py --metrics Telecom   # keeps 144 MB of the zip
python3 score_telemetry.py
```

| method                 | strict | component | reason | time |
|------------------------|-------:|----------:|-------:|-----:|
| RCA-agent (archived)   | 23.53% |      3/23 |  12/33 | 4/31 |
| robust z-score, v0     |  0.00% |      2/23 |   5/33 | 1/31 |
| hand-written rules, v1 |  5.88% |      3/23 |   7/33 | 3/31 |
| guessing floor         |  6.15% |           |        |      |

**Negative result:** simple metric rules do not beat guessing on strict accuracy
(v1 minus floor, 95% CI -7.22 to +7.27 points), and the agent is ahead of v1 by 5.88 to 31.37 points.

v1 (`rcafloor/telecom_v1.py`, sha256 `2fc7ce22e831`) was written after reading the metric files, not the
labels, except one example row (docker_004, CPU fault) seen while inspecting the archive. It was scored once
and not tuned. v0 lets series with zero MAD saturate its score. Traces were not used.

## Related work

- [arXiv 2607.13548](https://arxiv.org/html/2607.13548): label-free baselines on Market, component Accuracy@k.
- [AIInfraTools PR 196](https://github.com/hardikashah-eng/AIInfraTools/pull/196): label-free localizer on Bank.

## Data and licence

Code is MIT ([LICENSE](LICENSE)); see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The licence of the
OpenRCA telemetry is an open question upstream (issue #24), so `data/` is ignored: do not redistribute it.
