# What Helios can test about one spare GPU

**Use Helios to check release accounting and measure the opportunity for a prospective study.** The logs contain immediate handoffs. They give little evidence for a queue of extras available at the initial decision. They cannot measure the delay caused by launching one of those extras.

This replay extends the [paper's trace screen](../../paper.md#sec-scope) and reproduces the [original release counts](../../checks/release_gaps.csv). It uses the mixed-width, residual-release formulation.

## Findings

Across 1,580,464 GPU records, 85,088 jobs requesting at least two GPUs waited. Of these, 3,314 had a match and 269 had an immediate handoff. The same launch can match several waits. Counting distinct single-GPU launches gives 20,376 matches and 1,250 immediate handoff links. Of the latter, 593 start with an incumbent release gap over 30 seconds. [Counts per cluster](flow.csv)

The links form **456 chains with two or more launches** and 18,670 singletons. The multi-launch chains contain 1,706 launches, with at most 53 in one chain. Each of the 19,126 chain heads defines a starting point. Only **19** heads have a two-GPU target and exclusively single-GPU incumbents. Even there, the incumbents have already been running.

| Sample and scoring rule | Starting points | B − A > 30 s | Pre-opening GPU-seconds | D > 0 | D > 30 s |
|---|---:|---:|---:|---:|---:|
| Each distinct launch, one extra | 20,376 | 4,958 | 3,684,845 | 8,020 | 2,515 |
| First match per wait, deduplicated, one extra | 1,824 | 677 | 1,047,039 | 537 | 330 |
| All heads, one extra | 19,126 | 4,365 | 3,532,658 | 7,896 | 2,431 |
| All heads, observed prefix | 19,126 | 4,365 | 3,684,845 | 8,020 | 2,515 |
| Multi-launch heads, one extra | 456 | 168 | 61,953 | 0 | 0 |
| Multi-launch heads, observed prefix | 456 | 168 | 214,140 | 124 | 84 |

The last three columns are **pathwise scores under frozen releases**. The first extra in every multi-launch chain ends before A by construction. Crediting the remaining launches adds 152,187 pre-opening GPU-seconds and 84 modeled breaches over 30 seconds. These are sums on selected paths. They cannot estimate the benefit or risk of deploying a policy. Totals for the observed prefixes agree with scoring every launch separately because the prefixes partition the launches and only the last extra can run past A.

**Timing check.** Compare the earliest-submitted target matching the entire prefix with the modeled start T for that prefix. Break submission ties by original file order. Among 19,126 heads, 2,325 targets started at T, 16,801 started later and none earlier. Only 6,130 were within 30 seconds. The median logged start minus T was +1,057 seconds. Even in the strict subset below, only 26 of 167 started at T. T is an opening under an isolated capacity model. Elapsed time between T and the logged start may reflect other launches, placement, CPU requirements, scheduling or changes to capacity. It cannot identify extra-induced delay.

## How many different targets are represented?

The [concentration audit](concentration.csv) keys each selected target by physical cluster, virtual cluster and input row. The earliest submitted common witness wins, breaking ties by input order. Across 19,126 heads this selects 1,869 distinct rows. The largest contributes 2,366 heads and the top ten contribute 8,458. For the 456 multi-launch heads the corresponding counts are 123, 57 and 254. Multiple targets are possible at 272 multi-launch heads. In 418, the first extra has the same submission and launch second. These are counts of selected witnesses. The 3,314 matching waits include every possible witness.

Only 83 of the 2,515 heads with a modeled breach over 30 seconds have the selected target's logged start exactly at the modeled opening under the extra sequence. Among the 84 such multi-launch heads, five agree. This quantifies the limitations of the isolated capacity model. It does not assign responsibility for a delay.

## Construction

1. Within each physical cluster and virtual cluster (VC), retain positive GPU requests across all terminal states. Use the recorded submission, start and end timestamps at second resolution. Each job is assumed to occupy its full requested width continuously on its half-open execution interval. The [Helios schema](https://github.com/S-Lab-System-Group/HeliosData#schema-and-description) provides daily VC capacities and termination states. [Hu et al., SC 2021, §§2.1–2.3](https://tonyhao.xyz/data/SC_21.pdf#page=3) describe queueing, placement and dynamically configured VCs.
2. A match is a one-GPU job that starts alone at time t, submitted strictly after the target's submission, with t strictly before the target's recorded start. For target width d ≥ 2 require at least two incumbent GPU units busy and exactly d − 1 free. Subtract the widths of jobs with start < t < end from the day's VC capacity. This orders releases before starts within a second. The target need only be waiting in the logs. Actual eligibility and a reservation are unobserved. First-per-wait takes the earliest match of each matching wait, then deduplicates launches.
3. At a match take A and B to be the earliest two absolute incumbent end times counted once per GPU unit, including ties. Join consecutive GPU starts on the same day if both match the same target, the first extra ends exactly at the next start, and this start is strictly before A. This excludes every intervening incumbent completion. Follow all such links to form maximal prefixes. Verify that the whole prefix has a common target and invariant A and B. Never splice across a gap or supply a missing extra.
4. Freeze the incumbents, reserve d − 2 free GPUs for the target, and use the remaining spare for either the first extra or the entire observed prefix. Exclude subsequent competing starts from the model. If E is the recorded end of the last included extra, the modeled values are

   `W = min(E, A) − t` GPU-seconds, `D = max(0, min(B, E) − A)` seconds and `T = A + D`.

   E is an actual launch's end, never the end of a virtual job started after A. Credit only pre-A service, including partial service. A tie at A causes zero delay. A strict breach requires **both** B and E to exceed A + 30. Work measures allocation time, including failed and cancelled jobs. It does not measure useful training progress.

## Sensitivity and interpretation

- Of the 456 multi-launch prefixes, **79** have no GPU start outside the prefix strictly between the head and T and stay on the same date through T. **11** have every extra submitted strictly before its own launch. **Zero** satisfy both conditions. The intersection across all heads gives 167 singletons with 60 positive delays and 15 over 30 seconds. A same-second submission may be entirely valid. This check probes how much the evidence depends on that ambiguity.
- Just **one** multi-launch prefix has every extra submitted strictly before the head, or **seven** if the head second is allowed. This probes a pre-existing backlog. The theory needs an available extra at each decision, which does not require that the entire list was queued at time zero.
- Restricting the strict subset to successful extras yields 99 starts and 11 modeled breaches over 30 seconds. Filtering on success uses future information. Incumbents and capacity accounting always include every terminal state.
- A single wait can span multiple heads. Chains can share releases, users and conditions. The observed prefix length depends on later events. No row is an independent validation trial, and neither the observed prefix nor the strict filter defines a causal dispatch rule.

[Score table](scores.csv) reports combined and nonempty site rows. `starts` counts starting points, `tied` counts A = B and `gap30` counts B − A > 30. Unprefixed work and delay columns score the first launch. `launches` and `max_launches` summarize prefix lengths. Prefix work and delay columns score the entire prefix. Work columns give sums unless marked median. The target columns compare logged start against prefix T, with `within30` inclusive. Blank cells indicate an inapplicable measure or an undefined median or maximum.

Sample suffixes `ready` and `by_head` use strict and inclusive submission cutoffs at the head. `queued` uses strict submission before each launch. `quiet` excludes other GPU starts before T, `day` requires T on the head date, and `strict` combines quiet, day and queued. `completed` filters all prefix extras. `d2`, `d8` and `singles` restrict target width or incumbent widths. `unique` requires a single common target. `oldest` requires that the chosen target has the earliest submission time among all GPU jobs starting after the head within the VC, allowing ties. These subsets overlap.

## Practical next test

Instrument one VC at actual reservation decisions, including decisions to leave the GPU idle. Record the eligible target, binding resources, placement, reserved units, incumbent ages and widths, candidate queue before each dispatch, exact event order, two incumbent unit releases and target start. Start with a fixed cap of one launch. First check whether the protected target can actually start at A on idle paths and whether resource constraints explain discrepancies. Require measured availability at subsequent decision times before attempting multiple launches.

A shadow run can check feasibility and timing. For a causal comparison, randomize idle versus one launch on eligible isolated episodes with operator approval and independent interference controls. Report work, target start distributions and any changes in incumbent releases by arm. Randomization alone does not reveal both potential starts on the same episode. A per-episode breach relative to the no-launch opening still needs an invariant release baseline or a justified paired experiment. Reserve independent holdout data by configuration before testing a learned rule.

## Reproduce

Use the [SenseTime Helios release](https://github.com/S-Lab-System-Group/HeliosData/blob/master/data.zip) under [CC BY 4.0](https://github.com/S-Lab-System-Group/HeliosData/blob/master/LICENSE.txt). The CSVs here are derived aggregates. Cite [Qinghao Hu et al., *Characterization and Prediction of Deep Learning Workloads in Large-Scale GPU Datacenters*, SC 2021](https://doi.org/10.1145/3458817.3476223). The archive used here has SHA-256 `3d22a5f6c0ae669e2fcbfe4200fa9c48664507bc397c677bad8f085222c032ac`.

Run from this directory with Python 3.11, NumPy 1.24.2 and pandas 1.5.3.

```sh
python3 -B -m unittest -v test_helios_replay.py
python3 -B helios_replay.py /path/to/data.zip
```

The script reads the archive in memory, checks the aggregate match and handoff counts and writes only `flow.csv`, `scores.csv` and `concentration.csv`. Use `--output /path/to/directory` for a separate run. Tests include ties, exact thresholds, overlapping target waits and 100 generated comparisons against direct enumeration.
