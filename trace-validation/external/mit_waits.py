# SPDX-License-Identifier: MIT
"""Offline aggregate checks for MIT Supercloud 202201. Use a local slurm-log.csv."""

import csv
import hashlib
import re
import sys
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple


class Job(NamedTuple):
    submit: int
    eligible: int
    start: int
    end: int
    node: str
    flags: int
    partition: str
    array_task: int


def read_jobs(path):
    audit = Counter()
    targets, singles = [], defaultdict(list)
    ids = Counter()
    unknown = set()
    ledger = defaultdict(Counter)
    node_pattern = re.compile(r"'(r[0-9]+-n[0-9]+)'")
    known = set(range(1, 9)) | {1001, 1002}

    def parse(tres):
        if tres in ('', r'\N'):
            return {}
        values = {int(k): int(v) for k, v in (x.split('=') for x in tres.split(','))}
        unknown.update(set(values) - known)
        return values

    with path.open(newline='') as stream:
        for row in csv.DictReader(stream, strict=True):
            audit['rows'] += 1
            ids[row['id_job']] += 1
            audit['array_task_id_below_4294967294'] += int(row['id_array_task']) < 4294967294
            audit['nonzero_suspension'] += int(row['time_suspended']) != 0
            audit['empty_gres_used'] += row['gres_used'] == ''
            audit['state_' + row['state']] += 1
            audit['flags_' + row['flags']] += 1
            req, alloc = map(parse, (row['tres_req'], row['tres_alloc']))
            audit['missing_request_or_allocation'] += not req or not alloc
            audit['tesla_request_or_allocation'] += max(req.get(1001, 0), alloc.get(1001, 0)) > 0
            want, got = req.get(1002, 0), alloc.get(1002, 0)
            audit['any_gpu_requested'] += want > 0 or req.get(1001, 0) > 0
            audit['alloc_above_two_per_node'] += got > 2 * int(row['nodes_alloc'])
            audit['volta_requested'] += want > 0
            audit['volta_allocated'] += got > 0
            audit['volta_mismatch'] += want != got
            sub, elig, start, end = (int(row['time_' + f]) for f in ('submit', 'eligible', 'start', 'end'))
            audit['bad_submit_eligible_start'] += not (0 < sub <= elig <= start)
            audit['zero_duration'] += end == start
            audit['missing_or_reversed_service_time'] += min(start, end) <= 0 or end < start
            nodes = node_pattern.findall(row['nodelist'])
            valid_nodes = len(set(nodes)) == len(nodes) == int(row['nodes_alloc']) > 0
            audit['invalid_node_count'] += not valid_nodes
            # Keep every reported interval, including CPU-only and failed runs.
            # Count Voltas only when the node split is unambiguous under the two-slot assumption.
            if valid_nodes and 0 < start < end:
                identified = got == 0 or len(nodes) == 1 or got == 2 * len(nodes)
                audit['ambiguous_volta_distribution'] += not identified
                for node in nodes:
                    for t, sign in ((start, 1), (end, -1)):
                        ledger[node][t, 'jobs'] += sign
                        if got and identified:
                            ledger[node][t, 'volta'] += sign * (got // len(nodes))
                        if not identified or not alloc:
                            ledger[node][t, 'unresolved'] += sign

            if want not in (1, 2):
                continue
            prefix = f'width{want}_'
            audit[prefix + 'requests'] += 1
            for reason, reject in (
                ('drop_allocation_or_type', want != got or req.get(1001) or alloc.get(1001)),
                ('drop_placement', not valid_nodes or len(nodes) != 1 or req.get(4) != 1),
                ('drop_queue_times', not 0 < sub <= elig <= start),
                ('drop_service', not start < end),
                ('drop_suspension', int(row['time_suspended']) != 0),
            ):
                audit[prefix + reason] += bool(reject)
                if reject:
                    break
            else:
                audit[prefix + 'retained'] += 1
                audit[prefix + 'eligibility_after_submission'] += sub < elig
                job = Job(sub, elig, start, end, nodes[0], int(row['flags']),
                          row['partition'], int(row['id_array_task']))
                if want == 2:
                    targets.append(job)
                else:
                    singles[job.partition].append(job)
    audit['duplicate_job_rows_beyond_first'] = sum(ids.values()) - len(ids)
    audit['unknown_tres_codes'] = len(unknown)
    audit['nodes_observed'] = len(ledger)
    conflicts = defaultdict(list)
    for node, events in ledger.items():
        active = Counter()
        previous = None
        times = sorted({t for t, _ in events})
        for t in times:
            if previous is not None:
                if active['volta'] > 2 or active['unresolved']:
                    conflicts[node].append((previous, t))
                for metric, test in (
                    ('multi_job_node_seconds', active['jobs'] > 1),
                    ('over_two_volta_node_seconds', active['volta'] > 2),
                    ('unresolved_node_seconds', active['unresolved'] > 0),
                ):
                    audit[metric] += (t - previous) * test
            for key in ('jobs', 'volta', 'unresolved'):
                active[key] += events[t, key]
            previous = t
        assert not any(active.values())
    audit['nodes_ever_unresolved_or_over_two'] = len(conflicts)
    return audit, targets, singles, conflicts


def screen(targets, singles):
    index = {}
    for key, jobs in singles.items():
        jobs.sort(key=lambda j: j.start)
        index[key] = [j.start for j in jobs], jobs
    for clock in ('submit', 'eligible', 'eligible_late'):
        counts = {name: Counter() for name in ('all', 'flag8', 'same_node', 'both')}
        for job in targets:
            left = job.submit if clock == 'submit' else job.eligible
            if job.start <= left:
                continue
            min_submit = left if clock == 'eligible_late' else job.submit
            times, group = index.get(job.partition, ([], []))
            begin, stop = bisect_right(times, left), bisect_left(times, job.start)
            stamps = {name: Counter() for name in counts}
            for other in group[begin:stop]:
                if other.submit <= min_submit:
                    continue
                stamps['all'][other.start] += 1
                if other.flags == 8:
                    stamps['flag8'][other.start] += 1
                if other.node == job.node:
                    stamps['same_node'][other.start] += 1
                    if other.flags == 8:
                        stamps['both'][other.start] += 1
            for name, freq in stamps.items():
                c = counts[name]
                c['waits'] += 1
                c[['zero', 'one', 'multiple'][min(2, len(freq))]] += 1
                c['any_tie'] += any(n > 1 for n in freq.values())
                c['only_tied_repeats'] += len(freq) == 1 and sum(freq.values()) > 1
                c['pairs'] += sum(freq.values())
        for name, c in counts.items():
            assert c['zero'] + c['one'] + c['multiple'] == c['waits']
            yield [clock, name, *(c[k] for k in ('waits', 'zero', 'one', 'multiple', 'any_tie',
                                                   'only_tied_repeats', 'pairs'))]


def write_table(filename, header, rows):
    with Path(__file__).with_name(filename).open('w', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def node_sensitivity(targets, singles, conflicts):
    """Use only later-submitted raw flag 8 launches on the same eventual node."""
    by_node = defaultdict(list)
    for group in singles.values():
        for job in group:
            if job.flags == 8:
                by_node[job.partition, job.node].append(job)
    for check_ledger in (False, True):
        for no_array in (False, True):
            c = Counter()
            for job in targets:
                if job.eligible >= job.start or (no_array and job.array_task != 4294967294):
                    continue
                if check_ledger and any(t < job.start and u > job.eligible
                                        for t, u in conflicts.get(job.node, ())):
                    continue
                c['waits'] += 1
                hits = [s for s in by_node[job.partition, job.node]
                        if s.submit > job.submit and job.eligible < s.start < job.start
                        and (not no_array or s.array_task == 4294967294)]
                c['any'] += bool(hits)
                c['multiple'] += len({s.start for s in hits}) >= 2
                # Any two disjoint service intervals, requiring a strict gap
                # avoids reliance on the order of equal-second events.
                if hits:
                    c['strictly_disjoint'] += min(s.end for s in hits) < max(s.start for s in hits)
            yield [int(check_ledger), int(no_array), c['waits'], c['any'], c['multiple'],
                   c['strictly_disjoint']]


def main(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != '27259e5b8e6daecd80b7853126af40ba759bc25edc9053fc174ef7a4f186aa01':
        raise ValueError('Unexpected MIT Supercloud CSV hash')
    audit, targets, singles, conflicts = read_jobs(path)
    if audit['duplicate_job_rows_beyond_first'] or audit['unknown_tres_codes']:
        raise ValueError('Review job IDs or resource map')
    rows = list(screen(targets, singles))
    sensitivity = list(node_sensitivity(targets, singles, conflicts))
    assert sensitivity[0][4] == next(row[5] for row in rows if row[:2] == ['eligible', 'both'])
    write_table('mit_node.csv', ['check_ledger', 'array_sentinel_only', 'waits', 'any',
                                 'two_or_more_times', 'strictly_disjoint'], sensitivity)
    write_table('mit_audit.csv', ['metric', 'count'], audit.items())
    write_table('mit_waits.csv', ['clock', 'filter', 'waits', 'zero_times', 'one_time',
                                 'two_or_more_times', 'with_tied_starts', 'repeats_only_tied',
                                 'target_single_pairs'], rows)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
