# How to test a protected GPU start

**Proposed protocol.** No live experiment was run. The 1% budget for delays over 30 seconds follows the paper’s simulation setting. A cluster operator would have to select an appropriate service target before use. The first deliverable from a cluster partner should be a count of eligible independent opportunities per week, including decisions to leave the GPU idle. Even a large start log may contain too few opportunities for a useful safety test.

## Decision before launch

1. **Reconstruct both openings in one isolated pool.** Freeze the rules for when the protected job fits with and without the spare. Establish that once a placement opens it stays available. On held-idle decisions verify that first feasibility coincides with the modeled opening. Distinguish scheduling latency. Check that cleanup, power sharing and the protected job itself do not alter the release path needed for the alternative opening. If they do, use an identified bound or switch to the deadline endpoint below.
2. **Start with one extra.** Before allowing a second, count how often the first ends before the opening with another compatible job actually ready to launch. Include the zero and idle decisions in the original opportunity count. Log the intervening events and handoff latency. Additional progress signals and gaps can invalidate the comparison to the paper’s restricted oracle. A one-launch test checks the mechanism. Testing the value of adaptation requires at least two opportunities to launch.
3. **Check precision before committing to a policy trial.** Estimate independent volume, support, workload shifts and variation in paired gains on a separate pilot. At 4,000 episodes per policy with a one-sided 1% test level, a true 0.8% risk passes the 1% ceiling only about 12.2% of the time. A conservative work allowance of 11.516 seconds on the synthetic 240-second scale would hide the smaller planning gains. Select a justified horizon, a meaningful gain threshold and a valid variance-sensitive test before looking at the holdout.
4. **Keep an operational baseline.** Record the native rule including placement, vetoes, overhead and service failures. Assess the full queue in a separate study if throughput is the goal.

## What to count

Enroll once at the **first** eligible dispatcher decision for each protected request. Resolve simultaneous candidates by a fixed priority rule. Freeze the pool, hardware, scheduler version, workload stratum, width and cap before testing. Require a runnable protected job needing any `d ≥ 2` compatible GPUs, exactly `d−1` free, at least two busy units, exclusive protection of `d−2` free units and one spare for serial nonpreemptive extras. Verify that a single additional unit suffices after accounting for CPU, RAM, fabric, placement and reservations. Define a feasible ordered supply of up to `K` single-GPU jobs. If supply can run out, specify forced stopping and report it as a policy extension. Never condition enrollment on a later launch, repeated handoff, release gap, eventual completion or wait length.

Use elapsed seconds from enrollment. Let `T0` denote the start under *holding the spare idle* and `Tπ` the start under the tested policy, with the same protected priority and tie handling. Distinguish scheduler allocation from first execution and use one prespecified start event across arms. For the paper's instantaneous model that event is resource feasibility. Report actual dispatch and execution latency separately.

* Primary safety is `P(Tπ > T0 + 30 s)` over all enrolled episodes, including policy randomization and stops. Exactly 30 seconds passes. Count at most one breach per protected request. Also report any added wait, tail severity, aborts and subgroup denominators.
* Primary value is expected extra GPU-seconds **before the idle opening**. With instantaneous handoffs use `W = min(sum of launched durations, A)`, with zero on a stop before launch. With gaps sum actual execution intervals intersected with `[0,T0)` for a field analogue. Report productive completions, failures and overhead separately. Occupancy can include wasted work.
* For an invariant pair of first two incumbent **unit** releases `A ≤ B` with `T0=A`, a launch interval `[s,e)` can breach only if `s < A`, `e > A+30` and `B > A+30`, jointly sufficient in the paper's model. Multiple units released together count separately. Stop before launching on a tie at A. A wide release gap alone does not establish a breach.

