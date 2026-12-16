"""Independent offline reader for DARWIN 1.x. No dependencies, USB or network.
Usage: python tools/replay.py /path/to/individual.json [--task 3 --steps 00000 10000]
"""
from pathlib import Path
import argparse
import json

ALL=(1<<32)-1
DEFAULT=0x6d31ac47
COLS=[sum(((row>>i)&1)<<row for row in range(32)) for i in range(5)]

def check(ok,what):
    if not ok:
        raise ValueError(what)

def mix(n):
    n&=ALL
    n=((n^(n>>16))*0x7feb352d)&ALL
    n=((n^(n>>15))*0x846ca68b)&ALL
    return n^(n>>16)

def step_seed(seed,n):
    return mix(seed^mix(n&ALL)^mix((n>>32)+47))

class RNG:
    def __init__(self,x):
        self.x=x
    def draw(self):
        self.x=(self.x+0x9e3779b9)&ALL
        return mix(self.x)
    def below(self,n):
        return self.draw()*n>>32

def holdout(table):
    rng=RNG(mix(table^0x7f4a7c15))
    test=0
    for bit in (0,1):
        pool=[i for i in range(32) if (table>>i)&1==bit]
        for k in range(4):
            j=rng.below(len(pool))
            test |= 1<<pool[j]
            pool[j]=pool[-1]
            pool.pop()
    return test

def depth(epoch):
    if epoch<1024 or not epoch%4:
        return 0
    return 8 if epoch<4096 else 16 if epoch<16384 else 24 if epoch<65536 else 36

def reversible(rng,n):
    v=COLS.copy()
    for j in range(n):
        target=0 if j+1==n else rng.below(5)
        i=(target+1+rng.below(4))%5
        other=[k for k in range(5) if k not in (i,target)]
        k=other[rng.below(3)]
        x=v[i]^((0-rng.below(2))&ALL)
        y=v[k]^((0-rng.below(2))&ALL)
        v[target]^=(x&y) if rng.below(4) else x
    return v[0]

def tables(seed,epoch):
    rng=RNG(step_seed(seed^0xa11ca7e5,epoch))
    logic=relation=0
    for index in range(32):
        a,b,c,d,e=[(index>>i)&1 for i in range(5)]
        logic|=((a^b) if e else (c^d))<<index
        relation|=(e if (a==b)==(c==d) else 1-e)<<index
    while True:
        x=[]
        for i,col in enumerate(COLS):
            j=rng.below(i+1)
            x.append(col)
            x[-1],x[j]=x[j],x[-1]^(ALL if rng.below(2) else 0)
        t=rng.below(4)
        a,b,c,d,e=x
        left,right=[(a&b,c|d),(a^b,c^d),((a&b)^c,(c|d)^b),(a^b^c,b^c^d)][t]
        challenge=(e&left)|(~e&right)
        if challenge not in (logic,relation):
            break
    n=depth(epoch)
    if n:
        aug=RNG(step_seed(seed^0x2a78310b,epoch))
        for _ in range(24):
            candidate=reversible(aug,n)
            if candidate not in (logic,relation) and all(
                    (candidate^(candidate>>(1<<i)))&~COLS[i] for i in range(5)):
                challenge=candidate
                break
    return {0:logic,5:relation,6:challenge}

def deck(tables,seed,ood):
    """Lists of (observation[5], label, scoring mask). Words contain 32 lanes."""
    r=RNG(seed)
    tasks=[[] for _ in range(7)]
    for task,table in tables.items():
        h=holdout(table)
        tasks[task].append((COLS,table,h if ood else ALL^h))
    mem=[0,0]
    prev,now,context=[r.draw() for _ in range(3)]
    ylast=0
    for t in range(32 if ood else 12):
        m,f,a,b=[[r.draw() for _ in range(5)] for _ in range(4)]
        if t<2:
            m[1]=t*ALL
            m[2]=ALL
        else:
            for _ in range(3 if ood else 1):
                m[2]&=r.draw()
        for k in range(2):
            mask=m[2]&(m[1] if k else ~m[1])
            mem[k]=(mem[k]&~mask)|(mask&m[0])
        y=(mem[0]&~m[3])|(mem[1]&m[3])
        tasks[1].append((m,y,ALL^m[2]))
        f[0]=now
        if ood:f[1]|=r.draw()
        prev,now=now,prev^(now&f[1])
        tasks[2].append((f,now,ALL if t else 0))
        if t:
            flips=ALL
            for _ in range(2 if ood else 4):flips&=r.draw()
            context^=flips
        a[1]=ylast
        ylast=a[0]^context
        tasks[3].append((a,ylast,ALL if t else 0))
        span=4 if ood else 2
        k=t%span
        b[3]=ALL if k==0 else 0
        b[4]=ALL if k==span-1 else 0
        if not k: rewards=b[:2]
        if k==span-1:
            # Independent scoring by direct path-value comparison for each lane.
            correct=mask=0
            for lane in range(32):
                swap=b[2]>>lane&1
                value=[((b[i]>>lane)&1)+2*((rewards[i^swap]>>lane)&1) for i in (0,1)]
                if value[0]!=value[1]:
                    mask|=1<<lane
                    correct|=int(value[1]>value[0])<<lane
        else:
            mask=correct=0
        tasks[4].append((b,correct,mask))
    return tasks

