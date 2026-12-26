# Can a backfill policy protect a real job?

[Paper](../paper.pdf) · [Helios replay](replay/README.md) · [MIT Supercloud study](external/README.md#full-mit-accounting-check) · [Prospective protocol](design/README.md)

We use two public traces to check which scheduling decisions can be reconstructed. Neither records what would have happened to the same waiting job if the spare had stayed idle. A prospective test should measure that baseline before comparing repeated launches.

## What the result gives an operator

A waiting job is one worker short. A free worker could take smaller jobs. Record the time **A** when the waiting job could start with that worker available, and **B** when it could start without the worker. With interchangeable workers these are the first two incumbent releases. With a placement constraint they can differ from those two releases.

If a small job is still running at A and ends at E, the waiting job starts at the earlier of E and B. Otherwise it starts at A. For a 30-second allowance there is a breach exactly when both E and B exceed A + 30 on a crossing. The controller can learn a sequence of decisions with one probability limit for the whole wait. It counts only work done before A. The limit averages over fresh opportunities and any randomization by the policy.

The strongest learning result separates the amount of history needed about the openings from the number of small jobs the scheduler can try. More attempts require more small-job duration samples. The sufficient number of independent opening pairs has no dependence on that cap. This is a worst-case learning result under the paper's assumptions. The sufficient constants can be large. It does not predict fleet throughput or guarantee each job an on-time start.

## Evidence and decisions

| Question | Finding | Consequence |
|---|---|---|
| Can we observe a sequence of dispatches? | [Helios](replay/README.md) has 456 maximal sequences with at least two immediate launches. Under the earliest-submitted witness rule, they map to 123 distinct waits. Ten account for 254 sequences. | A launch is an unsuitable unit for independent validation. Enroll once per protected request, then account for clustering. |
| Can we reconstruct availability and start times? | Of those 456, 11 show every extra submitted strictly before its own launch. 79 stay on the same day with no competing start before the modeled start. Zero meet both checks. Across all 19,126 sequences including singletons, 2,325 selected targets started at the modeled time. [Audit](replay/concentration.csv) · [Scores](replay/scores.csv) | Same-second submissions may be valid, and other scheduler constraints are unobserved. Use the discrepancy as a check on the model. |
| Does physical placement matter? | [MIT Supercloud](external/README.md#full-mit-accounting-check) has 12,378 screened two-Volta waits after eligibility. Repeated distinct start times of later one-Volta submissions occur in 5,908 waits within a partition, 533 on the eventual node and 205 on that node with flag exactly 8. | Verify the eligible nodes and device assignments at decision time. The observed node and flags do not identify a protected reservation. This is a different screen from Helios. |
| Can we estimate the chance of a delay over 30 seconds? | The same randomized arm distributions can support either 0.5% or 100% causal breaches. The [counterexample](design/README.md#the-counterfactual-problem) is checked in [code](design/planning.py). | Identify the opening under idling on each episode, or use a defensible bound. A deadline recorded before assignment is a useful alternative endpoint. |

The Helios analysis retains all observed terminal states. It assumes release before dispatch inside the same recorded second and uses daily capacity. The MIT accounting file contains 395,914 rows, fewer than the 460,497 jobs in its release description. The discrepancy remains unresolved. Both analyses use observed-file denominators only. Neither provides a causal effect estimate. Raw records are excluded here.

## Proposed study

1. **Shadow the actual scheduler.** In one pool record every first eligible decision including idling. Capture the chosen target, available resources, placement and reservations, every eligible extra, priority, precise order, actual launches, two opening times and start outcomes. Reconcile the event stream with the production decisions. Stop a simulated trajectory when a required action or outcome is unsupported.
2. **Verify the idle opening.** In a controlled slice, compare the modeled opening to observed idle starts. Check whether launch, cleanup or the protected job itself changes incumbent release times. An unobserved idle start prevents a paired causal claim unless there is a valid bound. Verify supply and dispatch gaps at the next decision before extending beyond one launch.
3. **Evaluate frozen policies.** Keep fitting, calibration and holdout cohorts disjoint by time and shared resources. Freeze a fixed-count mixture, one-step rule, planned rule and native scheduler. Use equal information and calibration budgets. Compare actual service before the opening, useful completions, any delay, excess delay, failures and overhead. Preserve the denominator of eligible requests including skipped launches.
4. **Plan for rare events.** For one fixed policy, one-sided 95% confidence and independent identical trials, 299 zero-breach episodes first clear 1%. If true risk is 0.5%, passing at that size has only 22.3% probability. The first sample size with at least 80% power is 1,941. If true risk is 0.8%, it is 13,955. Recalculate for the planned sample size, multiple comparisons, missing outcomes and dependence. These are safety test sizes, separate from learning requirements.
5. **Reserve throughput claims for a separate test.** Compare entire isolated queues with the same offered load. Measure completions by job class, failures, backlog, wait distributions and fairness. The protected-start theorem only values a single interval.

The proposed study has not been run. The paper describes the role of AI in the research and internal reviews.

## Reproduction

- [Helios protocol, archive hash and commands](replay/README.md#reproduce) · [Hu et al.](https://doi.org/10.1145/3458817.3476223) · [Helios data](https://github.com/S-Lab-System-Group/HeliosData)
- [MIT full-file protocol and checks](external/README.md#reproduction-and-coverage) · [Samsi et al.](https://arxiv.org/abs/2108.02037) · [dataset registry](https://registry.opendata.aws/dcc/)
- [Exact sample and power calculations](design/planning.py) · [finite placement check](../checks/openings.py)
