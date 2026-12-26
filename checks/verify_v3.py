# SPDX-License-Identifier: MIT
"""Third draft checks. Exact one-sided limits for the compressed step recursion."""
from fractions import Fraction as F
from functools import lru_cache
import csv
import numpy as np
import pandas as pd
from experiment import BASE
from release_gaps import release_gaps
from sweep import order_cut, ordered


def compression():
    # H = 1, K = 3, eta = .8, beta = .05. Each row is a fitting tuple.
    data=[(F(a,1000),F(b,1000),F(u,1000)) for a,b,u in
          [(203,520,176),(203,300,107),(409,831,301),(695,695,267),(914,992,219)]]
    m=len(data); delta=F(97,1000)
    h=F(1,160)
    @lru_cache(None)
    def g(t):
        return sum(min(t,a) for a,b,u in data)/m
    @lru_cache(None)
    def p(t,side):
        return F(sum(((a+delta-u,0)<(t,side)<(a,0)) and b>a+delta for a,b,u in data),m)
    terminal=g(F(1))
    assert p(F(203,1000),-1)>p(F(203,1000),0)
    assert p(F(124,1000),0)<p(F(124,1000),1)
    # Refine the computed table by all possible input breakpoints, incl. g kinks.
    base={h*j for j in range(161)}|{x for a,b,u in data for x in (a,a+delta-u) if 0<=x<=1}
    grid=[base]
    for _ in range(3):
        grid.append(base|{x-u for x in grid[-1] for a,b,u in data if x>=u})
    for lam in (F(0),F(1,4),F(5,2),F(8)):
        @lru_cache(None)
        def exact(k,t,side):
            if t>=1:
                return terminal
            if k==0:
                return g(t)
            return max(g(t),sum(exact(k-1,t+u,side) for a,b,u in data)/m-lam*p(t,side))
        def gh(t,side):
            if t>=1 and not (t==1 and side<0):
                return terminal
            i=t//h-int(side<0 and t%h==0)
            return g(h*i)
        prev={}
        for k,points in enumerate(grid):
            now={}; last=None; runs=0; err=F(0)
            for t in sorted(points):
                for side in (-1,0,1):
                    if (t==0 and side<0) or (t==1 and side>0):
                        continue
                    # Adjacent one-sided probes may land inside an open cell.
                    # Evaluate previous table by order if the point is new to it.
                    if t==1 and side==0:
                        raw=terminal
                    elif k:
                        raw=max(gh(t,side),sum(lookup(t+u,side) for a,b,u in data)/m-lam*p(t,side))
                    else:
                        raw=gh(t,side)
                    if k==0 or last is None or abs(raw-last)>h or (t==1 and side==0):
                        runs+=int(last!=raw)
                        last=raw
                    now[t,side]=last
                    err=max(err,abs(last-exact(k,t,side)))
            assert err<=(k+1)*h
            print(float(lam),k,len(now),runs,float(err))
            from bisect import bisect_right
            prev=now
            keys=list(prev)
            def lookup(t,side):
                if (t,side)>=(1,0):
                    return terminal
                return prev[keys[bisect_right(keys,(t,side))-1]]


def trace():
    labels=['Positive wait','Later single starts at two or more times','At least one matching shortfall',
            'At least two matching shortfalls','Successive matching starts','Immediate handoff',
            'All incumbents single at a match']
    fields=['waits','repeated','one_short','multiple_one_short','successive','immediate','all_originals_single']
    df=pd.read_csv(BASE/'trace_states.csv').query("site=='Combined'").set_index('width')
    col=np.stack([df[fields].sum(),df.loc[2,fields],df.loc[8,fields]],axis=1)
    assert col.tolist()==[[85088,4563,43610],[12619,587,6710],[3314,465,1539],[2105,356,985],
                         [1346,253,570],[269,81,117],[6,2,3]]
    (BASE.parent/'build').mkdir(exist_ok=True)
    with (BASE.parent/'build'/'trace_rows.tex').open('w') as f:
        print(r'\newcommand{\tracerows}{%',file=f)
        for label,row in zip(labels,col):
            print(label,'&',' & '.join(f'{v:,}' for v in row),r'\\',file=f)
        print('}',file=f)
    gap=pd.read_csv(BASE/'release_gaps.csv',index_col=0)
    assert tuple(gap.loc['Combined'])==(1629,108,20376,4958,1250,593)
    rng=np.random.default_rng(7280)
    for _ in range(100):
        s=np.sort(rng.integers(0,50,100))
        e=s+rng.integers(1,14,len(s)); w=rng.integers(1,5,len(s))
        expect=[]
        for t in s:
            idx=(s<t)&(e>t)
            ends=np.sort(np.repeat(e[idx],w[idx]))
            expect.append(ends[1]-ends[0] if len(ends)>=2 else -1)
        np.testing.assert_array_equal(release_gaps(s,e,w),expect)


def calibration():
    assert order_cut(16000,.01)==140 and order_cut(250,.01)==0
    for n in (250,1000,4000,16000):
        coins=np.full(n,.25)
        for first in range(4):
            f=np.arange(3)[:,None]>=np.full((1,n),first)
            pop=np.array([[i,0.,0.] for i in (1,2,3)])
            score=ordered(f,coins,.01,pop)
            assert score[0]==(min(3,first+.25) if n>250 else 0)
    df=pd.read_csv(BASE/'sweep.csv')
    assert len(df)==7200
    for e,expected in [(.01,-.00412),(.02,.18411),(.04,1.63062)]:
        z=df.query('episodes==16000 and budget==@e').pivot(index='rep',columns='method',values='work')
        assert abs((z.dp-z.local).mean()-expected)<1e-5
    df=pd.read_csv(BASE/'separate.csv')
    assert len(df)==800 and (df.max_runs<=241).all()

if __name__=='__main__':
    trace()
    compression()
    calibration()