def suites(seed,generation):
    """Reconstruct training, in-regime and held-out examples independently."""
    idx=max(0,generation-1)
    target=tables(seed,idx//32768)
    trains=RNG(step_seed(seed^0x4bad881d,idx//1024))
    train=[deck(target,trains.draw(),False) for _ in range(2)]
    a=RNG(step_seed(seed^0x39d80bdd,generation))
    iid=[deck(target,a.draw(),False) for _ in range(8)]
    ood=[deck(target,a.draw(),True) for _ in range(8)]
    return train,iid,ood

def proof_suites(seed=DEFAULT):
    target=tables(seed,0)
    rng=RNG(mix(seed^0x57c48a11))
    return [[deck(target,rng.draw(),True) for _ in range(8)] for _ in range(4)]

class Genome:
    def __init__(self,encoded):
        check(isinstance(encoded,str) and 22<=len(encoded)<=238,'Genome size')
        data=bytes.fromhex(encoded)
        self.family,n,self.output=data[:3]
        self.next=list(data[3:7])
        check(0<=self.family<4 and 1<=n<=28 and len(data)==7+n*4 and max(data[2:7])<14+n,'Header')
        self.nodes=[]
        for k in range(n):
            op,a,b,c=data[7+4*k:11+4*k]
            check(max(a,b,c)<14+k,'Invalid or forward edge')
            self.nodes.append((op,a,b,c))

    def step(self,task,x,state):
        """Scalar stepping API for reuse. X0 comes first in x."""
        check(type(task) is int and 0<=task<=6,'Task')
        check(len(x)==5 and len(state)==4 and all(i in (0,1) for i in [*x,*state]),'Binary inputs')
        bits=[*x,task&1,(task>>1)&1,(task>>2)&1,0,1,*(state if self.family else [0]*4)]
        for op,a,b,c in self.nodes:
            bits.append(op>>(bits[a]+2*bits[b]+4*bits[c])&1)
        return bits[self.output],[bits[i] for i in self.next] if self.family else [0]*4

    def answers(self,frames,task,memory=True):
        # A separate implementation builds each Boolean function by Shannon
        # expansion, including inactive nodes, on 32 independent lanes.
        state=[0]*4
        flags=[ALL if task&(1<<i) else 0 for i in range(3)]
        for x,y,mask in frames:
            v=[*x,*flags,0,ALL,*state]
            for op,i,j,k in self.nodes:
                a,b,c=v[i],v[j],v[k]
                pairs=[0,ALL^a,a,ALL]
                lo=(pairs[op&3]&~b)|(pairs[op>>2&3]&b)
                hi=(pairs[op>>4&3]&~b)|(pairs[op>>6&3]&b)
                v.append((lo&~c)|(hi&c))
            if self.family and memory:
                state=[v[k] for k in self.next]
            yield v[self.output],y,mask

    def score(self,decks,memory=True):
        values=[]
        for task in range(7):
            correct=total=0
            for d in decks:
                for answer,y,mask in self.answers(d[task],task,memory):
                    correct+=(~(answer^y)&mask).bit_count()
                    total+=mask.bit_count()
            values.append((10000*correct+total//2)//total)
        return values+[(sum(values)+3)//7]

def replay(doc):
    if doc['format']=='darwin.discovery.v1':
        item=doc['leader'];focus=7
    else:
        check(doc['format']=='darwin.genome.v1','Unknown format')
        item=doc;focus=doc['focus']
    model=Genome(item['cell']['g'])
    seed=doc['seed']; generation=doc['generation']
    task=tables(seed,doc['epoch'])[6]
    check(task==doc['table'] and holdout(task)==doc['held'],'Mismatched problem')
    train,iid,ood=suites(seed,generation)
    results={'train':model.score(train),'iid':model.score(iid),'ood':model.score(ood),
             'no_memory':model.score(ood,False)[focus]}
    check(results['train']==item['cell']['train'],'Training score differs')
    for key in ('iid','ood','no_memory'):
        check(results[key]==item[key],key+' score differs')
    if 'proofs' in doc:
        scores=[model.score(group)[:6] for group in proof_suites(seed)]
        proof=doc['proofs'][doc['side']]
        results['proof']=(sum(map(sum,scores))+12)//24
        check(results['proof']==proof['mean'],'Confirmation score differs')
    return model,results

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('individual',type=Path)
    parser.add_argument('--task',type=int,default=0,choices=range(7))
    parser.add_argument('--steps',nargs='*',default=[])
    args=parser.parse_args()
    check(args.individual.stat().st_size<65536,'File too large')
    model,result=replay(json.loads(args.individual.read_bytes()))
    print(json.dumps({'verified':True,'basis_points':result}))
    memory=[0]*4
    for raw in args.steps:
        output,next_state=model.step(args.task,[int(v) for v in raw],memory)
        print(raw,memory,'->',output,next_state)
        memory=next_state

if __name__=='__main__':
    main()
