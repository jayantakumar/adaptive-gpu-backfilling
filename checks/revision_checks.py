# SPDX-License-Identifier: MIT
"""Regression checks for the revised trace, analytical example and two trials."""
from math import isclose
import unittest
import pandas as pd
import numpy as np
from trace_states import measure, METRICS
from experiment import example, BASE


def direct(a,s,e,w,c):
    out={}
    for i in range(len(s)):
        if w[i]<2 or a[i]==s[i]:
            continue
        counts=out.setdefault(w[i],np.zeros(len(METRICS),dtype=int))
        later=[j for j in range(len(s)) if w[j]==1 and a[i]<a[j] and s[j]<s[i]]
        solo=[j for j in later if sum(s==s[j])==1]
        active=lambda t:(s<t)&(e>t)
        busy=lambda t:sum(w[active(t)])
        match=[j for j in solo if busy(s[j])>=2 and c[j]-busy(s[j])==w[i]-1]
        singles=any(all(w[active(s[j])]==1) for j in match)
        pairs=[]
        for j in match:
            for k in match:
                if s[j]>=s[k] or s[j]//86400!=s[k]//86400:
                    continue
                if any((s>s[j])&(s<s[k])) or e[j]>s[k]:
                    continue
                if sum((e>s[j])&(e<=s[k]))==1:
                    pairs.append(e[j]==s[k])
        counts+=np.array([1,bool(later),len(set(s[later]))>1,bool(solo),
                          bool(match),len(match)>1,singles,bool(pairs),any(pairs)],int)
    return out


class Check(unittest.TestCase):
    def test_timing(self):
        rng=np.random.default_rng(78412)
        for rep in range(100):
            s=rng.integers(0,25,40)+(86390 if rep%2 else 0)
            a=s-rng.integers(0,15,40)
            e=s+rng.integers(1,12,40)
            w=rng.choice([1,1,1,2,3],40)
            c=rng.choice([12,14,16,18,20,22,np.nan],40)
            expected=direct(a,s,e,w,c)
            result=measure(a,s,e,w,c)
            self.assertEqual(set(result.index),set(expected))
            for width,total in expected.items():
                np.testing.assert_array_equal(result.loc[width].values,total)
    def test_handoff(self):
        a=np.array([0,0,1,2,3])
        s=np.array([0,0,9,3,5])
        w=np.array([1,1,2,1,1])
        c=np.full(5,3)
        for stop in [4,5,6]:
            e=np.array([9,12,10,stop,7])
            actual=measure(a,s,e,w,c).loc[2].values
            np.testing.assert_array_equal(actual,direct(a,s,e,w,c)[2])
            self.assertEqual(actual[-1],stop==5)
    def test_local(self):
        value,_,fixed,_,cut=example(.01)
        price=(42.2311888-.357022*(cut-84))/.148716
        self.assertGreater(56.8181788-price*.005832,0)
        self.assertGreater(55.0672972-2*.188511-price*.005832,0)
        self.assertGreater(42.2311888-price*.148716,0)
        self.assertLess(42.2311888-2*.357022-price*.148716,0)
        self.assertTrue(isclose(value-.02*.6561*19.4,84.08082,abs_tol=1e-5))
        self.assertGreater(value,fixed)
    def test_aggregates(self):
        t=pd.read_csv(BASE/'trace_states.csv').query("site=='Combined'")
        self.assertEqual(tuple(t[METRICS].sum()),(85088,15944,12619,15346,3314,2105,6,1346,269))
        paired=pd.read_csv(BASE/'comparison.csv')
        z=paired.query('episodes==16000').pivot(index='rep',columns='method',values='true_work')
        self.assertAlmostEqual((z.dp-z.local).mean(),-.00126656269,places=7)
        self.assertAlmostEqual((z.dp-z.local).sem(),.0144220518,places=7)
        guard=pd.read_csv(BASE/'guard.csv')
        self.assertEqual(len(guard),200)
        self.assertEqual(sum(guard.query("method=='guard'").true_risk>.01),52)
        self.assertEqual(sum(guard.query("method=='guard_cp'").true_risk>.01),0)
        full=pd.read_csv(BASE/'frontiers.csv').query("rule=='local'")
        capped=pd.read_csv(BASE/'capped.csv')
        np.testing.assert_allclose(full.work_seconds,capped.best_capped_local,atol=1e-8)
if __name__=='__main__':
    unittest.main()