The [Helios schema](https://github.com/S-Lab-System-Group/HeliosData#schema-and-description) gives submission, start, termination, outcome and resource fields. It omits the decision snapshot, actions declined and their counterfactual durations. [Slurm's scheduling guide](https://slurm.schedmd.com/sched_config.html) explains why priority, time limits, reservations and resource constraints matter. A matching historical start could have served a different queue decision. Reusing its duration in an earlier slot assumes that moving it leaves service unchanged. A deterministic log that always stops in a state gives no observations of continuation there. Statistical weighting cannot repair zero support.

## The counterfactual problem

Random allocation identifies differences in mean start time under suitable isolation. Marginal start distributions alone cannot identify the probability that **the same** request loses more than 30 seconds. For example, let idle starts be equally likely at seconds 1 through 200 and policy starts at 32 through 231. Pairing equal ranks gives 31 seconds added everywhere. Pair idle second 1 with 231 and every other idle second with its value plus 30. The same arm distributions now imply only one breach in 200. Neither pairing accelerates any request. See [Lee on treatment effect distributions](https://arxiv.org/abs/2108.00723).

Choose an attainable claim before collecting outcomes.

| Evidence | Analysis it supports |
|---|---|
| A controlled slice with exogenous incumbent releases and immediate protected dispatch | Directly observe `A=T0` even on treated episodes. Score realized safety and value. Controlled workloads with scripted releases test the scheduler in that workload only. |
| A defensible per-episode lower bound `L ≤ T0` | Count `Tπ > L+30` as a possible breach. Its probability upper-bounds causal risk. For value bracket service with `[0,L)` and `[0,U)` if `T0 ≤ U` is also established. Use the candidate's lower and comparator's upper service for a conservative gain. |
| No invariant opening or informative bound | Before assignment record a fixed deadline or reservation `D`. Compare `P(Tπ > D+30)`, mean waits and service before D across randomized arms. Label this as deadline performance. A forecast can be wrong even in an idle arm. |

For sensitivity let `Aπ` be the first release observed under treatment. If `P(Aπ−T0>c) ≤ q`, then causal risk is at most `P(Tπ>Aπ+30−c)+q` by a union bound. Report the largest tolerable q for each prespecified c after applying the statistical upper limit. A 0.8% upper limit on the first term leaves 0.2 percentage points for q. Treat c and q as assumptions unless physically guaranteed or separately bounded with confidence allocated to both terms. Similar release histograms in two arms cannot establish a bound on individual shifts.

## Minimum shadow log

Record an immutable event stream with pseudonymous keys, event sequence, monotonic timestamp, cross-host clock error and an enrollment snapshot hash. Keep actions and outcomes in separate tables so the controller sees only past information.

| When | Required fields |
|---|---|
| Every scheduling opportunity, including rejections and idle decisions | Pool, partition, scheduler/configuration version, queue order and priority, target and attempt IDs, eligibility flags and rejection reasons, width, feasible placements, free and reserved unit IDs, complete incumbent allocations with ages and widths, resource limits, incumbent and target constraints, and pre-action reservation. |
| Before the first action and each continuation | Ordered eligible candidate IDs, class, enforced limits, placement, candidate scarcity, elapsed time, remaining cap, observed completions, frozen model hash, randomized arm and assignment probability, mixture component drawn once, seed, proposed action per policy on the observed history, actual action and veto reason. |
| Through resolution | Per-unit release and reuse events, extra dispatch, execution and finish times, target feasible, allocated and executing times, cancellations, preemptions, failures, retries, capacity changes, reservation moves, interference telemetry, incomplete follow-up and reason. Track original units through B even when the target starts at A. |

First replay the actual dispatcher in read-only mode. Reconcile all counted units, tie order, decisions and reservation changes against its event log. Stop a shadow path at its first unsupported action or missing outcome. A shadow recommendation cannot reveal how long an unlaunched extra would have run. Complete paired policy replay requires a common ordered path of potential durations available through every policy's stopping point, plus an invariant opening and appropriate timing. Drawing extras from a historical class instead yields a model experiment. Observing only the executed policy's outcomes is sufficient for direct on-policy scoring if the opening is identified.

## From logging to a prospective test

1. **Audit availability.** Publish a flow table from unique protected requests through each eligibility filter, independent sampling units and resolved outcomes. Estimate calendar time from the observed rate after these filters and arm allocation. Keep right-censored, cancelled and ambiguous cases in the audit. Count unresolved safety outcomes as breaches for an upper analysis and bound missing work by the full allowed range. Report optimistic bounds too. If timestamp uncertainty straddles the threshold, use the worst ordering. Missing eligibility records can invalidate the denominator entirely.
2. **Fit, calibrate, test in that order.** Split by enrollment time, allowing prior outcomes to mature before fitting. Group shared jobs, retries, overlapping resource windows and related workload bursts. Purge groups spanning splits and quantify exclusions. For the learning assumptions use intact matched release pairs within a fixed state and independently sampled complete extras with verified support. Never clip long jobs or assume failed or cancelled durations are successful completions. Direct scoring of a frozen policy on representative independent episodes does not require independent durations within an episode. Testing the paper’s learning rates would require independent repetitions of the entire fitting procedure at several history sizes.
3. **Freeze fair competitors.** Give the dynamic program, randomized fixed counts and one-step pricing the same information, cap, eligible ordering, fitting data, calibration budget and risk ceiling. Optimize the local baseline over price **and cap**, allowing mixtures. Give all methods the option to stop. Compare equal menu sizes and calibration procedures to isolate planning. Add the site's real reservation rule with actual limits, placement and dispatch costs as an operational reference. Report how often the methods disagree and any safety slack. If they coincide at the first action, the second decision can reveal whether planning helps. Keep the comparison unconditional over the original cohort. A method that cannot clear the ceiling supplies no certified benchmark at that budget.
4. **Test isolation in an approved experimental pool.** Randomize idle versus extra service on matched controlled workloads. Check CPU, storage, network, power, memory contention, cleanup latency, placement and incumbent release shifts. Prespecify equivalence tolerances. A material shift or unidentified interference rules out assuming unchanged releases. Avoid overlapping experiments sharing a protected request, devices, queue or bottleneck. Reset or drain between isolated trials. In a subsequent approved experiment randomize complete policies once per episode before decisions, preserving positive arm probabilities. Include vetoes and fallback actions in the assigned arm. Never count several launches or simulated random seeds as independent trials.
5. **Hold the line operationally.** Fail closed on stale state, missing instrumentation, changed priority, unsupported placement or exhausted launch cap. Never launch after A. Stop admitting new extras on a reservation conflict or severe delay, drain already running jobs safely and review the event. An emergency stop precludes declaring success from a favorable early look. A statistical 1% limit provides no deterministic maximum delay. Version changes and distribution drift trigger a new audit and fresh calibration.

## How much evidence?

The following is **study planning**, with no trace rows treated as trials. For one prespecified policy at a fixed sample size with independent identically distributed Bernoulli outcomes, the one-sided [Clopper–Pearson](https://doi.org/10.1093/biomet/26.4.404) upper limit for x breaches in n trials is `BetaQuantile(1−α, x+1, n−x)` for x below n and 1 otherwise. With zero breaches it equals `1−α^(1/n)`. Pass only if this bound is at most 1%.

| One-sided α per claim | Fewest episodes with zero breaches | Largest passing count in 4,000 | First n with ≥80% power at true 0.5% | At true 0.8% |
|---|---:|---:|---:|---:|
| 0.05 | 299 | 29 | 1,941 | 13,955 |
| 0.01 | 459 | 25 | 3,052 | 22,770 |

At 299 episodes and α=0.05, a true risk of 0.5% gives only 22.3% probability of passing. Power at exactly the boundary is at most α. Choose safety slack during calibration. For each n the passing count k is the largest integer with `BinomialCDF(k,n,.01) ≤ α`. Power at p is `BinomialCDF(k,n,p)`. It jumps as k changes, so recheck the actual planned n. These are marginal power calculations per policy. Joint success, work precision, attrition and extra randomized arms can require substantially more data.

One concrete 95% familywise design assigns α=0.01 to each of three safety bounds and two one-sided work comparisons against counts and local pricing. A claim against the native scheduler requires adding it to the family or a separate prespecified test. Require all relevant safety bounds to pass and both gain lower bounds to exceed a prespecified practical margin in GPU-seconds per opportunity. Derive that margin from measured overhead and eligible volume. Report inconclusive comparisons even when the point estimate favors planning.

For independent paired paths with `0 ≤ W ≤ H`, a conservative [Hoeffding](https://doi.org/10.1080/01621459.1963.10500830) lower bound subtracts `H sqrt(2 log(1/α)/n)` from the mean paired gain. With 4,000 pairs and H=240 seconds this costs 11.516 seconds at α=0.01. For independent randomized arms subtract `H sqrt(log(1/α)(1/nπ+1/nb)/2)` from their mean difference. H must be justified in advance. Use a prespecified bounded service horizon if needed and name the changed endpoint. Plan precision using pilot variation and a prespecified variance-sensitive method if this conservative bound cannot resolve the useful difference.

### Correlation and drift

Report unique jobs, opportunities, disjoint groups and counts by pool, week and policy. Do not put a heuristic effective sample size into a binomial interval. One randomly sampled eligible episode per independent identically distributed block targets an average over blocks, which differs from a per-request average when volume varies. A representative per-request design must account for block size. For exploratory estimates resample whole independent groups, preserve policy pairing and show results by calendar period, workload mix and hardware. Sparse groups and zero observed events make bootstrap tail claims especially fragile.

A separate sequential diagnostic can cover dependent, resolving-in-order episodes. Let `Yᵢ` be the breach indicator and `pᵢ` its conditional mean given prior resolved history. Fix `λ=log 2`, `c=1−exp(−λ)` before observing outcomes. With probability at least `1−α`, at every n the average of these **past conditional risks** is at most

```
min(1, (λ sum(Yᵢ) + log(1/α)) / (c n)).
```

Indeed the conditional mean of `exp(c pᵢ−λ Yᵢ)` is `exp(c pᵢ)(1−c pᵢ) ≤ 1`. Apply [Ville's inequality](https://arxiv.org/abs/1808.03204) to the product. At α=0.01 and n=4,000 at most 22 breaches clear 1% by this diagnostic. The bound gives no prediction for a changed workload or an unobserved counterfactual. Allocate additional confidence if using it for another formal claim.

## A separate throughput study

Repeated decisions can change future queues, eligibility, arrivals, retries and placement. Avoid comparing throughput only among post-treatment eligible jobs. Randomize entire isolated queues or pools to frozen policies, including the native scheduler. If necessary, randomize long time blocks with pilot-justified carryover bounds, prespecified washout and sensitivity to longer carryover. If backlog never clears, prefer parallel pools. Use inference at the assignment unit, following the design principles of [Bojinov, Simchi-Levi and Zhao](https://arxiv.org/abs/2009.00148).

Compare completed useful work per available GPU-hour at matched offered load, reporting job mix, completed jobs by class, failures, backlog change, tail waits, fairness and protected deadline breaches for all arrivals. Follow arrival cohorts through a fixed horizon and account for unfinished work. A finite trial supports a claim for the tested loads and period. It cannot establish queue stability in general.

## Reproduce the calculations

Run `python3 planning.py` in this directory with NumPy and SciPy. It scans every n through 50,000, checks the exact binomial thresholds, verifies the counterexample and propagates binomial count probabilities through the sequential boundary. The probability of ever clearing that diagnostic by 4,000 observations at constant independent 1% risk is approximately 0.007675 for α=0.01.
