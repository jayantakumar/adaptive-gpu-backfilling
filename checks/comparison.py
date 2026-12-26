# SPDX-License-Identifier: MIT
"""Paired comparisons on the same training histories and validation draws."""
import csv
import numpy as np
from scipy.stats import beta
from experiment import BASE, model, workload, solve, evaluate, frontier,interpolate
from validation import BUDGET, K, N_FIT, REPS, SEED, SIZES, fit, PRICES, replay
from guard import select


def known(rows,U,K):
    """Exact hull over each cap and every local price, including stopping."""
    H=len(U)-1
    price=np.divide(rows[0],rows[1],out=np.full(H,np.inf),where=rows[1]>0)
    masks=[price>=p for p in np.unique(price)]
    return frontier([np.zeros(3)]+[evaluate(rows,U,[rule]*i)
                    for i in range(1,K+1) for rule in masks])


def run():
    X,U=workload()
    pop=model(X,U)
    with (BASE/'capped.csv').open('w',newline='') as f:
        z=csv.writer(f)
        z.writerow(['cap','budget','optimal','best_capped_local','capped_local_true_risk'])
        for k in (1,2,4,8,16):
            pts=known(pop,U,k)
            for eps in (.0025,.005,.01,.02,.04,.08):
                best=solve(pop,U,k,eps)[0]
                local=interpolate(pts,eps)
                assert local[0]<=best[0]+1e-8
                z.writerow([k,eps,best[0],local[0],local[1]])
                if eps==BUDGET:
                    print('K',k,'Capped local',local[0])
    with (BASE/'validation.csv').open() as f:
        ref={(int(r['rep']),int(r['episodes'])):float(r['true_work'])
             for r in csv.DictReader(f) if r['method']=='certified'}
    out=[]
    for rep,seed in enumerate(np.random.SeedSequence(SEED).spawn(REPS)):
        rng=np.random.default_rng(seed)
        def draw(law,size):
            return rng.choice(len(law),size,p=law)
        def sample(law):
            return np.bincount(draw(law,N_FIT),minlength=len(law))/N_FIT
        x,u=sample(X),sample(U)
        orig=draw(X,(max(SIZES),4))
        spare=draw(U,(max(SIZES),K))
        r,p,_=model(x,u)
        local=np.repeat((r>PRICES[:,None]*p)[:,None,:],K,axis=1)
        for name,policies in [('dp',fit(x,u)),('local',local)]:
            W,F=replay(policies,orig,spare)
            active=policies[:,0,0]
            actual=np.array([evaluate(pop,U,pi) for pi in policies])
            for n in SIZES:
                count=F[:,:n].sum(axis=1)
                cost=beta.ppf(1-.05/len(PRICES),count+1,n-count)
                cost[count==n]=1
                values=select(cost[active],W[:,:n].mean(axis=1)[active],actual[active],BUDGET)
                if name=='dp':
                    assert abs(values[0]-ref[rep,n])<1e-6
                out.append((rep,n,name,*values))
    with (BASE/'comparison.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['rep','episodes','method','true_work','true_risk','true_any','prob_stop_at_zero'])
        w.writerows(out)
    for n in SIZES:
        dp,lc=(np.array([r[3:] for r in out if r[1]==n and r[2]==m]) for m in ['dp','local'])
        diff=dp[:,0]-lc[:,0]
        print(n,dp.mean(axis=0),lc.mean(axis=0),'diff,SE',diff.mean(),diff.std(ddof=1)/np.sqrt(REPS),'unsafe',sum(lc[:,1]>BUDGET))
if __name__=='__main__':
    run()
