# Adaptive GPU backfilling under a delay budget

**Zeno Sama** · Working paper · Third revision · 26 December 2026

**[Read the paper online](https://jayantakumar.github.io/adaptive-gpu-backfilling/)** · [Two-column PDF](https://jayantakumar.github.io/adaptive-gpu-backfilling/paper.pdf) · [GitHub Markdown](paper.md) · [Offline HTML](paper.html) · [LaTeX](paper.tex) · [Reproduce the results](checks/README.md) · [Citation](CITATION.cff)

A job needs two GPUs. One is free. Should the scheduler let smaller jobs use it until the next GPU becomes available? Each completed backfill offers a fresh choice. The scheduler wants to recover useful service while keeping the chance of a long delay to the waiting job below a single limit across all those choices.

**The first two releases matter.** Suppose an extra job runs until second 200 and the first busy GPU frees up at second 100. If another GPU frees up at 115, the waiting job loses 15 seconds. If that release comes at 190, it loses 90 seconds. The same backfill earns the same pre-opening service in both cases. Only one case breaches a 60-second allowance.

![The first busy GPU is released at 100 seconds. The two possible second releases lead to 15 or 90 seconds of delay.](figures/timing.png)

## Results

- **Known runtime laws.** [Theorem 1](paper.md#theorem-1) reduces the problem to optimal stopping. A mixture of two tie rules can attain the optimum at a positive risk budget.
- **When simple pricing suffices.** [Proposition 1](paper.md#proposition-1) characterizes when one-step decisions solve every priced subproblem. [Proposition 2](paper.md#proposition-2) exhibits a family where changing price once can beat any lottery over a single price and launch cap by a factor of order $1/\epsilon$.
- **How much history to collect.** [Theorems 2–4](paper.md#theorem-2) separate the costs of learning the running jobs and the backfills. Write $b$ for the number of original jobs, $K$ for the cap on launches, $\epsilon$ for the allowed probability of a long delay, and $\eta$ for the permitted loss of normalized service. Up to logarithms the sufficient individual sample counts are

~~~math
m_X=\widetilde O\left(\frac{b}{\epsilon\eta^2}\right),\qquad
m_U=\widetilde O\left(\frac{K}{\epsilon\eta^2}\right).
~~~

The learner competes with an oracle at the same risk budget. The [lower bounds](paper.md#theorem-4) match separately in a regime allowing sufficiently short jobs. The sufficient constants are large. The guarantee is about a single protected start, averaged over fresh episodes.

## When does planning help?

In an [exact five-GPU example](paper.md#sec-example), conditioning the second launch on the first job’s duration raises recovered work from 59.44 to 84.34 GPU-seconds at a 1% risk limit. A local rule attains the optimum too.

![Optimal and fixed-count frontiers, and the second-launch decision for each first duration.](figures/frontier.png)

On a different [synthetic workload](paper.md#sec-known), 100 paired fits with 16,000 validation episodes per fit gave the following results for the same 30 candidate prices. Work is in GPU-seconds. The budget applies to delays longer than 30 seconds.

| Risk budget | Dynamic program | Local rule | Paired difference (SE) | Chance of any delay, DP / local |
| ---: | ---: | ---: | ---: | ---: |
| 1% | 22.320 | 22.324 | −0.004 (0.019) | 3.46% / 3.45% |
| 2% | 39.561 | 39.377 | +0.184 (0.037) | 8.79% / 8.60% |
| 4% | 63.104 | 61.473 | +1.631 (0.077) | 23.97% / 22.90% |

At 1%, changing the statistical test gained 1.834 seconds on average, while the two scheduling rules nearly tied. At 4%, planning recovered more work and increased the frequency of delays. See [calibration](paper.md#sec-order), [sensitivity to budget](paper.md#table-5) and the [paired results](checks/sweep.csv).

## Scope and status

The model assumes one discretionary GPU, immediate decisions, independent backfill durations and permanent stopping once the scheduler declines a job. The risk guarantee is marginal. Allowing a scheduler to wait and reconsider changes the problem. The [Helios screen](paper.md#sec-scope) counts compatible trace configurations and cannot establish causal effects or cluster throughput.

This is an AI-assisted working paper. The [Methods section](paper.md#methods) describes the role of generative AI in the research, code, writing and internal reviews. Independent human verification and production evaluation remain outstanding.

## Citation and reuse

> Zeno Sama. [*Adaptive GPU backfilling under a delay budget*](https://jayantakumar.github.io/adaptive-gpu-backfilling/). Working paper, third revision, 26 December 2026.

- **Paper and figures.** The manuscript, reading editions and original figures are available under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). See the [license text](LICENSE).
- **Code.** The experiments, checks, build tools and HTML reader software use the [MIT License](LICENSES/MIT.txt).

Third-party materials retain their own terms. See [CITATION.cff](CITATION.cff) for machine-readable metadata.

## Reproduction

The [experiment guide](checks/README.md) maps the reported tables to scripts, seeds, data files and tests. To verify the supplied aggregates and reading editions, use Python 3.11.

~~~sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r checks/requirements.txt
make check PYTHON=.venv/bin/python
~~~

To rebuild the paper, install TeX Live with acmart and balance, Poppler with pdftoppm, Node.js, npm and Python 3.10 or later. The Makefile installs KaTeX 0.16.22 under the ignored build folder. Figures are already included.

~~~sh
make pdf             # Write build/paper.pdf
make paper           # Refresh the tracked PDF, HTML, Markdown and figure previews
make check-editions  # Compare all tracked editions to a fresh build
~~~

The web edition uses pre-rendered MathML, inline figures and a linked contents panel. Save [paper.html](paper.html) to read it offline. GitHub Pages builds the canonical article from [index.html](index.html) on the master branch. Update [paper.tex](paper.tex) and rebuild the editions together. The reading tools adapt the [online-voting paper’s reader](https://github.com/jayantakumar/online-voting-limited-feedback/tree/master/tools) under its [MIT notice](LICENSES/MIT.txt).
