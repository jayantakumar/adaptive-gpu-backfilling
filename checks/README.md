# Reproducing the results

Run commands from the repository root. The manuscript uses a one-episode delay criterion. Work counts seconds spent on extras before the protected job could start with the spare free. Risk is the probability of exceeding the allowed delay. “Any” is the probability of a strictly positive delay.

## Setup

Use Python 3.11 and the pinned [packages](requirements.txt). The regular checks use the aggregate results included in the repository. They need neither a GPU nor the original cluster traces.

~~~sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r checks/requirements.txt
make check PYTHON=.venv/bin/python
~~~

The tests enumerate tied cases, solve independent probability-flow linear programs, compare selectors, check the first two unit releases, verify the seven printed trace rows and test the HTML and Markdown editions. The compression test uses five rational tuples and checks singleton values and adjacent limits at all translated breakpoints.

## Replication map

| Manuscript | Scripts | Results |
| --- | --- | --- |
| Sections 5 and 13, Table 1 | [experiment.py](experiment.py), [comparison.py](comparison.py), [check.py](check.py) | [Frontiers](frontiers.csv) and [capped local rules](capped.csv) |
| Sections 14–15, Tables 2–3 | [validation.py](validation.py), [comparison.py](comparison.py), [guard.py](guard.py) | [Validation](validation.csv), [paired estimates](comparison.csv), [threshold test](guard.csv) |
| Tables 4–5 | [sweep.py](sweep.py) | [Budget and menu sweep](sweep.csv) |
| Table 6 | [separate.py](separate.py) | [Release and extra sample counts](separate.csv) |
| Section 15.3 | [ordered_full.py](ordered_full.py), [verify_v3.py](verify_v3.py) | [Full price grid](ordered_full.csv) and exact compression check |
| Table 7 | [trace_states.py](trace_states.py), [release_gaps.py](release_gaps.py) | [Wait counts](trace_states.csv), [unit release gaps](release_gaps.csv) |
| Section 16.2 | [openings.py](openings.py) | Exhaustive comparison on 10,880 paths with and without a placement constraint |
| Section 16.4 | [Helios replay](../trace-validation/replay/helios_replay.py) | [Sequences](../trace-validation/replay/scores.csv) and [target reuse](../trace-validation/replay/concentration.csv) |
| Section 16.5, Table 8 | [MIT Supercloud](../trace-validation/external/mit_waits.py) | [Counts by wait definition](../trace-validation/external/mit_waits.csv) and [placement sensitivity](../trace-validation/external/mit_node.csv) |
| Section 16.6 | [Study planning](../trace-validation/design/planning.py) | [Proposed test and power calculations](../trace-validation/design/README.md) |

### Study design

- **20261226.** The original trials use 100 fits and nested validation prefixes. The histogram menu uses 30 prices. A separate small-sample test uses the paired-tuple estimator and all 32,001 grid prices.
- **20261227.** Fresh paired fits follow exploratory analysis of the earlier runs. At each of 1%, 2% and 4%, compare a two-count menu, two policies chosen from training data, two families of 30 prices and the ordered test. The oracle menu uses true probabilities to diagnose the cost of validation. It is unavailable in practice. Each certificate covers one specified selector, validation size and budget.
- **20261228.** Cross 250 or 4,000 independent release pairs with 500 or 8,000 fitting extras. Compare the resampled and product estimators on the same proxy validation pairs, with 128,000 additional independent backfill durations per replication. This study changes the algorithm’s price grid and operates below the theorem’s sufficient sizes.
- **20261229.** An additional exploratory test uses the full 131,284-price grid and the exact integer lattice. Bisection finds the first policy crossing the selected rank. The code checks the rank against explicit score sorting on small menus. Independent validation spends 16,000 more release pairs than proxy validation.

The numbers above are seeds. Compute paired standard errors from within-replication differences across 100 fits. Validation sizes and methods share random paths. Never pool their rows as independent observations. The simulations do not establish operational safety or estimate a production throughput gain.

### Regeneration

The following commands replace CSV files in this checkout and rebuild the vector figures. Use a clean copy to compare runs. The elapsed times in separate.csv are machine dependent.

~~~sh
make simulations PYTHON=.venv/bin/python
make check PYTHON=.venv/bin/python
make figures PYTHON=.venv/bin/python
make paper
~~~

The figure generator uses ReportLab and TeX Live’s Open Sans fonts. The supplied figures suffice for a normal paper build.

## Optional trace reconstruction

Use the [Helios archive](https://github.com/S-Lab-System-Group/HeliosData/blob/master/data.zip) with SHA-256 `3d22a5f6c0ae669e2fcbfe4200fa9c48664507bc397c677bad8f085222c032ac`. The raw archive is excluded.

~~~sh
.venv/bin/python checks/trace_states.py /path/to/data.zip
.venv/bin/python checks/release_gaps.py /path/to/data.zip
make check PYTHON=.venv/bin/python
~~~

The second script compares its reconstruction with the first script’s aggregate counts. The verification step builds the table rows in the build directory and compares them with [the published rows](../trace_rows.tex). Shared waits, unknown placement and eligibility, and the frozen completion-time assumption limit what the trace can identify.

For the new trace analyses, follow the [Helios replay instructions](../trace-validation/replay/README.md#reproduce) and the [MIT Supercloud protocol](../trace-validation/external/README.md#reproduction-and-coverage). The repository contains only scripts and derived aggregates. The public data providers retain their own license terms.
