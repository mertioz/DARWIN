"""Conventional baselines trained on the same initial problems and windows
as the first cycle of each independent, native-DARWIN repeat. CPU only.
"""
import os
for lib in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[lib]='1'
from itertools import permutations,product
from pathlib import Path
import sys
import json
import csv
import time
import numpy as np
from sklearn.linear_model import Perceptron
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
import sklearn
from collect import ROOT
from replay import RNG,DEFAULT,COLS,ALL,tables,holdout,step_seed,suites,deck
from replicates import seed,N

def all_challenges():
    """Enumerate the disclosed grammar, never the seed of the hidden target."""
    hypotheses=set()
    for perm in permutations(COLS):
        for flip in product((0,ALL),repeat=5):
            a,b,c,d,e=tuple(x^y for x,y in zip(perm,flip))
            for u,v in ((a&b,c|d),(a^b,c^d),((a&b)^c,(c|d)^b),(a^b^c,b^c^d)):
                y=(e&u)|(~e&v)
                hypotheses.add(y)
    hypotheses.difference_update(tables(DEFAULT,0)[j] for j in (0,5))
    return np.array(sorted(hypotheses),dtype=np.uint32)

def version_space(table,hidden,hypotheses):
    train_mask=ALL^hidden
    consistent=hypotheses[(hypotheses&train_mask)==(table&train_mask)]
    assert len(consistent)
    # Ties count as 1/2, in expectation. The model consults labels under
    # train_mask only. The remaining truth values are used to score it.
    result=0
    for bit in range(32):
        if not (hidden>>bit)&1: continue
        votes=2*int(np.sum(consistent>>bit&1))-len(consistent)
        if votes==0: result+=.5
        else: result+=int((votes>0)==bool(table>>bit&1))
    return len(consistent),result*1250

def dataset(decks):
    rows=[]
    for d in decks:
        for i,frames in enumerate(d):
            prev=[0]*4
            tag=[ALL if i>>bit&1 else 0 for bit in range(3)]
            for x,y,mask in frames:
                if mask:
                    rows.append((*x,*tag,*prev,y,mask))
                prev=x[:4]
    # Expand the exact 32 bit lanes. A temporal lag never crosses an episode.
    a=np.asarray(rows,dtype=np.uint32)
    b=np.unpackbits(a.astype('<u4',copy=False).view(np.uint8),axis=1,bitorder='little')
    b=b.reshape(len(a),14,32).transpose(0,2,1).reshape(-1,14)
    b=b[b[:,13]!=0]
    x=b[:,:12].astype(np.float32)
    y=b[:,12].astype(np.int32)
    task=(b[:,5]+2*b[:,6]+4*b[:,7]).astype(np.int32)
    code=b[:,:12].astype(np.int32)@(1<<np.arange(12,dtype=np.int32))
    return x,y,task,code

def scores(value,task):
    return [int(np.floor(10000*np.mean(value[task==i])+.5)) for i in range(7)]

def classifiers(s):
    return [('perceptron',Perceptron(max_iter=30,tol=None,random_state=s,n_jobs=1,shuffle=True)),
            ('cart32',DecisionTreeClassifier(criterion='gini',max_leaf_nodes=32,max_depth=8,random_state=s)),
            ('forest32',RandomForestClassifier(n_estimators=32,max_depth=12,random_state=s,
                                                n_jobs=1,max_features='sqrt',bootstrap=True))]

def one(s,hypotheses):
    target=tables(s,0)
    train=[]
    for window in range(32):
        r=RNG(step_seed(s^0x4bad881d,window))
        train.extend(deck(target,r.draw(),False) for _ in range(2))
    _,iids,oods=suites(s,32768)
    x,y,t,code=dataset(train)
    iid=dataset(iids)
    ood=dataset(oods)
    weights=len(y)/(7*np.bincount(t)[t])
    counts=np.bincount(code,minlength=4096)
    lookup=np.sign(np.bincount(code,weights=2*y-1,minlength=4096))
    pred={}
    for name,model in classifiers(s):
        model.fit(x,y,sample_weight=weights)
        pred[name]=[scores(model.predict(xx)==yy,tt) for xx,yy,tt,_ in (iid,ood)]
    pred['echo']=[scores(xx[:,0]==yy,tt) for xx,yy,tt,_ in (iid,ood)]
    pred['table4096']=[scores(np.where(lookup[ids]==0,.5,(lookup[ids]>0)==yy),tt)
                        for _,yy,tt,ids in (iid,ood)]
    for name,q in pred.items():
        assert all(len(v)==7 for v in q)
    k,score=version_space(target[6],holdout(target[6]),hypotheses)
    return pred,len(x),int((counts>0).sum()),k,score

def main():
    start=time.monotonic()
    (ROOT/'results').mkdir(exist_ok=True)
    hypotheses=all_challenges()
    dest=ROOT/'results'/'conventional.csv'
    with dest.open('w',encoding='ascii',newline='') as f:
        cols=['replicate','seed','method','split','n_train','observed_codes','consistent','grammar_bp',
              *(f'task{t}' for t in range(7)),'mean']
        out=csv.DictWriter(f,fieldnames=cols)
        out.writeheader()
        for i in range(N):
            s=seed(i)
            pred,n,known,k,grammar=one(s,hypotheses)
            for name,both in pred.items():
                for split,a in zip(['iid','ood'],both):
                    out.writerow(dict(replicate=i,seed=s,method=name,split=split,n_train=n,
                                   observed_codes=known,consistent=k,grammar_bp=int(grammar),
                                   **{f'task{t}':bp for t,bp in enumerate(a)},mean=(sum(a)+3)//7))
            if (i+1)%8==0:print('Controls',i+1,N,round(time.monotonic()-start,1),flush=True)
    (ROOT/'results/conventional.json').write_text(json.dumps({'numpy':np.__version__,'sklearn':sklearn.__version__,
      'grammar_size':len(hypotheses),'n':N,'seconds':round(time.monotonic()-start,2)},indent=2)+'\n',encoding='ascii')

if __name__=='__main__':main()
