# Which public trace can test the backfilling model?

**Start with MIT Supercloud for an independent check of waiting and dispatch. Use Philly to check physical GPU reuse.** None of the four public schemas below identifies which pending job a launch was meant to protect, or records how that same wait would have ended with the spare left idle. Those gaps limit what the comparison can establish.

## Ranked by what can be reconstructed

We examined the full MIT accounting file. For the other releases we checked the publishers' schemas and download instructions. Archive availability and completeness remain unverified.

| Rank and access | Clock, placement and service | Wait and scheduler evidence |
|---|---|---|
| 1 · [MIT Supercloud 202201, public S3](https://registry.opendata.aws/dcc/) | [Slurm accounting](https://mit-supercloud-dataset.s3.amazonaws.com/datacenter-challenge/202201/slurm-log.csv) has integer seconds, node lists, requested and allocated resources, start, end, suspension and state. [Tables III and V](https://arxiv.org/pdf/2108.02037#page=4) describe placement and separate GPU-index telemetry. Check the latter before asserting device reuse. | [Table III](https://arxiv.org/pdf/2108.02037#page=4) distinguishes submission and eligibility, lists time limit and partition, and defines priority **at start**. The flags may distinguish the dispatching scheduler. Neither this priority nor eligibility recovers the earlier queue order, node feasibility or expected start schedule. |
| 2 · [Microsoft Philly, 0.98 GB archive](https://github.com/msr-fiddle/philly-traces#trace-details) | [Job JSON](https://github.com/msr-fiddle/philly-traces#cluster_job_log) gives second-formatted submission and attempt boundaries, server and device IDs per attempt, virtual cluster and outcome. Handle missing attempts, unfinished records and retries. Use attempt duration for occupancy. A gap in this workload subset cannot establish idleness. | [The authors](https://www.usenix.org/system/files/atc19-jeon.pdf#page=6) describe quota and locality delays. The [schema](https://github.com/msr-fiddle/philly-traces#schema) permits a submission-order screen and same-device sequences, without a distinct eligibility time, reservation or dispatch flag. Width from placements is retrospective. |
| 3 · [Alibaba PAI 2020, separate archives and checksums](https://github.com/alibaba/clusterdata/blob/master/cluster-trace-gpu-v2020/README.md#2-data-files-in-the-trace) | [Task and instance tables](https://github.com/alibaba/clusterdata/blob/master/cluster-trace-gpu-v2020/README.md#pai_task_table) have shifted seconds, instance counts, GPU percentages per instance, type, machine and launch/end times. [Sensors](https://github.com/alibaba/clusterdata/blob/master/cluster-trace-gpu-v2020/README.md#pai_sensor_table) include device names. Restrict to matched whole-GPU instances with aligned starts and ends for rigid-job replay. | [Job start means submission](https://github.com/alibaba/clusterdata/blob/master/cluster-trace-gpu-v2020/README.md#pai_job_table). Earliest task launch measures a wait proxy. A first task could be CPU-only. [Heterogeneity and CPU constraints](https://www.usenix.org/conference/nsdi22/presentation/weng) complicate placement. No eligible time, backfill designation or protected start is specified. |
| 4 · [Alibaba ASI 2026, four external ZIP files](https://github.com/alibaba/clusterdata/blob/master/cluster-trace-gpu-v2026/docs/data_download.md) | [Hourly pod and server tables](https://github.com/alibaba/clusterdata/blob/master/cluster-trace-gpu-v2026/docs/schema.md) give topology, GPU requests and states. Execution durations derive from observed samples. Useful for workload mix and heterogeneity. | [Priority buckets and optional scheduling delays in seconds](https://github.com/alibaba/clusterdata/blob/master/cluster-trace-gpu-v2026/docs/schema.md) do not supply second-level release events, eligibility, protected waits or a launch decision history. Unsuitable for ordering crossings of a 30-second delay threshold. |

## MIT Supercloud schema checks

We accessed [Samsi et al., *The MIT Supercloud Dataset*, HPEC 2021](https://doi.org/10.1109/HPEC49654.2021.9622850) via the [AWS registry](https://registry.opendata.aws/dcc/) on 26 December 2026. The [release](https://mit-supercloud-dataset.s3.amazonaws.com/datacenter-challenge/202201/README.md) includes GPU monitoring at 100 ms. The [license](https://mit-supercloud-dataset.s3.amazonaws.com/datacenter-challenge/202201/LICENSE) is CC BY-NC-ND 4.0. This directory contains code and aggregate checks only.

Run `python3 check_mit.py` here, or pass an existing local copy of `slurm-log.csv` as the sole argument. The [script](check_mit.py) requests two 1 MiB ranges of the [103,165,427-byte CSV](https://mit-supercloud-dataset.s3.amazonaws.com/datacenter-challenge/202201/slurm-log.csv), verifies the response ranges and SHA-256 digests, removes partial lines and checks the 29-column schema.

| Byte offset | Rows | Empty `gres_used` | Volta requests | Same allocated count | One Volta requested, flags = 8 | Two Voltas requested and allocated on one node, positive eligible wait |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 4,170 | 4,170 | 0 | 0 | 0 | 0 |
| 51,582,713 | 4,119 | 4,119 | 638 | 634 | 177 | 102 |

These [slice counts](check_mit.py) use [MIT's resource mapping](https://mit-supercloud-dataset.s3.amazonaws.com/datacenter-challenge/202201/tres-mapping.txt) on `tres_req` and `tres_alloc` (1002 for Volta, 1001 for Tesla). The last column requires positive submission time and `submit ≤ eligible < start < end`. The last two columns count separate groups. The slice check does no event matching. The different slices illustrate why these counts cannot estimate prevalence.

[Slurm 21.08 source](https://github.com/SchedMD/slurm/blob/slurm-21-08-8-2/slurm/slurmdb.h#L162-L168) assigns scheduling bits 2, 4 and 8 to submission, main and backfill respectively. [Slurm accounting](https://slurm.schedmd.com/sacct.html#OPT_flags) describes the starter. Treat this decoding as provisional until MIT's Slurm version and export are confirmed. Even a confirmed backfill launch could have protected an unrelated job. [Slurm planning](https://slurm.schedmd.com/sched_config.html) involves expected future starts and reserved nodes that this CSV does not track.

## Full MIT accounting check

**205 eligible waits contained at least two distinct start seconds for later single-Volta jobs on the eventual target node with raw flag 8.** Of those, 184 contained an earlier single ending strictly before another began. This is evidence of sequential allocations on the same node. They might occupy different GPUs, have intervening gaps, or be unrelated to the waiting job. [Counts](mit_node.csv) · [MIT accounting source](https://mit-supercloud-dataset.s3.amazonaws.com/datacenter-challenge/202201/slurm-log.csv)

### Reproduction and coverage

Run from this directory with Python 3. No telemetry is needed. [The script](mit_waits.py) verifies the complete CSV's SHA-256 digest and writes three aggregate tables. An independent in-memory SQLite join reproduced both main rows below, including all four filters, and the 184 disjoint cases.

```sh
workdir=$(mktemp -d)
curl --fail --silent --show-error --output "$workdir/slurm-log.csv" \
  https://mit-supercloud-dataset.s3.amazonaws.com/datacenter-challenge/202201/slurm-log.csv
python3 mit_waits.py "$workdir/slurm-log.csv"
```

The [release description](https://mit-supercloud-dataset.s3.amazonaws.com/datacenter-challenge/202201/README.md) reports 460,497 jobs, including 98,177 GPU requests. The [accounting file audit](mit_audit.csv) found **395,914 distinct job IDs** and **98,176 GPU requests** using [MIT's TRES map](https://mit-supercloud-dataset.s3.amazonaws.com/datacenter-challenge/202201/tres-mapping.txt). The discrepancy is unexplained. No duplicate job IDs, reversed queue times, nonpositive service durations or reported suspensions appeared. That does not establish complete queue coverage or rule out hidden requeues. Keep every outcome. Arrays, shared jobs and repeated users make the records dependent.

[Sequential exclusions](mit_audit.csv) use Volta requests and require matching allocated width, a single requested node (TRES 4), one allocated node and a valid node list. Among 79,787 one-Volta requests, 1,682 failed allocation/type matching, leaving 78,105. Among 16,150 two-Volta requests, 55 failed matching and another 29 failed placement, leaving 16,066. No further rows failed time or suspension checks. Eligibility followed submission for 3,050 retained two-Volta jobs.

### Wait and launch definitions

For each target, require a positive wait from the chosen clock to its start. Count single-Volta jobs submitted strictly after the target's submission and starting **strictly inside** that wait in the same partition. The extra can start at its own submission. Count a target once if at least two distinct seconds qualify. The last column combines the raw flag and eventual-node restrictions on the same starts. [All counts and ties](mit_waits.csv) · [Definitions](mit_waits.py)

| Wait begins at | Positive waits | Same partition | Also flag 8 | Also same node | Both |
|---|---:|---:|---:|---:|---:|
| Submission | 13,173 | 5,986 | 4,484 | 559 | 220 |
| Eligibility | 12,378 | 5,908 | 4,408 | 533 | 205 |

[Requiring the extra's submission after eligibility too](mit_waits.csv) gives 5,906, 4,406, 533 and 205. Among the 12,378 eligible waits with both filters applied, 11,925 had zero qualifying seconds, 248 had one and 205 had multiple. In 70 of the 248, multiple launches all shared one second. Ties at window endpoints are excluded. Five rows in the whole file have raw flag 12, so an exact 8 filter is more specific than testing a bit. [Raw flags](mit_audit.csv)

### Physical limits

The [interval audit](mit_audit.csv) keeps every positive allocation including CPU-only jobs, using half-open intervals. Under the [paper's two-GPU description](https://arxiv.org/pdf/2108.02037#page=5), count Voltas directly on single-node jobs and assign two per node if a multi-node job fills every slot. Mark other positive multi-node splits unresolved (215 rows). In 47 rows the reported Volta total exceeds twice the node count. The identified assignments alone exceed two for 618,427 node-seconds. These are inconsistencies with the assumed accounting model. Neither overbooking nor physical capacity can be inferred from them.

[Excluding waits overlapping unresolved or above-two counts on the eventual node](mit_node.csv) leaves 12,335 eligible waits, 197 repeated under both filters and 176 with strictly disjoint singles. Also requiring the common raw array-task value 4294967294 on both roles leaves 8,981, 111 and 102. This is a sensitivity check on array coding. It cannot establish independence. No GPU telemetry or reservation history was checked.

## Beyond the accounting screen

Before simulating, verify node capacity, GPU placements, trace boundaries, missing intervals and concurrent CPU or memory demands. Then proceed only under explicit assumptions.

1. **Respect placement in a separate simulation.** Predefine a fixed set of at least two compatible two-GPU nodes, with exactly one slot free. Suppose the target requires both GPUs of one node. Let C be the residual time of the spare's companion and D the earliest time any other compatible node empties, computed as the minimum across nodes of the last incumbent end on each. With fixed releases and no competing arrivals, the opening with the spare idle is A = min(C,D). With that slot held indefinitely the opening is B = D. Thus an extra crossing A and ending at e gives T = min(e,B). When D ≤ C the extra cannot delay the target. This placement calculation differs from sorting individual releases across nodes. It is conditional on the assumed node set, which the eventual placement alone cannot establish.
2. **Test the policy under stated assumptions.** Split by time before fitting, calibration and final replay. Purge shared jobs and crossing intervals. Keep each incumbent configuration intact. Draw extras from disjoint single-GPU histories within a fixed class, explicitly imposing independence for the model experiment. Freeze policies before testing. Compare idle, fixed counts, local and planned policies with common calibration and shared paths. Use a walltime comparator only with verified limit units, finite limits and a declared forecast rule. Hide future ends, give the target ties, and report pre-opening occupied seconds, any delay, delay over 30 seconds and tail delay. Report variation across calendar blocks. Reused paths do not increase independent sample size.
3. **Set the field-test boundary.** A causal comparison needs contemporaneous candidate sets, queue rank, feasible nodes, expected starts, reservation changes, release events and a credible no-launch control. Validate whether launches change incumbent releases. Without these, report a descriptive overlap screen and model-based replay only. Do not infer the production policy's excess delay from observed start minus simulated A.
