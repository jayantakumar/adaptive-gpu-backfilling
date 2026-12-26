# SPDX-License-Identifier: MIT
"""Planning calculations only. No trace records, traffic, or fitted policies."""
import math

import numpy as np
from scipy.stats import beta, binom

LIMIT = 0.01


def cutoff(n, alpha):
    """Largest breach count with one-sided exact upper bound <= LIMIT, or -1."""
    q = binom.ppf(alpha, n, LIMIT).astype(int)
    return q - (binom.cdf(q, n, LIMIT) > alpha)


def upper(n, x, alpha):
    return 1.0 if n == x else beta.isf(alpha, x + 1, n - x)


def scan(alpha, max_n=50000):
    # Exact-test power has downward jumps. Search all n in ascending order.
    n = np.arange(1, max_n + 1)
    k = cutoff(n, alpha)
    assert np.all(binom.cdf(k, n, LIMIT) <= alpha)
    assert np.all(binom.cdf(k+1, n, LIMIT) > alpha)
    assert n[k >= 0][0] == math.ceil(math.log(alpha)/math.log1p(-LIMIT))
    print(f'alpha={alpha:g}, minimum n with zero breaches = {n[k >= 0][0]}')
    for p in [.005, .008]:
        power = binom.cdf(k, n, p)
        i = np.flatnonzero(power >= .8)[0]
        assert upper(n[i], k[i], alpha) <= LIMIT < upper(n[i], k[i]+1, alpha)
        print(f'  true p={p:g}, first 80% power n={n[i]}, '
              f'k={k[i]}, power={power[i]:.5f}')
    for m in [299, 1000, 4000, 16000]:
        r = k[m-1]
        print(f'  n={m}, k={r}, P(pass|.005)={binom.cdf(r,m,.005):.5f}, '
              f'P(pass|.008)={binom.cdf(r,m,.008):.5f}')


def audit():
    idle = np.arange(1, 201)
    policy = idle + 31
    shifted = np.roll(policy, 1)
    assert np.array_equal(np.sort(shifted), policy)
    assert np.all(shifted >= idle)
    assert np.mean(policy > idle+30) == 1
    assert np.mean(shifted > idle+30) == .005

    # Fixed lambda. Compute the probability of ANY false pass through n=4000
    # under iid boundary risk by propagating only surviving count states.
    n, alpha, lam = 4000, .01, math.log(2)
    c = -math.expm1(-lam)
    k = math.floor((c * n * LIMIT - math.log(1/alpha))/lam)
    prob = np.zeros(k+1)
    prob[0] = 1
    crossed = 0.0
    for t in range(1, n+1):
        prob[1:] = (1-LIMIT)*prob[1:] + LIMIT*prob[:-1]
        prob[0] *= 1-LIMIT
        j = math.floor((c*t*LIMIT - math.log(1/alpha))/lam)
        if j >= 0:
            crossed += prob[:j+1].sum()
            prob[:j+1] = 0
    assert crossed <= alpha
    print(f'Anytime diagnostic at n={n}: k={k}, '
          f'P(ever pass by n|iid .01)={crossed:.6f}')
    print(f'Paired Hoeffding allowance at H=240, n={n}, alpha=.01: '
          f'{240*math.sqrt(2*math.log(1/alpha)/n):.3f} GPU-seconds')


if __name__ == '__main__':
    scan(.05)
    scan(.01)
    audit()
