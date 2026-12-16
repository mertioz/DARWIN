"""Finite-state verification of exported graphs. No probabilistic inference.
The task generator's possible observations form a finite superset of every
pseudo-random input history. Unreachable combinations are not scored.
"""
from collections import deque
from itertools import product
from pathlib import Path
import sys
import json
from collect import source_dir,ROOT
from replay import Genome,DEFAULT,tables,holdout,replay

INPUTS=tuple(product((0,1), repeat=5))
ZERO=(0,0,0,0)

def steps(task,env,span):
    """Yield observation, required answer (None=unscored), next environment."""
    if task==1:
        a,b=env
        for obs in INPUTS:
            value,address,write,query,_=obs
            if (a is None or b is None) and (not write or address!=int(a is not None)):continue
            yield obs,None if write else env[query],(value if write and not address else a,
                                                     value if write and address else b)
    elif task==2:
        previous,current=env
        for obs in INPUTS:
            if current is not None and obs[0]!=current:continue
            if current is None:
                for nxt in (0,1):
                    yield obs,None,(obs[0],nxt)
            else:
                nxt=previous^(current&obs[1])
                yield obs,nxt,(current,nxt)
    elif task==3:
        previous,feedback=env
        for obs in INPUTS:
            if feedback!=obs[1]:continue
            # This is the best possible *prediction*, not the random target.
            # The next hidden flip is independent and can take either value.
            prediction=None if previous is None else obs[0]^previous^feedback
            for y in (0,1):
                yield obs,prediction,(obs[0],y)
    elif task==4:
        phase,left,right=env
        for obs in INPUTS:
            a,b,swap,first,final=obs
            if first!=int(phase==0) or final!=int(phase==span-1):continue
            if first:
                yield obs,None,(1,a,b)
            elif not final:
                yield obs,None,(phase+1,left,right)
            else:
                prizes=(left,right)
                u=a+2*prizes[swap]
                v=b+2*prizes[1-swap]
                yield obs,None if u==v else int(v>u),(0,0,0)
    else:
        raise ValueError('Not temporal')

def verify_temporal(model,task,span=2):
    env={1:(None,None),2:(None,None),3:(None,0),4:(0,0,0)}[task]
    todo=deque([(ZERO,env,[])])
    seen={(ZERO,env)}
    transitions=judgments=bad=0
    trace=None
    while todo:
        reg,e,seq=todo.popleft()
        for obs,answer,new_env in steps(task,e,span):
            y,mem=model.step(task,obs,reg)
            transitions+=1
            if answer is not None:
                judgments+=1
                if answer!=y:
                    bad+=1
                    if trace is None:
                        trace={'inputs':seq+[obs],'required':answer,'obtained':y,
                               'memory':reg,'context':e}
            node=tuple(mem),new_env
            if node not in seen:
                seen.add(node)
                todo.append((tuple(mem),new_env,seq+[obs]))
    return dict(pass_all=not bad,states=len(seen),transitions=transitions,scored=judgments,
                failing=bad,first_counterexample=trace)

def verify_static(model,task,table):
    good=[]
    for i in range(32):
        obs=[(i>>j)&1 for j in range(5)]
        y,_=model.step(task,obs,ZERO)
        if y==(table>>i&1):
            good.append(i)
    mask=holdout(table)
    return dict(pass_all=len(good)==32,correct=len(good),n=32,
                hidden_correct=sum(mask>>i&1 for i in good),
                errors=[k for k in range(32) if k not in good])

def verify(model,epoch):
    t=tables(DEFAULT,epoch)
    return dict(logic=verify_static(model,0,t[0]),recall=verify_temporal(model,1),
                prediction=verify_temporal(model,2),adaptation_rule=verify_temporal(model,3),
                paths2=verify_temporal(model,4,2),paths4=verify_temporal(model,4,4),
                relation=verify_static(model,5,t[5]),challenge=verify_static(model,6,t[6]))

def main():
    exports=ROOT/'output/programmes'
    exports.mkdir(parents=True,exist_ok=True)
    records=json.loads((source_dir()/'discoveries.json').read_bytes())
    (ROOT/'results').mkdir(exist_ok=True)
    summary=[]
    for doc in reversed(records):
        model,scores=replay(doc)
        result=verify(model,doc['epoch'])
        label=f"programme-{doc['leader']['cell']['id']}"
        (exports/(label+'.json')).write_text(json.dumps(doc,indent=2)+'\n',encoding='ascii')
        item=dict(serial=doc['serial'],id=doc['leader']['cell']['id'],scores=scores,results=result)
        summary.append(item)
        (exports/(label+'-verification.json')).write_text(json.dumps(item,indent=2)+'\n',encoding='ascii')
        print(item['id'],[(k,v['pass_all'],v.get('states',v.get('correct'))) for k,v in result.items()])
    (ROOT/'results/exhaustive.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='ascii')
if __name__=='__main__':main()
