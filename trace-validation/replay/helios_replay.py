# SPDX-License-Identifier: MIT
"""Audit observed single starts and contiguous same-second handoffs in Helios."""
import argparse
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile
from heapq import heappop, heappush

import numpy as np
import pandas as pd

DAY = 86400
SITES = ("Earth", "Saturn", "Uranus", "Venus")


def usage(s, e, w):
    """s is sorted. Include only incumbents that started before and end after t."""
    order = np.argsort(e)
    arrived = np.r_[0, w.cumsum()][s.searchsorted(s, "left")]
    left = np.r_[0, w[order].cumsum()][e[order].searchsorted(s, "right")]
    return arrived - left


def match(a, s, e, w, c):
    used = usage(s, e, w)
    solo = np.r_[True, np.diff(s) > 0] & np.r_[np.diff(s) > 0, True]
    singles = np.flatnonzero(solo & (w == 1) & (used >= 2))
    targets = np.flatnonzero((w >= 2) & (s > a))
    start = s[singles]
    lo = start.searchsorted(a[targets], "right")
    hi = start.searchsorted(s[targets], "left")
    free = c - used
    waits = defaultdict(set)
    first = set()
    for k in np.flatnonzero(lo < hi):
        t = targets[k]
        js = singles[lo[k]:hi[k]]
        hits = js[(a[js] > a[t]) & (free[js] == w[t]-1)]
        if len(hits):
            first.add(hits[0])
            for j in hits:
                waits[j].add(t)
    return waits, first, len(targets)


def releases(s, e, w, waits):
    """Compute paired absolute unit release times for every matching solo start."""
    active = []
    pair = {}
    for i, t in enumerate(s):
        while active and active[0] <= t:
            heappop(active)
        if i in waits:
            x = heappop(active)
            pair[i] = x, active[0]
            heappush(active, x)
        heappush(active, e[i])
        if w[i] > 1:  # more copies cannot affect the first two ranks
            heappush(active, e[i])
    return pair


def score(x, y, end, start):
    """Absolute timestamps, no launches at/after x. Partial service earns credit."""
    return min(x, end)-start, max(0, min(y, end)-x)


