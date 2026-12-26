# SPDX-License-Identifier: MIT
"""Independent checks for experiment.py. Run with python3 -B check.py.

Uses NumPy and SciPy. Does not write results. HiGHS solves the launch-flow
linear program and separate mixture programs for the restricted policies.
"""
import csv
from itertools import product
from math import prod

import numpy as np
from scipy import sparse
from scipy.optimize import linprog
from numpy.testing import assert_allclose

import experiment as exp

CAPS = (1, 2, 4, 8, 16)
BUDGETS = (.0025, .005, .01, .02, .04, .08)
OPTIONS = dict(primal_feasibility_tolerance=1e-10,
               dual_feasibility_tolerance=1e-10)


def tie_check():
    """Enumerate complete outcomes directly, including equal finish times."""
    X = np.array([0, .15, 0, .45, .4])
    U = np.array([0, .25, .125, .125, .5])
    for b, d in product((2, 4), (0, 1, 2, 4, 5)):
        direct = np.zeros((3, len(X)-1))
        for originals in product(np.flatnonzero(X), repeat=b):
            x, y = sorted(originals)[:2]
            for t, u in product(range(x), np.flatnonzero(U)):
                mass = prod(X[list(originals)]) * U[u]
                delay = max(0, min(t+u, y) - x)
                direct[:, t] += mass * np.array([min(x-t, u),
                                                 delay > d, delay > 0])
        assert_allclose(exp.model(X, U, b, d), direct, atol=1e-13, rtol=0)
    print("Direct enumeration passed for 10 laws/lag combinations with ties.")


def transition(U):
    """P[t,s] is the chance of landing at t given a launch at s."""
    H = len(U)-1
    i, j = np.tril_indices(H, -1)
    return sparse.csr_matrix((U[i-j], (i, j)), shape=(H, H))


def launch_lp(rows, P, K, eps):
    """Occupancy x[i,t] may not exceed incoming launch flow.

    Decisions use the virtual process. A time beyond the horizon has no
    reward or risk, so probability arriving there leaves the state space.
    """
    H = P.shape[0]
    shift = sparse.diags([np.ones(K-1)], [-1], shape=(K, K))
    incoming = sparse.kron(shift, P, format="csr")
    flow = sparse.eye(H*K) - incoming
    work, risk, any_delay = np.tile(rows, (1, K))
    # Scaling keeps small tail probabilities above HiGHS' drop tolerance.
    A = sparse.vstack([flow, sparse.csr_matrix(risk[None, :])], format="csr")
    b = np.r_[1., np.zeros(H*K-1), eps]
    lp = linprog(-work, A_ub=1e4*A, b_ub=1e4*b, method="highs-ds",
                 options=OPTIONS)
    assert lp.success, lp.message
    assert np.max(A @ lp.x - b) < 1e-9 and np.min(lp.x) > -1e-9
    return np.array([-lp.fun, risk @ lp.x, any_delay @ lp.x])


def menus(rows, P):
    """Independently enumerate deterministic single-step price policies.

    Start with all free launches. Enable successive equal-price groups in
    descending order. Include the zero policy and every fixed count.
    """
    reward, risk, _ = rows
    ratio = np.divide(reward, risk, out=np.full_like(risk, np.inf), where=risk > 0)
    prices = np.unique(ratio)[::-1]
    take = ratio[:, None] >= prices[None, :]
    mass = np.zeros_like(take, dtype=float)
    mass[0] = 1
    metrics = np.zeros((3, len(prices)))
    counts = [np.zeros(3)]
    for cap in range(1, max(CAPS)+1):
        starts = mass*take
        metrics += rows @ starts
        counts.append(metrics[:, -1].copy())
        if cap in CAPS:
            yield cap, np.array(counts), np.vstack([np.zeros(3), metrics.T])
        mass = P @ starts


def menu_lp(points, eps):
    """Optimize arbitrary mixtures directly, with no hull routine."""
    lp = linprog(-points[:, 0], A_ub=points[:, 1][None, :], b_ub=[eps],
                 A_eq=np.ones((1, len(points))), b_eq=[1.],
                 method="highs-ds", options=OPTIONS)
    assert lp.success, lp.message
    return lp.x @ points


def main():
    tie_check()
    assert_allclose(exp.example(.01),
                    [84.33538854324, .115516070808, 59.44151708,
                     .0223126797, 84.03596280762], rtol=0, atol=1e-8)
    with (exp.BASE/'frontiers.csv').open(newline='') as src:
        saved = {(int(r['cap']), float(r['budget']), r['rule']):
                 np.array([float(r[k]) for k in ('work_seconds','risk','any_delay')])
                 for r in csv.DictReader(src)}
    X, U = exp.workload()
    rows = exp.model(X, U)
    P = transition(U)
    for cap, counts, local in menus(rows, P):
        baseline = exp.baselines(rows, U, cap)
        for name, frontier, menu in zip(('count','local'), baseline, (counts,local)):
            for budget in BUDGETS:
                computed = exp.interpolate(frontier, budget)
                assert_allclose(computed, saved[cap, budget, name], atol=1e-10, rtol=0)
                independent = menu_lp(menu, budget)
                assert_allclose(computed, independent, atol=2e-7, rtol=0)
            # Frontier knots must be attainable and all raw policies must
            # lie below or on the proposed concave envelope.
            slope = np.diff(frontier[:, 0])/np.diff(frontier[:, 1])
            assert np.all(np.diff(slope) <= 1e-7)
            for knot in frontier:
                assert np.min(np.max(abs(menu-knot), axis=1)) < 1e-9
            upper = np.interp(menu[:, 1], frontier[:, 1], frontier[:, 0])
            assert max(menu[:, 0]-upper) < 1e-9
        check = launch_lp(rows, P, cap, .01)
        target, gap = exp.solve(rows, U, cap, .01)
        assert_allclose(target, saved[cap, .01, 'optimal'], rtol=0, atol=1e-10)
        assert_allclose(target[:2], check[:2], rtol=0, atol=2e-7)
        print(f"K={cap:2d}  flow LP={check[0]:.10f}  "
              f"|work difference|={abs(check[0]-target[0]):.2g}  "
              f"|any-delay difference|={abs(check[2]-target[2]):.2g}")
    print("All flow LPs, baseline mixture LPs, and hull checks passed.")


if __name__ == "__main__":
    main()
