# SPDX-License-Identifier: MIT
"""Explore the full Algorithm 2 grid with ordered validation below sufficient sizes."""
import csv,math
from functools import lru_cache
import numpy as np
from experiment import BASE, evaluate, model, workload
from validation import K, REPS, replay
from separate import H, PAIRS, EPS, CUT, ADJ_ETA, N, paired
from sweep import order_cut

SEED=20261229
PROXY_BUDGET=EPS*(1-.1/4)
L=4/PROXY_BUDGET
ALPHA=.05/8
M=1+math.ceil(8*L/ADJ_ETA)
RANK=order_cut(N,PROXY_BUDGET,ALPHA)
M_FIT=8000


def grid(g,p,u,m=M):
    @lru_cache(None)
    def action(i):
        if i==0:
            return np.zeros((K,H),dtype=bool)
        price=L*H*(m-i)/(m-1)
        v=g[:H]
        actions=[]
        for _ in range(K):
            future=np.convolve((v-g[H])[::-1],u)[:H][::-1]+g[H]
            v=np.maximum(g[:H],future-price*p)
            actions.append(v-g[:H]>CUT)
        return np.stack(actions[::-1])
    return action


def calibrate(action,ab,paths,z,m=M,r=RANK):
    """Each validation path has a single transition into the set of failures."""
    @lru_cache(None)
    def fail(i):
        return replay(action(i)[None,:,:],ab,paths)[1][0]
    assert r>0
    if fail(m).sum()<r:
        return m,m,0.
    left,right=0,m
    while right-left>1:
        mid=(left+right)//2
        if fail(mid).sum()>=r:
            right=mid
        else:
            left=mid
    assert not (action(left)&~action(right)).any()
    f0,f1=fail(left),fail(right)
    assert not (f0&~f1).any() and f0.sum()<r<=f1.sum()
    k=r-int(f0.sum())-1
    return left,right,np.partition(z[f1&~f0],k)[k]


def check(g,p,u,ab,paths,z):
    """Compare bisection to direct score sorting on a separate small menu."""
    m=71; n=440; r=3
    action=grid(g,p,u,m)
    a,b,t=calibrate(action,ab[:n],paths[:n],z[:n],m,r)
    fs=replay(np.stack([action(i) for i in range(1,m+1)]),ab[:n],paths[:n])[1]
    assert not (fs[:-1]&~fs[1:]).any()
    expected=min(m,np.sort(m-fs.sum(axis=0)+z[:n])[r-1])
    assert abs(a+(b-a)*t-expected)<1e-10


def run():
    X,U=workload()
    truth=model(X,U)
    out=[]
    for rep,seed in enumerate(np.random.SeedSequence(SEED).spawn(REPS)):
        rng=np.random.default_rng(seed)
        orig=np.sort(rng.choice(H+1,(max(PAIRS),4),p=X),axis=1)[:,:2]
        extras=rng.choice(H+1,M_FIT,p=U)
        fit=rng.random(M_FIT)
        val=rng.random(N)
        independent=np.sort(rng.choice(H+1,(N,4),p=X),axis=1)[:,:2]
        paths=rng.choice(H+1,(N,K),p=U)
        z=rng.random(N)
        u=np.bincount(extras,minlength=H+1)/M_FIT
        for nq in PAIRS:
            g,p=paired(orig[(fit*nq).astype(int)],extras)
            action=grid(g,p,u)
            if rep<3:
                check(g,p,u,independent,paths,z)
            for label,pairs in [('resampled',orig[(val*nq).astype(int)]),('fresh',independent)]:
                a,b,t=calibrate(action,pairs,paths,z)
                result=(1-t)*evaluate(truth,U,action(a))+t*evaluate(truth,U,action(b))
                out.append((rep,nq,label,*result,a,b,t))
    with (BASE/'ordered_full.csv').open('w',newline='') as f:
        wr=csv.writer(f)
        wr.writerow(['rep','pairs','validation','work','risk','any','left','right','weight_right'])
        wr.writerows(out)
    print('grid',M,'rank',RANK,'nominal',ALPHA,'proxy cap',PROXY_BUDGET)
    for nq in PAIRS:
        for label in ('resampled','fresh'):
            z=np.array([r[3:6] for r in out if r[1:3]==(nq,label)])
            print(nq,label,z.mean(axis=0),'SE',z[:,0].std(ddof=1)/np.sqrt(REPS),
                  'over 1%',sum(z[:,1]>EPS),'over proxy budget',sum(z[:,1]>PROXY_BUDGET))

if __name__=='__main__':
    run()
