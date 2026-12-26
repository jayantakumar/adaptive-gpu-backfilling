# SPDX-License-Identifier: MIT
"""Trace compatibility screens, not a counterfactual replay. Record unique matching starts and incumbent gaps."""
from zipfile import ZipFile
import argparse
import heapq
from pathlib import Path

import pandas as pd
import numpy as np

METRICS=['waits','later','repeated','solo','one_short','multiple_one_short',
         'all_originals_single','successive','immediate']
def before(starts,ends,widths):
    """GPU demand active at t from jobs started strictly before t and ending after t."""
    def total(times,side):
        order=np.argsort(times)
        return np.r_[0,np.cumsum(widths[order])][np.searchsorted(times[order],starts,side=side)]
    return total(starts,'left')-total(ends,'right')


def release_gaps(s,e,w):
    """Two earliest incumbent unit departures just before each start. Exclude ties at start."""
    result=np.full(len(s),-1,dtype=np.int64)
    heap=[]
    for i,t in enumerate(s):
        if i==0 or s[i-1]!=t:
            while heap and heap[0]<=t:
                heapq.heappop(heap)
            if len(heap)>=2:
                first=heapq.heappop(heap)
                result[i]=heap[0]-first
                heapq.heappush(heap,first)
        else:
            result[i]=result[i-1]
        for _ in range(min(2,w[i])):
            heapq.heappush(heap,e[i])
    return result


def measure(a,s,e,w,capacity):
    """All input vectors refer to one physical + virtual cluster."""
    assert (e>s).all() and (s>=a).all()
    idx=np.argsort(s,kind='stable')
    a,s,e,w,c=(v[idx] for v in (a,s,e,w,capacity))
    unique=np.r_[True,s[1:]!=s[:-1]]&np.r_[s[:-1]!=s[1:],True]
    used=before(s,e,w)
    has_wide=before(s,e,w*(w>1))>0
    spare=c-used
    assert (used>=0).all()
    targets=np.flatnonzero((w>1)&(s>a))
    single=np.flatnonzero(w==1)
    lo=np.searchsorted(s[single],a[targets],side='right')
    hi=np.searchsorted(s[single],s[targets],side='left')
    days=s//86400
    ends=np.sort(e)
    gap=release_gaps(s,e,w)
    seen=set(); immediate=set(); extra=np.zeros(2,dtype=int)
    # If exactly one GPU-job completion
    # occurs between consecutive solo starts and it is the new job, the
    # remaining allocation is unchanged at the two epochs.
    out=np.zeros((len(targets),len(METRICS)),dtype=int)
    out[:,0]=1
    for j in np.flatnonzero(lo<hi):
        i=targets[j]
        f=single[lo[j]:hi[j]]
        f=f[a[f]>a[i]]
        if not len(f):
            continue
        out[j,1:3]=[1,s[f[0]]!=s[f[-1]]]
        solo=f[unique[f]]
        out[j,3]=bool(len(solo))
        hits=solo[(spare[solo]==w[i]-1)&(used[solo]>=2)]
        if not len(hits):
            continue
        assert min(gap[hits])>=0
        seen.update(hits)
        extra[0]+=int(max(gap[hits])>30)
        out[j,4:7]=[1,len(hits)>1,any(~has_wide[hits])]
        k=hits[:-1][np.diff(hits)==1]
        if len(k)==0:
            continue
        nxt=s[k+1]
        nend=np.searchsorted(ends,nxt,side='right')-np.searchsorted(ends,s[k],side='right')
        kept=(days[k]==days[k+1])&(e[k]<=nxt)&(nend==1)
        out[j,7:]=[kept.any(),(kept&(e[k]==nxt)).any()]
        first=k[kept&(e[k]==nxt)]
        immediate.update(first)
        extra[1]+=int(np.any(gap[first]>30))
    stats=[*extra,len(seen),sum(gap[i]>30 for i in seen),
           len(immediate),sum(gap[i]>30 for i in immediate)]
    return pd.DataFrame(out,columns=METRICS).groupby(w[targets]).sum(),np.array(stats)


def screen(archive):
    blocks={}; observations={}
    with ZipFile(archive) as z:
        for site in ('Earth','Saturn','Uranus','Venus'):
            pre=f'data/{site}/cluster_'
            cap=pd.read_csv(z.open(pre+'gpu_number.csv'),index_col='date').drop(columns='total').unstack()
            jobs=pd.read_csv(z.open(pre+'log.csv'),usecols=['vc','gpu_num','submit_time','start_time','end_time'])
            jobs=jobs.loc[jobs.gpu_num>0].reset_index(drop=True)
            w=jobs.gpu_num.to_numpy()
            a,s,e=[pd.to_datetime(jobs[k]).to_numpy(dtype='datetime64[s]').astype('int64')
                   for k in ('submit_time','start_time','end_time')]
            c=cap.reindex(pd.MultiIndex.from_arrays([jobs.vc,jobs.start_time.str[:10]])).to_numpy()
            rows=[measure(a[v],s[v],e[v],w[v],c[v]) for v in jobs.groupby('vc').indices.values()]
            blocks[site]=pd.concat([r[0] for r in rows]).groupby(level=0).sum()
            observations[site]=np.sum([r[1] for r in rows],axis=0)
    blocks['Combined']=pd.concat(blocks.values()).groupby(level=0).sum()
    final=pd.concat(blocks,names=['site','width'])
    all_sites=blocks['Combined'].sum()
    assert tuple(all_sites[:3])==(85088,15944,12619)
    print(all_sites)
    print(blocks['Combined'].loc[2])
    print(blocks['Combined'].loc[8])
    print(final.groupby(level=0).sum().to_string())
    cols=['wait_gap','handoff_wait_gap','starts','starts_gap','handoff_starts','handoff_starts_gap']
    gaps=pd.DataFrame.from_dict(observations,orient='index',columns=cols)
    gaps.loc['Combined']=gaps.sum()
    print(gaps.to_string())
    return final,gaps


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    final,gaps=screen(parser.parse_args().archive)
    base=Path(__file__).resolve().parent
    pd.testing.assert_frame_equal(final,pd.read_csv(base/'trace_states.csv',index_col=[0,1]))
    gaps.to_csv(base/'release_gaps.csv',index_label='site')