def audit(site, a, s, e, w, c, done):
    assert np.all((s >= a) & (e > s) & (w > 0))
    order = np.argsort(s, kind="stable")
    a, s, e, w, c, done = (v[order] for v in (a, s, e, w, c, done))
    waits, first, nwait = match(a, s, e, w, c)
    pair = releases(s, e, w, waits)
    edges = {}
    for i in waits:
        if (i+1 in waits and e[i] == s[i+1] < pair[i][0]
                and s[i]//DAY == s[i+1]//DAY):
            same = waits[i] & waits[i+1]
            if same:
                edges[i] = same
                assert pair[i] == pair[i+1]

    has_wide = usage(s, e, w*(w > 1)) > 0
    earliest_submit = np.minimum.accumulate(a[::-1])[::-1]
    heads = set(waits) - {i+1 for i in edges}
    counts = dict(site=site, gpu=len(s), waits=nwait,
                  matched_waits=len(set().union(*waits.values())),
                  starts=len(waits), gap30=sum(y-x > 30 for x,y in pair.values()),
                  handoff_waits=len(set().union(*edges.values())),
                  handoffs=len(edges),
                  handoff_gap30=sum(pair[i][1]-pair[i][0] > 30 for i in edges),
                  heads=len(heads))
    rows = []
    for i in sorted(waits):
        x, y = pair[i]
        j = i
        common = waits[i].copy()
        if i in heads:
            while j in edges:
                common &= edges[j]
                j += 1
            assert common
        # Oldest submitted matching witness, stable input order for submission ties.
        t = min(common, key=lambda k: (a[k], order[k]))
        work, delay = score(x, y, e[i], s[i])
        full, harm = score(x, y, e[j], s[i])
        until = x + harm
        assert s[j] < x <= y and work <= full and delay <= harm
        assert harm <= y-x and (harm > 30) == (e[j] > x+30 and y > x+30)
        clean = j+1 == len(s) or s[j+1] >= until
        rows.append(dict(site=site, head=i in heads, first=i in first, target=int(order[t]),
                         same_second=a[i]==s[i],
                         width=w[t], n=j-i+1, singles=not has_wide[i],
                         gap=y-x, work=work, delay=delay,
                         full=full, harm=harm, clean=clean,
                         oldest=a[t] == earliest_submit[i+1],
                         day=s[i]//DAY == until//DAY,
                         queued=(a[i:j+1] < s[i:j+1]).all(),
                         ready=(a[i:j+1] < s[i]).all(),
                         by_head=(a[i:j+1] <= s[i]).all(),
                         completed=done[i:j+1].all(),
                         offset=s[t]-until, unique=len(common)==1))
    assert sum(r['n'] for r in rows if r['head']) == len(waits)
    return rows, counts


def collect(archive):
    rows, totals = [], []
    with ZipFile(archive) as z:
        for site in SITES:
            prefix = f"data/{site}/cluster_"
            cap = pd.read_csv(z.open(prefix+"gpu_number.csv"), index_col="date")
            cap = cap.drop(columns="total").unstack()
            keys = ["submit_time", "start_time", "end_time"]
            jobs = pd.read_csv(z.open(prefix+"log.csv"), usecols=["vc","gpu_num","state",*keys])
            jobs = jobs[jobs.gpu_num > 0].reset_index(drop=True)
            times = [pd.to_datetime(jobs[k]).to_numpy(dtype="datetime64[s]").astype("int64") for k in keys]
            cs = cap.reindex(pd.MultiIndex.from_arrays([jobs.vc, jobs.start_time.str[:10]]))
            data = [*times, jobs.gpu_num.to_numpy(), cs.to_numpy(), jobs.state.eq("COMPLETED").to_numpy()]
            for group, ix in enumerate(jobs.groupby("vc").indices.values()):
                records, counts = audit(site, *(v[ix] for v in data))
                for row in records:
                    row['target'] = (site, group, row['target'])
                rows.extend(records)
                totals.append(counts)
    flow = pd.DataFrame(totals).groupby("site").sum()
    flow.loc["Combined"] = flow.sum()
    return pd.DataFrame(rows), flow


def summarize(data):
    heads = data[data["head"]]
    chain = heads[heads.n > 1]
    strict = heads[heads.clean & heads.day & heads.queued]
    samples = {
        "all_starts": data, "first_per_wait_dedup": data[data["first"]],
        "heads": heads, "multi": chain, "multi_ready": chain[chain.ready],
        "multi_by_head": chain[chain.by_head], "multi_queued": chain[chain.queued],
        "multi_quiet_day": chain[chain.clean & chain.day],
        "heads_d2": heads[heads.width == 2], "heads_d8": heads[heads.width == 8],
        "heads_d2_singles": heads[(heads.width == 2) & heads.singles],
        "heads_queued": heads[heads.queued], "heads_oldest": heads[heads.oldest],
        "heads_singles": heads[heads.singles], "heads_completed": heads[heads.completed],
        "heads_unique": heads[heads.unique], "heads_same_day": heads[heads.day],
        "heads_quiet": heads[heads.clean], "strict": strict,
        "strict_completed": strict[strict.completed], "strict_multi": strict[strict.n > 1],
    }
    out = []
    for name, sample in samples.items():
        for site, d in [("Combined",sample), *sample.groupby("site")]:
            row = dict(sample=name, site=site, starts=len(d), tied=(d.gap == 0).sum(),
                       gap30=(d.gap > 30).sum(),
                       work_s=d.work.sum(), any_delay=(d.delay > 0).sum(),
                       gt30=(d.delay > 30).sum(), median_work_s=d.work.median())
            if name not in ("all_starts", "first_per_wait_dedup"):
                row.update(launches=d.n.sum(), max_launches=d.n.max(),
                           prefix_work_s=d.full.sum(), prefix_any=(d.harm > 0).sum(),
                           prefix_gt30=(d.harm > 30).sum(), prefix_median_work_s=d.full.median(),
                           target_early=(d.offset < 0).sum(), target_equal=(d.offset == 0).sum(),
                           target_late=(d.offset > 0).sum(), target_within30=(d.offset.abs() <= 30).sum(),
                           median_offset_s=d.offset.median())
            out.append(row)
    result = pd.DataFrame(out).convert_dtypes()
    return result


def concentration(data):
    """Reference rows only. Count the same chosen wait once per group of heads."""
    heads = data.loc[data['head']]
    multi = heads.loc[heads.n > 1]
    rows = []
    for sample, frame in [('heads', heads), ('multi', multi),
                          ('multi_quiet_day',multi[multi.clean & multi.day]),
                          ('multi_queued',multi[multi.queued]),
                          ('strict_multi',multi[multi.clean & multi.day & multi.queued])]:
        counts = frame.target.value_counts()
        rows.append(dict(sample=sample,heads=len(frame),chosen_targets=len(counts),
                         max_heads=int(counts.max()) if len(counts) else 0,
                         top10_heads=counts.head(10).sum(),
                         multiple_targets=(~frame.unique).sum(),
                         submitted_at_launch=frame.same_second.sum(),
                         model_gt30=(frame.harm>30).sum(),
                         model_gt30_exact=((frame.harm>30) & (frame.offset==0)).sum(),
                         two_all_single=((frame.width==2) & frame.singles).sum()))
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    data, flow = collect(args.archive)
    print(flow.to_string())
    assert tuple(flow.loc["Combined"]) == (1580464,85088,3314,20376,4958,269,1250,593,19126)
    stats = summarize(data)
    print(stats[stats.site == "Combined"].to_string(index=False))
    args.output.mkdir(parents=True, exist_ok=True)
    flow.to_csv(args.output/"flow.csv")
    stats.to_csv(args.output/"scores.csv", index=False)
    concentration(data).to_csv(args.output/"concentration.csv", index=False)


if __name__ == "__main__":
    main()
