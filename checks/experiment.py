# SPDX-License-Identifier: MIT
"""Exact two-launch arithmetic and finite-law dynamic programming. No simulation."""
import csv
from pathlib import Path
from fractions import Fraction as Q
from math import comb
import numpy as np

BASE = Path(__file__).resolve().parent


def example(eps):
    e = Q(str(eps))
    w, h, b = Q(49,100), Q(2,100), Q(9,10)**4
    c = Q(4,10)*Q(9,10)**3
    a = sum(Q(comb(4,i)*9**(4-i),10000)*(99+Q(2,i+1)) for i in range(1,5))
    mean = a + Q(947,5)*b
    r = 110*w + h*(a + b*170)
    p = c*h
    r0 = r + h*b*(Q(947,5)-170)
    def short(t):
        return w*(25+a-(1-b)*t+85*b)+h*(mean-t)
    def middle(t):
        return w*(2*(a-(1-b)*t)+110*b)+h*(mean-t)
    ps, pm = c*h, c*(h+w)
    assert r0/p > short(24)/ps > short(26)/ps > middle(84)/pm > middle(86)/pm
    clip = lambda z: max(Q(0), min(Q(1),z))
    q,u,v = clip(e/p),clip((e-p)/(w*ps)),clip((e-p-w*ps)/(w*pm))
    def add(f,t,x):
        return x*w*f(t+x)
    work = q*r0+add(short,24,u)+add(middle,84,v)
    anydelay = q*h + w*u*(w*(1-b)+h) + w*v*(2*w*(1-b)+h)
    w2 = r0 + add(short,24,1)+add(middle,84,1)
    p2 = p+w*(ps+pm)
    assert r/p > w2/p2
    mix = clip((e-p)/(p2-p))
    fixed = r*q + (w2-r)*mix
    anyfixed = q*h*(1-b) + mix*(h*b+w*(3*w*(1-b)+2*h))
    return tuple(map(float, (work,anydelay,fixed,anyfixed,84+2*v)))


def distribution(components,H):
    times = np.arange(1,H+1)
    law = np.zeros(H+1)
    for weight,mu,sigma in components:
        y = np.exp(-0.5*((times-mu)/sigma)**2)
        law[1:] += weight*y/y.sum()
    assert abs(law.sum()-1)<1e-12
    return law


def model(X,U,b=4,d=30):
    """Expected work, violation and any-delay coefficients by virtual time."""
    H = len(X)-1
    tail = lambda a: np.r_[np.cumsum(a[:0:-1])[::-1],0.]
    F,G = tail(X),tail(U)
    r = np.array([np.dot(F[t:H]**b,G[:H-t]) for t in range(H)])
    def risk(lag):
        p = np.zeros(H)
        for t in range(H-lag):
            j = np.arange(t+1,H-lag+1)
            p[t] = np.sum(b*X[j]*F[j+lag]**(b-1)*G[j+lag-t])
        return p
    return np.array([r,risk(d),risk(0)])


def evaluate(rows,U,rule):
    """Forward virtual probability flow across states, independent of dual recursion."""
    H = len(U)-1
    mass = np.eye(1,H)[0]
    out = np.zeros(3)
    for take in rule:
        launched = mass*take
        out += rows @ launched
        mass = np.convolve(launched,U)[:H]
    return out


def price_policy(rows,U,K,price):
    H = len(U)-1
    actions = []
    V = np.zeros(H)
    for _ in range(K):
        q = rows[0] - price*rows[1] + np.convolve(V[::-1],U)[:H][::-1]
        V = np.maximum(0,q)
        actions.append(q>0)
    result = evaluate(rows,U,actions[::-1])
    assert abs(result[0]-price*result[1]-V[0]) < 1e-8
    return result,V[0]


def solve(rows,U,K,eps):
    lo,hi = 0.,len(U)/eps
    a,_ = price_policy(rows,U,K,lo)
    if a[1]<=eps:
        return a,0.
    b,_ = price_policy(rows,U,K,hi)
    assert b[1]<=eps
    for _ in range(55):
        price = (lo+hi)/2
        z,value = price_policy(rows,U,K,price)
        if z[1]>eps:
            a,lo=z,price
        else:
            b,hi=z,price
    x = (eps-b[1])/(a[1]-b[1])
    mix = x*a+(1-x)*b
    gap = value+eps*price-mix[0]
    assert abs(gap)<1e-8 and mix[1]<=eps+1e-12
    return mix,abs(gap)


def frontier(out):
    pts = []
    for z in sorted(out,key=lambda z:(z[1],-z[0])):
        if pts and (z[0]<=pts[-1][0] or z[1]==pts[-1][1]):
            continue
        while len(pts)>=2:
            a,b=pts[-2:]
            if (b[0]-a[0])*(z[1]-b[1])>(z[0]-b[0])*(b[1]-a[1]):
                break
            pts.pop()
        pts.append(z)
    return np.array(pts)


def interpolate(pts,e):
    return np.array([np.interp(e,pts[:,1],y) for y in pts.T])


def baselines(rows,U,K):
    H = len(U)-1
    yes = np.ones(H,dtype=bool)
    counts = [evaluate(rows,U,[yes]*j) for j in range(K+1)]
    ratio = np.divide(rows[0],rows[1],out=np.full(H,np.inf),where=rows[1]>0)
    prices = np.unique(ratio[np.isfinite(ratio)])
    local = [evaluate(rows,U,[ratio>p]*K) for p in prices]
    return frontier(counts),frontier([np.zeros(3),counts[-1],*local])


def workload():
    X = distribution([(.12,60,16),(.88,195,23)],240)
    U = distribution([(.75,9,5),(.23,38,14),(.02,120,35)],240)
    return X,U


def main():
    x=example(.01)
    print('Example',x,'improvement',x[0]/x[2]-1)
    assert abs(x[0]-84.33538854324)<1e-9 and abs(x[2]-59.44151708)<1e-8
    X,U = workload()
    rows=model(X,U)
    with (BASE/'frontiers.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['cap','budget','rule','work_seconds','risk','any_delay','dual_gap'])
        for K in [1,2,4,8,16]:
            counts,local=baselines(rows,U,K)
            for eps in [.0025,.005,.01,.02,.04,.08]:
                best,gap=solve(rows,U,K,eps)
                a,l=interpolate(counts,eps),interpolate(local,eps)
                assert best[0]+1e-8>=max(a[0],l[0])
                if eps==.01:
                    print(K,'counts',a,'local',l,'optimal',best)
                for rule,z,g in [('count',a,''),('local',l,''),('optimal',best,gap)]:
                    w.writerow([K,eps,rule,*z,g])


if __name__=='__main__':
    main()
