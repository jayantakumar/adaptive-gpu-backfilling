# SPDX-License-Identifier: MIT
"""Two-factor diagnostic of Algorithm 2. Integer lattice, 30 prices and small samples."""
import csv
import time
import numpy as np
from experiment import BASE, evaluate, model, workload
from validation import K, REPS, PRICES, replay, DELTA
from sweep import payoff

SEED=20261228
PAIRS=(250,4000)
EXTRAS=(500,8000)
N=16000
H=240
EPS=.01
ETA=.1
ADJ_ETA=ETA/4
CAP=EPS*(1-ETA/4)*(1-ADJ_ETA/8)
CUT=H*ADJ_ETA/8
TOL=H*ADJ_ETA/(32*(K+1))


def paired(ab,u):
    """Pair one resampled release pair with each extra. Durations are in seconds."""
    a,b=ab.T
    t=np.arange(H)
    g=np.minimum(a[:,None],np.arange(H+1)).mean(axis=0)
    p=((t<a[:,None])&(t>(a+DELTA-u)[:,None])&(b[:,None]>a[:,None]+DELTA)).mean(axis=0)
    return g,p


def compressed(g,p,law):
    """Use exact stop values on lattice. Retain the terminal value separately."""
    v=np.tile(g[:-1],(len(PRICES),1))
    result=[]
    max_runs=0
    for _ in range(K):
        delta=v-g[-1]
        future=np.stack([np.convolve(row[::-1],law)[:H][::-1] for row in delta])
        raw=np.maximum(g[:-1],future+g[-1]-PRICES[:,None]*p)
        v[:,0]=raw[:,0]
        runs=np.ones(len(PRICES),dtype=int)
        for t in range(1,H):
            keep=np.abs(raw[:,t]-v[:,t-1])>TOL
            v[:,t]=np.where(keep,raw[:,t],v[:,t-1])
            runs+=keep
        max_runs=max(max_runs,runs.max()+1)
        assert np.abs(v-raw).max()<=TOL+1e-12
        result.append(v-g[:-1]>CUT)
    return np.stack(result[::-1],axis=1),max_runs


def run():
    X,U=workload()
    true=model(X,U)
    out=[]
    for rep,seed in enumerate(np.random.SeedSequence(SEED).spawn(REPS)):
        rng=np.random.default_rng(seed)
        orig=rng.choice(H+1,(max(PAIRS),4),p=X)
        extras=rng.choice(H+1,max(EXTRAS),p=U)
        vectors=rng.choice(H+1,(N,K),p=U)
        fit_coin=rng.random(max(EXTRAS))
        val_coin=rng.random(N)
        for nq in PAIRS:
            xs=orig[:nq]
            ab=np.sort(xs,axis=1)[:,:2]
            val=ab[(val_coin*nq).astype(int)]
            x=np.bincount(xs.ravel(),minlength=H+1)/xs.size
            F=np.r_[np.cumsum(x[:0:-1])[::-1],0.]
            gx=np.r_[0,np.cumsum(F[:H]**4)]
            for m in EXTRAS:
                us=extras[:m]
                u=np.bincount(us,minlength=H+1)/m
                for label in ('resample','product'):
                    start=time.perf_counter()
                    if label=='resample':
                        g,p=paired(ab[(fit_coin[:m]*nq).astype(int)],us)
                    else:
                        g=gx; p=model(x,u)[1]
                    policies,runs=compressed(g,p,u)
                    w,c=replay(policies,val,vectors)
                    elapsed=time.perf_counter()-start
                    truth=np.array([evaluate(true,U,rule) for rule in policies])
                    ob=payoff(c.mean(axis=1),w.mean(axis=1),CAP,truth)
                    out.append((rep,nq,m,label,*ob,runs,elapsed))
    with (BASE/'separate.csv').open('w',newline='') as f:
        z=csv.writer(f)
        z.writerow(['rep','pairs','extras','method','work','risk','any','max_runs','seconds'])
        z.writerows(out)
    for nq in PAIRS:
        for m in EXTRAS:
            for label in ('resample','product'):
                z=np.array([r[4:] for r in out if r[1:4]==(nq,m,label)])
                print(nq,m,label,z.mean(axis=0),'SE(work)',z[:,0].std(ddof=1)/np.sqrt(REPS),
                      'unsafe',sum(z[:,1]>EPS),'max runs',z[:,3].max())
    print('average time, max runs and median time',np.mean([r[-1] for r in out]),
          max(r[-2] for r in out),np.median([r[-1] for r in out]))
if __name__=='__main__':
    run()
