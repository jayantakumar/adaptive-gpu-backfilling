# SPDX-License-Identifier: MIT
"""Companion experiment on the overlapping integer laws. Not the worst-case learner."""
import csv
import numpy as np
from scipy.stats import beta
from experiment import BASE, evaluate,model,workload,solve

PRICES = np.r_[0.,np.linspace(800,3600,29)]
BUDGET,DELTA,K,SEED=0.01,30,8,20261226
N_FIT,REPS=4000,100
SIZES=(250,1000,4000,16000)


def fit(X,U):
    rows=model(X,U)
    h=len(U)-1
    V=np.zeros((len(PRICES),h))
    options=[]
    for j in range(K):
        future=np.stack([np.convolve(f[::-1],U)[:h][::-1] for f in V])
        q=rows[0]-PRICES[:,None]*rows[1]+future
        options.append(q>0)
        V=np.maximum(0,q)
    return np.stack(options[::-1],axis=1)


def replay(actions,originals,extras):
    """All prices share validation paths. Record physical benefit and harm."""
    ab=np.sort(originals,axis=1)
    A,B=ab[:,0],ab[:,1]
    W=np.zeros((len(actions),len(A)),dtype=np.int32)
    violation=np.zeros_like(W,dtype=bool)
    running=np.ones_like(violation)
    t=np.zeros_like(A)
    for i in range(K):
        hit=actions[:,i,np.minimum(t,actions.shape[-1]-1)]
        running &= (t<A) & hit
        end=t+extras[:,i]
        W+=running*np.maximum(0,np.minimum(end,A)-t)
        violation |= running & (np.minimum(end,B)>A+DELTA)
        t=end
    return W,violation


def choose(cost,work,truth):
    """Enumerate LP vertices, including mixing with the known stop policy."""
    c=np.r_[0.,cost]
    w=np.r_[0.,work]
    vals=np.vstack([np.zeros(3),truth])
    low=np.flatnonzero(c<=BUDGET)
    high=np.flatnonzero(c>BUDGET)
    j=low[w[low].argmax()]
    result=vals[j]
    if len(high):
        p=(BUDGET-c[low,None])/(c[high]-c[low,None])
        total=w[low,None]+p*(w[high]-w[low,None])
        a,b=np.unravel_index(total.argmax(),total.shape)
        if total[a,b]>w[j]:
            result=(1-p[a,b])*vals[low[a]] + p[a,b]*vals[high[b]]
    return result


def main():
    X,U=workload()
    truth=model(X,U)
    best,_=solve(truth,U,K,BUDGET)
    bounds={}
    for n in SIZES:
        bounds[n]=np.r_[beta.ppf(1-.05/len(PRICES),np.arange(1,n+1),n-np.arange(n)),1.]
    out=[]
    for rep,seed in enumerate(np.random.SeedSequence(SEED).spawn(REPS)):
        rng=np.random.default_rng(seed)
        def draw(law,size):
            return rng.choice(len(law),size,p=law)
        def sample(law):
            return np.bincount(draw(law,N_FIT),minlength=len(law))/N_FIT
        actions=fit(sample(X),sample(U))
        actual=np.array([evaluate(truth,U,a) for a in actions])
        original=draw(X,(max(SIZES),4))
        spare=draw(U,(max(SIZES),K))
        work,fail=replay(actions,original,spare)
        if rep==0:
            for i in range(20):
                for j,policy in enumerate(actions):
                    t=0
                    a,b=sorted(original[i])[:2]
                    for row,u in zip(policy,spare[i]):
                        if t>=a or not row[t]:
                            break
                        t+=u
                    assert min(t,a)==work[j,i]
                    assert (min(t,b)>a+DELTA)==fail[j,i]
        for n in SIZES:
            w=work[:,:n].mean(axis=1)
            count=fail[:,:n].sum(axis=1)
            for label,c in [('raw',count/n),('certified',bounds[n][count])]:
                z=choose(c,w,actual)
                out.append((rep,n,label,*z))
                if z[1]<=BUDGET:
                    assert z[0]<best[0]+1e-7
    with (BASE/'validation.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['rep','episodes','method','true_work','true_risk','true_any'])
        writer.writerows(out)
    for n in SIZES:
        for label in ('raw','certified'):
            z=np.array([r[3:] for r in out if r[1]==n and r[2]==label])
            print(n,label,'mean work, risk, any',z.mean(axis=0),'unsafe',sum(z[:,1]>BUDGET),
                  'SE of work',z[:,0].std(ddof=1)/np.sqrt(REPS))
if __name__=='__main__':
    main()
