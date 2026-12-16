"""Post hoc behavioral tests for specific simpler explanations.
All bit histories in a step have non-zero support. No genetic selection uses this.
"""
from functools import lru_cache
from collections import deque
from itertools import product
import json
from exhaustive import steps,ZERO,ROOT,source_dir
from replay import replay

def recall(model):
    start=(ZERO,(None,None),None)
    seen={start}
    todo=deque([start])
    n=errors=0
    while todo:
        r,env,last=todo.popleft()
        for x,y,next_env in steps(1,env,0):
            output,nr=model.step(1,x,r)
            if y is not None:
                n+=1
                errors+=int(last!=output)
            key=tuple(nr),next_env,x[0] if x[2] else last
            if key not in seen:
                todo.append(key);seen.add(key)
    return dict(last_write_equivalent=(errors==0),disagreements=errors,scored=n,states=len(seen))

def route(model,span):
    @lru_cache(maxsize=None)
    def advance(r,x):
        y,rn=model.step(4,x,r)
        return y,tuple(rn)
    valid=list(product((0,1),repeat=3))
    # Enumerate registers reachable at the start of a trial.
    start=(ZERO,(0,0,0));seen={start};todo=deque([start])
    while todo:
        r,env=todo.popleft()
        for x,_,target in steps(4,env,span):
            _,nr=advance(r,x)
            key=nr,target
            if key not in seen:
                todo.append(key);seen.add(key)
    initials=[r for r,e in seen if not e[0]]
    sensitivity=groups=greedy_fails=greedy_tests=total=good=0
    error=None
    for start in initials:
        for nuisance in (0,1):
            after=[advance(start,(l,r,nuisance,1,0))[1] for l,r in product((0,1),repeat=2)]
            for noise in product(valid,repeat=span-2):
                states=after
                for unrelated in noise:
                    states=[advance(s,unrelated+(0,0))[1] for s in states]
                for x in valid:
                    bits=[advance(r,x+(0,1))[0] for r in states]
                    groups+=1
                    sensitivity+=int(len(set(bits))>1)
                    if x[0]!=x[1]:
                        greedy_tests+=4
                        greedy_fails+=sum(y!=x[1] for y in bits)
                    for i,(l,r) in enumerate(product((0,1),repeat=2)):
                        prizes=(l,r)
                        a=x[0]+2*prizes[x[2]]; b=x[1]+2*prizes[1-x[2]]
                        if a==b:continue
                        total+=1
                        correct=int(b>a)
                        good+=int(bits[i]==correct)
                        if bits[i]!=correct and error is None:
                            error=dict(start=start,first=[l,r,nuisance,1,0],noise=noise,last=x+(0,1),output=bits[i],label=correct)
    return dict(span=span,starting_registers=len(initials),groups=groups,
                preview_sensitive=sensitivity,greedy_mismatches=greedy_fails,greedy_scored=greedy_tests,
                correct=good,total=total,uniform_accuracy=good/total,counterexample=error)

def main():
    data=[]
    (ROOT/'results').mkdir(exist_ok=True)
    for d in reversed(json.loads((source_dir()/'discoveries.json').read_text('utf8'))):
        m,_=replay(d)
        info=dict(id=d['leader']['cell']['id'],serial=d['serial'],recall=recall(m),paths2=route(m,2),paths4=route(m,4))
        data.append(info)
        print(info['id'],info['recall'])
        for k in ('paths2','paths4'):
            a=info[k]
            print(k,*[a[x] for x in ['groups','preview_sensitive','greedy_mismatches','uniform_accuracy']])
    (ROOT/'results/interpretation.json').write_text(json.dumps(data,indent=2)+'\n',encoding='ascii')

if __name__=='__main__':main()
