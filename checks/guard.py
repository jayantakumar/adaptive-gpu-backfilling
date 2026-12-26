# SPDX-License-Identifier: MIT
"""Stress-test Algorithm 1 at small samples, on an exact integer time lattice."""
import csv,math
import numpy as np
from scipy.stats import beta
from scipy.optimize import linprog
from experiment import BASE, evaluate, model, workload, solve
from validation import BUDGET, DELTA, K, N_FIT, REPS, SEED, replay

H,ETA=240,.10
M=1+math.ceil(32/(BUDGET*ETA))
PRICES=np.linspace(0,4/BUDGET,M)*H
CUT=H*ETA/8
CAP=(1-ETA/8)*BUDGET


def fit(originals,U):
    """Exact terminal and crossing estimates for paired tuples, not product marginals."""
    orig=np.sort(originals.reshape(-1,4),axis=1)
    A,B=orig[:,:2].T
    t=np.arange(H)
    g=np.minimum(A[:,None],np.arange(H+1)).mean(axis=0)
    p=((t<A[:,None]) & (t>(A+DELTA-U)[:,None]) &
       (B[:,None]>A[:,None]+DELTA)).mean(axis=0)
    law=np.bincount(U,minlength=H+1)/len(U)
    idx=np.minimum(t[:,None]+np.arange(1,H+1),H)
    r=g[idx]@law[1:]-g[:H]
    def stage(prices):
        V=np.zeros((len(prices),H))
        actions=[]
        for _ in range(K):
            future=np.stack([np.convolve(v[::-1],law)[:H][::-1] for v in V])
            V=np.maximum(0,r+future-prices[:,None]*p)
            actions.append(V>CUT)
        return np.stack(actions[::-1],axis=1)
    # Value is nonincreasing in price. Every skipped initial action is stop.
    lo,hi=-1,M
    while hi>lo+1:
        mid=(hi+lo)//2
        if stage(PRICES[mid:mid+1])[0,0,0]:
            lo=mid
        else:
            hi=mid
    if hi==0:
        return np.zeros((0,K,H),bool)
    rules=stage(PRICES[:hi])
    assert rules[:,0,0].all() and not ((~rules[:-1])&rules[1:]).any()
    # Nested binary maps. Identical sums imply identical maps.
    keep=np.r_[True,np.diff(rules.sum(axis=(1,2)))!=0]
    return rules[keep]


def select(c,w,pop,cap):
    """LP over the active candidates plus a known zero-cost stop option."""
    lp=linprog(-w,A_ub=np.vstack([c,np.ones(len(w))]),b_ub=[cap,1],
               method='highs-ds')
    assert lp.success and c@lp.x<=cap+1e-9
    return [*(lp.x@pop),max(0.,1-lp.x.sum())]


def run(rep,seed,X,U,population):
    rng=np.random.default_rng(seed)
    draw=lambda law,shape:rng.choice(len(law),size=shape,p=law)
    rules=fit(draw(X,N_FIT),draw(U,N_FIT)[:N_FIT//4])
    labs=('guard','guard_cp')
    if not len(rules):
        return [(rep,0,label,0.,0.,0.,1.) for label in labs]
    original=draw(X,(16000,4))
    spare=draw(U,(16000,K))
    pop=np.array([evaluate(population,U,a) for a in rules])
    # All candidates take the first action. Replay in small blocks.
    counts=[]; work=[]
    for start in range(0,len(rules),24):
        W,F=replay(rules[start:start+24],original,spare)
        counts.extend(F.sum(axis=1))
        work.extend(W.mean(axis=1))
    x=np.asarray(counts)
    raw=x/len(spare)
    upper=beta.ppf(1-.05/len(rules),x+1,len(spare)-x)
    upper[x==len(spare)]=1
    assert np.all(upper>=raw)
    return [(rep,len(rules),label,*select(c,np.array(work),pop,cap))
            for label,c,cap in zip(labs,(raw,upper),(CAP,BUDGET))]


if __name__=='__main__':
    X,U=workload()
    population=model(X,U)
    best=solve(population,U,K,BUDGET)[0][0]
    out=[]
    for rep,seed in enumerate(np.random.SeedSequence(SEED).spawn(REPS)):
        out.extend(run(rep,seed,X,U,population))
    with (BASE/'guard.csv').open('w',newline='') as f:
        wr=csv.writer(f)
        wr.writerow(['rep','active_maps','method','true_work','true_risk','true_any','prob_stop_at_zero'])
        wr.writerows(out)
    print('Mean menu size',np.mean([r[1] for r in out]),'cut',CUT,'prices',M)
    for label in ('guard','guard_cp'):
        z=np.array([r[3:] for r in out if r[2]==label])
        print(label,'mean work/risk/any/stop',z.mean(axis=0),'unsafe',sum(z[:,1]>BUDGET),
              'SE of work',z[:,0].std(ddof=1)/np.sqrt(REPS),'oracle minus mean',best-z[:,0].mean())
    z=math.log(8*(M+1)/.05)
    ell=math.ceil(4096*z/(BUDGET*ETA**2))
    m=1
    while K*(4/BUDGET)*math.log(100*M*(K+1)*(3+2*m*(3+K*(1+8/BUDGET)))/.05)/m>(ETA/16)**2/16384:
        m*=2
    print('Sufficient sizes for Algorithm 1',m,ell)
