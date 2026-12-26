# SPDX-License-Identifier: MIT
"""Small deterministic checks for the matching and pathwise accounting."""
import unittest

import numpy as np

from helios_replay import audit, match, releases, score


class PathTests(unittest.TestCase):
    def test_protected_ties_and_thresholds(self):
        self.assertEqual(score(15, 60, 15, 10), (5, 0))
        self.assertEqual(score(15, 15, 100, 10), (5, 0))
        self.assertEqual(score(15, 45, 100, 10), (5, 30))
        self.assertEqual(score(15, 80, 45, 10), (5, 30))
        self.assertEqual(score(15, 80, 46, 10), (5, 31))

    def test_shared_wait_and_chain(self):
        # Two incumbents, two contiguous extras, two matching targets.
        jobs = np.array([[0, 1, 15, 1], [0, 1, 95, 1], [4, 5, 7, 1],
                         [6, 7, 52, 1], [2, 52, 60, 2], [3, 63, 76, 2]])
        rows, counts = audit("test", *jobs.T, np.full(6, 3), np.ones(6, bool))
        self.assertEqual((counts["starts"], counts["matched_waits"], counts["heads"]), (2, 2, 1))
        h = rows[0]
        self.assertEqual((h["work"], h["delay"], h["full"], h["harm"]), (2, 0, 10, 37))
        self.assertTrue(h["queued"] and h["clean"] and h["oldest"])
        self.assertFalse(h["ready"] or h["unique"])
        self.assertEqual(h["offset"], 0)

    def test_match_against_direct_enumeration(self):
        rng = np.random.default_rng(91)
        for _ in range(100):
            s = np.sort(rng.integers(0, 75, 50))
            a = rng.integers(0, s+1)
            e = s+rng.integers(1, 15, len(s))
            w = rng.choice([1, 1, 1, 2, 3], len(s))
            c = np.full(len(s), 9)
            waits, first, _ = match(a, s, e, w, c)
            pairs = releases(s, e, w, waits)
            expected = {}
            initial = {}
            for i, t in enumerate(s):
                times = sorted(end for start, end, n in zip(s, e, w)
                               if start < t < end for _ in range(n))
                if w[i] != 1 or (s == t).sum() != 1 or len(times) < 2:
                    continue
                targets = {j for j in range(len(s)) if w[j] >= 2
                           and a[j] < a[i] <= t < s[j] and c[i]-len(times) == w[j]-1}
                if targets:
                    expected[i] = targets
                    self.assertEqual(pairs[i], tuple(times[:2]))
                    for j in targets:
                        initial.setdefault(j, i)
            self.assertEqual(waits, expected)
            self.assertEqual(first, set(initial.values()))


if __name__ == "__main__":
    unittest.main()
