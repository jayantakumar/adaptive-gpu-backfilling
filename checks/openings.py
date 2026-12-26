# SPDX-License-Identifier: MIT
"""Compare the path formula to physical scheduling in small finite pools."""
from itertools import product
from math import isclose
from experiment import example


def check(available, a, b, jobs):
    # Dispatch against actual physical resource availability, serving ties first.
    # Job durations and all event times below are positive integer ticks.
    end = 0
    launches = work = 0
    for time in range(1 + max(b, sum(jobs))):
        if available(time, time >= end):
            start = time
            break
        if time >= end and launches < len(jobs):
            end = time + jobs[launches]
            launches += 1
        work += time < a and time < end
    else:
        raise AssertionError('protected job never started')

    # Independent virtual calculation, including potentially unexecuted jobs.
    finish = 0
    predicted = a
    for duration in jobs:
        if finish < a < finish + duration:
            predicted = min(finish + duration, b)
        finish += duration
    assert (work, start) == (min(sum(jobs), a), predicted)
    for delta in (0, 1, 2):
        breach = any(sum(jobs[:i]) < a and sum(jobs[:i+1]) > a + delta
                     and b > a + delta for i in range(len(jobs)))
        assert (start > a + delta) == breach
    return work, start


def run():
    times = range(1, 5)
    paths = [x for k in range(4) for x in product(times, repeat=k)]
    checked = 0
    for c, x, y in product(times, repeat=3):
        # One empty slot, one companion finishing at c and a second two-slot node.
        d = max(x, y)
        def colocated(t, free):
            return (free and t >= c) or (t >= x and t >= y)

        # Remove placement restrictions from precisely the same instance.
        def interchangeable(t, free):
            return int(free) + sum(u <= t for u in (c, x, y)) >= 2

        a, b, _ = sorted((c, x, y))
        for path in paths:
            check(colocated, min(c, d), d, path)
            check(interchangeable, a, b, path)
            checked += 2
    assert check(lambda t, free: (free and t >= 100) or t >= 180,
                 100, 180, (90,)) == (90, 100)
    adaptive, any_adaptive, count, any_count, _ = example(.01)
    for value, expected in zip((adaptive, any_adaptive, count, any_count),
                               (84.33538854324, .115516070808, 59.44151708, .0223126797)):
        assert isclose(float(value), expected, abs_tol=1e-8)
    print(f'{checked:,} paths checked, including ties, early stops and empty paths.')
    print(f'At 1%: count {count:.5f}, adaptive {adaptive:.5f}, gain {adaptive/count-1:.2%}.')


if __name__ == '__main__':
    run()
