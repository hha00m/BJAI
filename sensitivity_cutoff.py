"""Section 4.5: learner results without repositories holding files dated on or after
2021-06-29, and with authors as clusters. Run from the package root; uses stored scores only.
Labels: all = as in the paper, clean = stricter cutoff, owner = author clusters."""
import json,zlib,sys,numpy as np
from collections import defaultdict
from math import comb
B=1000
H=[json.loads(l) for l in open('data/human_unit_index.jsonl')]; A={u['id']:u for u in map(json.loads,open('data/ai_units.jsonl'))}; HI={h['id']:h for h in H}
I=json.load(open('results/items.json')); U=[A.get(i) or HI[i] for i in I['units']]; nU=len(U)
y=np.array([u['id'] in A for u in U]).astype(int); pool=np.array([u['pool'] for u in U]); src=np.array([u['source'] for u in U]); task=np.array([u['task'] for u in U])
X=[h for h in H if h['pool']=='EXP-SCR']; xs=np.array([h['source'] for h in X])
ck=np.array([('T:'+t) if p.startswith('NOV') else 'S:'+s for p,s,t in zip(pool,src,task)])
DATES=json.load(open('data/learner_last_dates.json'))
late={s for s,d in DATES.items() if d>='2021-06-29'}
clean=np.array([s not in late for s in src])
def owner(s): 
    return s.split('__')[0] if '__' in s else s.split('_')[0]
ok=np.array([k if p.startswith('NOV') or '==' in s else 'S:'+owner(s) for k,p,s in zip(ck,pool,src)])
DET=['STY','CHR','PPL','GBM']
def sets(keys,name):
    rng=np.random.RandomState(zlib.crc32(name.encode())%(2**31)); cl=defaultdict(list)
    for i,k in enumerate(keys): cl[k].append(i)
    st=[np.array(v) for k,v in cl.items() if k.startswith('T:')]; cs=[np.array(v) for k,v in cl.items() if not k.startswith('T:')]; out=[]
    for _ in range(B):
        p=[s[rng.randint(0,len(s),len(s))] for s in st]
        if cs: p+=[cs[j] for j in rng.randint(0,len(cs),len(cs))]
        out.append(np.concatenate(p))
    return out
def st(F,keys,name,rd):
    S=sets(keys,name); bs=np.array([F[rd[b],S[b]].mean() for b in range(B)]); return F.mean(),bs
ci=lambda b:(np.percentile(b,2.5),np.percentile(b,97.5))
out={}
for reg in 'GD':
    z=np.load(f'results/scores_{reg}.npz'); e=np.load(f'results/scores_extra_{reg}.npz'); reps=sorted({int(k.split('|')[1]) for k in z.files}); rd=np.random.RandomState(7).randint(0,len(reps),B)
    for d in DET:
        F=[]
        for r in reps:
            s=z[f'{d}|{r}|s'][:nU].astype(float); t=float(z[f'{d}|{r}|t5']) if f'{d}|{r}|t5' in z.files else z[f'{d}|{r}|t5u'].astype(float); F.append(s>t)
        F=np.array(F,float)
        E=[]
        for r in reps:
            s=e[f'{d}|{r}|s'];t=e[f'{d}|{r}|t5']; E.append((s>t).astype(float) if s.ndim==1 else (s>t[:,None]).mean(0))
        E=np.array(E); scr=st(E,np.array(['S:'+s for s in xs]),'EXP-SCR',rd)
        for lab,mask,keys in (('all',np.ones(nU,bool),ck),('clean',clean,ck),('owner',np.ones(nU,bool),ok)):
            g={}
            for p in ['LRN-EN','LRN-L2','EXP-EN']:
                ix=np.where((pool==p)&(y==0)&mask)[0]; g[p]=st(F[:,ix],keys[ix],p,rd)+(len(ix),len(set(keys[ix])))
            o={}
            for p in ['LRN-EN','LRN-L2']:
                ix=np.where((pool==p)&(y==0)&mask)[0]; sk=np.array([k for k in keys[ix]]); v=[]
                for r in range(len(reps)):
                    v.append(np.mean([1-comb(int(m.sum())-int(F[r,ix][m].sum()),10)/comb(int(m.sum()),10) for k in np.unique(sk) for m in [sk==k] if m.sum()>=10]))
                ai=np.where((pool==p)&(y==1))[0]; t=F[:,ai].mean(); f=g[p][0]
                o[p]=dict(n=g[p][2],cl=g[p][3],fpr=100*f,ci=[100*c for c in ci(g[p][1])],risk=100*np.mean(v),ppv=100*.1*t/(.1*t+.9*f))
            rat=lambda a,b:(a[0]/b[0] if b[0] else None,*ci(a[1]/np.maximum(b[1],1e-9)))
            o['lrn/exp']=rat(g['LRN-EN'],g['EXP-EN']); o['lrn/scr']=rat(g['LRN-EN'],scr); o['l2/en']=rat(g['LRN-L2'],g['LRN-EN'])
            out[f'{reg}|{d}|{lab}']=o
json.dump(out,open('results/sensitivity_cutoff.json','w'),default=float,indent=1)
M=json.load(open('results/metrics.json')); mx=0
f=lambda t:'%.2f [%.2f, %.2f]'%tuple(t) if t[0] is not None else '-'
for reg in 'GD':
    for d in DET:
        o=out[f'{reg}|{d}|all']; m=M[reg]
        for p in ['LRN-EN','LRN-L2']:
            q=m['fpr'][d][p]; mx=max(mx,abs(o[p]['fpr']/100-q['fpr']),abs(o[p]['ci'][0]/100-q['lo']),abs(o[p]['ci'][1]/100-q['hi']),abs(o[p]['risk']/100-m['learner_risk'][d][p+'|k10']))
        r=m['ratios'][d]['l2_learn']; mx=max(mx,abs(r['lo']-o['l2/en'][1]),abs(r['hi']-o['l2/en'][2]))
print('max deviation from stored metrics',mx); print('late repos',sorted(late))
for k,o in out.items(): print(k,*[f"{p} n{o[p]['n']}/{o[p]['cl']} {o[p]['fpr']:.1f} [{o[p]['ci'][0]:.1f}, {o[p]['ci'][1]:.1f}] risk{o[p]['risk']:.0f} ppv{o[p]['ppv']:.0f}" for p in('LRN-EN','LRN-L2')],'| L/lib',f(o['lrn/exp']),'| L/scr',f(o['lrn/scr']),'| L2/EN',f(o['l2/en']))
