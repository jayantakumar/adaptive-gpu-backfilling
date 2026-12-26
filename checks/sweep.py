# SPDX-License-Identifier: MIT
"""Fresh paired trials with different menu sizes and risk limits. See checks/README.md."""
import csv
import numpy as np
from scipy.stats import beta, binom
from experiment import BASE, evaluate, workload, model
from validation import K, SIZES, N_FIT, REPS, fit, PRICES, replay

BUDGETS=(.01,.02,.04)
SEED=20261227


def vertex(c,w,budget):
    """Indices and weights for a risk-feasible optimal vertex. Index 0 means stop."""
    c=np.r_[0.,c]; w=np.r_[0.,w]
    lo=np.flatnonzero(c<=budget); hi=np.flatnonzero(c>budget)
    i=lo[w[lo].argmax()]
    best=np.array([i]); weight=np.ones(1)
    if len(hi):
        q=(budget-c[lo,None])/(c[hi]-c[lo,None])
        obj=w[lo,None]+q*(w[hi]-w[lo,None])
        a,b=np.unravel_index(obj.argmax(),obj.shape)
        if obj[a,b]>w[i]:
            best=np.array([lo[a],hi[b]])
            weight=np.array([1-q[a,b],q[a,b]])
    assert weight @ c[best]<=budget+1e-10
    return best,weight


def payoff(c,w,budget,pop):
    idx,weights=vertex(c,w,budget)
    return weights@np.vstack([np.zeros(3),pop])[idx]


def order_cut(n,budget,alpha=.05):
    # r = largest integer with Pr{Bin(n,budget) < r} <= alpha.
    r=int(binom.ppf(alpha,n,budget))
    if binom.cdf(r,n,budget)<=alpha:
        r+=1
    assert binom.cdf(r-1,n,budget)<=alpha<binom.cdf(r,n,budget)
    return r


def ordered(fails,coins,budget,pop):
    """Ordered from least to most aggressive after stop. Same coin across all mixtures."""
    assert not np.any(fails[:-1] & ~fails[1:])
    m,n=fails.shape
    r=order_cut(n,budget)
    if r==0:
        return np.zeros(3)
    z=m-fails.sum(axis=0)+coins
    x=min(float(m),np.partition(z,r-1)[r-1])
    j=int(x)
    v=np.vstack([np.zeros(3),pop])
    return v[j] if j==m else v[j]+(x-j)*(v[j+1]-v[j])


def cp(count,n,divisor):
    b=beta.ppf(1-.05/divisor,count+1,n-count)
    b[count==n]=1.
    return b


def test():
    out=[]
    X,U=workload(); pop=model(X,U)
    count_rules=np.zeros((2,K,len(X)-1),bool)
    count_rules[0,0]=True; count_rules[1,:2]=True
    for rep,seed in enumerate(np.random.SeedSequence(SEED).spawn(REPS)):
        rng=np.random.default_rng(seed)
        def draw(law,shape):
            return rng.choice(len(law),shape,p=law)
        def hist(law):
            return np.bincount(draw(law,N_FIT),minlength=len(law))/N_FIT
        x,u=hist(X),hist(U)
        rows=model(x,u)
        rules=fit(x,u)
        assert not ((~rules[:-1])&rules[1:]).any()
        local=np.repeat((rows[0]>PRICES[:,None]*rows[1])[:,None,:],K,axis=1)
        pred=np.array([evaluate(rows,u,policy) for policy in rules])
        org=draw(X,(max(SIZES),4)); spare=draw(U,(max(SIZES),K))
        coins=rng.random(max(SIZES))
        for name,actions in [('dp',rules),('local',local),('counts',count_rules)]:
            actual=np.array([evaluate(pop,U,policy) for policy in actions])
            W,F=replay(actions,org,spare)
            for n in SIZES:
                w=W[:,:n].mean(axis=1); count=F[:,:n].sum(axis=1)
                bounds=cp(count,n,len(w))
                for eps in BUDGETS:
                    def put(method,v):
                        out.append((rep,n,eps,method,*v))
                    put(name,payoff(bounds,w,eps,actual))
                    if name=='dp':
                        idx,_=vertex(pred[:,1],pred[:,0],eps)
                        use=idx[idx>0]-1
                        put('dp2',payoff(cp(count[use],n,2),w[use],eps,actual[use]))
                        put('oracle_menu',payoff(actual[:,1],actual[:,0],eps,actual))
                        put('ordered',ordered(F[::-1,:n],coins[:n],eps,actual[::-1]))
    with (BASE/'sweep.csv').open('w',newline='') as f:
        z=csv.writer(f)
        z.writerow(['rep','episodes','budget','method','work','risk','any'])
        z.writerows(out)
    for eps in BUDGETS:
        for n in SIZES:
            if eps>.01 and n!=max(SIZES):
                continue
            print('budget',eps,'n',n)
            def sample(label):
                return np.array([r[4:] for r in out if r[1:4]==(n,eps,label)])
            for label in ('counts','dp2','dp','local','ordered','oracle_menu'):
                a=sample(label)
                diff=a[:,0]-sample('dp')[:,0]
                print(label,np.round(a.mean(axis=0),6),'unsafe',sum(a[:,1]>eps+1e-12),
                      'diff to dp',round(diff.mean(),5),'paired SE',round(diff.std(ddof=1)/np.sqrt(REPS),5))
            d=sample('dp2')[:,0]-sample('counts')[:,0]
            print('dp2-counts',d.mean(),d.std(ddof=1)/np.sqrt(REPS))
if __name__=='__main__':
    test()
