# Learning when to stop backfilling under a delay budget

**Zeno Sama** · Working paper · Fourth revision · 26 December 2026

**[Read the paper online](https://jayantakumar.github.io/adaptive-gpu-backfilling/)** · [Two-column PDF](https://jayantakumar.github.io/adaptive-gpu-backfilling/paper.pdf) · [GitHub Markdown](paper.md) · [Offline HTML](paper.html) · [LaTeX](paper.tex) · [Reproduce the results](checks/README.md) · [Citation](CITATION.cff)

A repair needs two technicians together. One is free. Should that technician wait or take a short assignment? If the assignment ends before a second technician becomes available, the team can try another. The question is when to stop, given one limit on the probability of delaying the repair.

**Two times determine the delay.** Call the earliest start with the spare worker available $A$, and the earliest start without that worker $B$. If a small job is still running at $A$ and finishes at $E$, the protected job starts at the earlier of $B$ and $E$. Otherwise it starts at $A$.

Suppose $A=100$ and the spare is working until second 200. If another team can start at second 115, the delay is 15 seconds. If it can start only at 190, the delay is 90 seconds. Both scenarios recover 100 seconds of service. Only one breaches a 60-second allowance.

![Two timelines show the same 100 seconds of recovered service and either 15 or 90 seconds of delay.](figures/timing.png)

## Results

- **Known runtime laws.** [Theorem 1](paper.md#theorem-1) reduces the problem to optimal stopping. A mixture of two tie rules can attain the optimum at a positive risk budget.
- **When simple pricing suffices.** [Proposition 1](paper.md#proposition-1) characterizes when one-step decisions solve every priced subproblem. [Proposition 2](paper.md#proposition-2) exhibits a family where changing price once can beat any lottery over a single price and launch cap by a factor of order $1/\epsilon$.
- [Theorem 3](paper.md#theorem-3) separates the number of independent opening pairs from the number of backfill durations needed to learn the policy. Let $K$ be the launch cap, $\epsilon$ the allowed probability of a long delay, and $\eta$ the permitted loss in normalized expected service. The sufficient sample sizes, up to logarithmic factors, are

~~~math
m_Q=\widetilde O\left(\frac{1}{\epsilon\eta^2}\right),\qquad
m_U=\widetilde O\left(\frac{K}{\epsilon\eta^2}\right).
~~~

The opening-pair count $m_Q$ is independent of $K$ even inside logarithms. For $b$ fresh independent original jobs, constructing these pairs takes $b m_Q$ original durations. [Theorem 4](paper.md#theorem-4) and [Corollary 1](paper.md#corollary-1) give separate matching lower bounds up to logarithms in a small-budget regime that allows short jobs. The sufficient constants can be large.

## When does planning help?

In an [exact five-server example](paper.md#sec-example), adapting the second launch to the first duration raises expected service from 59.44 to 84.34 seconds. Both policies keep the probability of a delay over one minute at or below 1%. The chance of **any** delay rises from 2.23% to 11.55%. A one-step rule attains the optimum in this example.

![Optimal and fixed-count frontiers, and the second-launch decision for each first duration.](figures/frontier.png)

On a different [synthetic workload](paper.md#sec-known), 100 paired fits with 16,000 validation episodes per fit gave the following results for the same 30 candidate prices. Work is measured in seconds of service before the protected job could have started with the spare idle. The budget applies to delays longer than 30 seconds.

| Risk budget | Dynamic program | Local rule | Paired difference (SE) | Chance of any delay, DP / local |
| ---: | ---: | ---: | ---: | ---: |
| 1% | 22.320 | 22.324 | −0.004 (0.019) | 3.46% / 3.45% |
| 2% | 39.561 | 39.377 | +0.184 (0.037) | 8.79% / 8.60% |
| 4% | 63.104 | 61.473 | +1.631 (0.077) | 23.97% / 22.90% |

At 1%, changing the statistical test gained 1.834 seconds on average, while the two scheduling rules nearly tied. At 4%, planning recovered more work and increased the frequency of delays. See [calibration](paper.md#sec-order), [sensitivity to budget](paper.md#table-5) and the [paired results](checks/sweep.csv).

## Application to GPU scheduling

[Section 16](paper.md#sec-scope) shows how to calculate the two openings when a job needs two GPUs on the same node. The first two individual GPU releases can give the wrong answer.

- [Helios](trace-validation/replay/README.md) contains 456 matching sequences of consecutive launches. Choosing the earliest submitted common target for each sequence gives 123 distinct waiting jobs.
- [MIT Supercloud](trace-validation/external/README.md#full-mit-accounting-check) contains 12,378 screened waits after eligibility. Of those, 533 have repeated start times of smaller jobs on the node the waiting job eventually used.

The two screens use different criteria. Neither identifies how much delay a policy caused. The [trace study](trace-validation/README.md) provides scripts, aggregate data, limitations and a [prospective test plan](trace-validation/design/README.md).

## Scope and status

The model protects one start with one server available for backfilling. It assumes immediate decisions, permanent stopping, independent backfill durations and opening times unaffected by earlier use of the server. The risk limit averages over fresh episodes and policy randomization. Allowing the scheduler to wait and reconsider changes the problem. The theorem gives no queue-wide throughput guarantee.

This is an AI-assisted working paper. The [Methods section](paper.md#methods) describes the role of generative AI in the research, code, writing and internal reviews. Independent human verification and production evaluation remain outstanding.

## Citation and reuse

> Zeno Sama. [*Learning when to stop backfilling under a delay budget*](https://jayantakumar.github.io/adaptive-gpu-backfilling/). Working paper, fourth revision, 26 December 2026.

- **Paper and figures.** The manuscript, reading editions and original figures are available under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). See the [license text](LICENSE).
- **Code.** The experiments, checks, build tools and HTML reader software use the [MIT License](LICENSES/MIT.txt).

The [previous revision](https://github.com/jayantakumar/adaptive-gpu-backfilling/tree/ad1c4a7f309604a29dde116642b7201f74368177) was titled *Adaptive GPU backfilling under a delay budget*.

Third-party materials retain their own terms. See [CITATION.cff](CITATION.cff) for machine-readable metadata.

## Reproduction

The [experiment guide](checks/README.md) maps the reported tables to scripts, seeds, data files and tests. To verify the supplied aggregates and reading editions, use Python 3.11.

~~~sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r checks/requirements.txt
make check PYTHON=.venv/bin/python
~~~

To rebuild the paper, install TeX Live with acmart, balance and needspace, Poppler with pdftoppm, Node.js, npm and Python 3.10 or later. The Makefile installs KaTeX 0.16.22 under the ignored build folder. Figures are already included.

~~~sh
make pdf             # Write build/paper.pdf
make paper           # Refresh the tracked PDF, HTML, Markdown and figure previews
make check-editions  # Compare all tracked editions to a fresh build
~~~

The web edition uses pre-rendered MathML, inline figures and a linked contents panel. Save [paper.html](paper.html) to read it offline. GitHub Pages builds the canonical article from [index.html](index.html) on the master branch. Update [paper.tex](paper.tex) and rebuild the editions together. The reading tools adapt the [online-voting paper’s reader](https://github.com/jayantakumar/online-voting-limited-feedback/tree/master/tools) under its [MIT notice](LICENSES/MIT.txt).
