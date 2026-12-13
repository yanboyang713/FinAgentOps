"""Figures and descriptive tables for FG-01. Execute from repository root."""
import json
from pathlib import Path
from statistics import mean,median
from collections import Counter
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read(split):
    return [json.loads(l) for l in Path(f'results/fg01_{split}.jsonl').read_text().splitlines()]


def rounded(*xs):
    return ' '.join(f'{v:.5f}' for v in xs)


def timing(data):
    rng = random.Random(7204)
    d = [x['results']['initial']['ms']-x['results']['fg']['ms'] for x in data]
    boot = sorted(mean(rng.choices(d,k=len(d))) for _ in range(10000))
    print('paired ms',rounded(mean(d),median(d),boot[249],boot[9749],min(d),max(d)),
          sum(v>0 for v in d),d.count(0),sum(v<0 for v in d))
    print('build and audit',*[rounded(sum(v),median(v),max(v)) for v in
          [[x[k] for x in data] for k in ('build','audit')]])
    for m in sorted(data[0]['results']):
        rows = [x['results'][m] for x in data]
        t = [r['ms'] for r in rows]
        feasible = [r for r in rows if r['total'] is not None]
        gaps = [r['total']-x['results']['full']['total'] for r,x in zip(rows,data)
                if r['total'] is not None]
        assert min(gaps)>-1e-8
        print(m,len(feasible),sum(v>1e-8 for v in gaps),
              rounded(mean(gaps),max(gaps),sum(t),mean(t),median(t),max(t)),
              sum(r['nodes'] for r in rows),sum(r.get('hits',0) for r in rows),
              sum(r.get('cuts',0) for r in rows))
    for m in ('fg','direct','cg','initial'):
        rows = [x['results'][m] for x in data]
        feasible = [r for r in rows if r['total'] is not None]
        print(m,Counter(r['status'] for r in rows),rounded(*(mean(r[k] for r in feasible)
            for k in ('total','operating','fees','rent','risk','count'))))
        if m!='initial':
            times = [next(t['ms'] for t in r['trace'] if t['upper'] is not None) for r in feasible]
            print('setup risk total, first mean median max',rounded(
                  sum(r['setup_ms'] for r in rows),sum(r['risk_ms'] for r in rows),
                  mean(times),median(times),max(times)))


def depth(x):
    return next((i for i,r in enumerate(x['risk']) if r<=x['x'][5]+1e-12),7)


def anytime(data):
    fig,axes = plt.subplots(1,2,figsize=(6.5,2.45),layout='constrained')
    times = [2,5,10,25,100,500]
    for m,col,marker in zip(['fg','direct','cg','initial','cap3'],
            ['#006e70','#b44903','#64559a','#333333','#3177bb'],['o','^','x','s','+']):
        values = []
        for t in times:
            inc,exact = [],0
            for x in data:
                r = x['results'][m]
                if 'trace' in r:
                    pts = [v for v in r['trace'] if v['ms']<=t and v['upper'] is not None]
                    if pts:
                        inc.append(pts[-1]['upper']-pts[-1]['lower'])
                elif r['ms']<=t and r['total'] is not None:
                    inc.append(0.)
                exact += r['ms']<=t and m!='cap3' and r['status'] not in ('bounded','unresolved')
            values.append((len(inc),exact,mean(inc) if inc else 0))
        print(m,'checkpoints',[(n,k,round(g,4)) for n,k,g in values])
        for i,ax in enumerate(axes):
            if i==1 and m=='cap3':
                continue
            ax.plot(times,[v[i] for v in values],marker=marker,ms=4,color=col,
                    label=dict(fg='FG',direct='Direct',cg='Full price',initial='Root',cap3='Cap 3')[m])
            ax.set(xscale='log',xlabel='Wall budget (ms)',ylabel=['Feasible policies','Resolved instances'][i])
            ax.spines[['right','top']].set_visible(False)
            ax.grid(axis='y',alpha=.2)
    axes[1].legend(fontsize=7,loc='lower right',frameon=False)
    axes[0].legend(fontsize=7,loc='lower right',frameon=False,ncol=2)
    fig.savefig('manuscripts/extended/figures/fg01.pdf',metadata={'CreationDate':None})


if __name__=='__main__':
    data = read('confirm')
    assert len(data)==64
    timing(data)
    print('depth',Counter(depth(x) for x in data))
    for eps in sorted(set(x['x'][5] for x in data)):
        a = [x for x in data if x['x'][5]==eps]
        print(eps,len(a),Counter(depth(x) for x in a))
    anytime(data)

    stress = read('stress2')
    assert len(stress)==69
    for i in range(2):
        print('perturb',i,[(x['change'],x['sign'],depth(x)) for x in stress
                           if x['test']=='perturb' and x['i']==i])
    for x in stress:
        if x['test']=='resource':
            print('resources',x['w'],x['b'],x['raw'],x['reps'],round(x['build'],1),
                  round(x['fg']['ms'],2),x['fg']['total'],x['initial']['total'])
        if x['test']=='scale':
            print('scale',x['i'],x['x'][-1],*(f"{m}:{v['ms']:.1f}/{v['status']}" for m,v in x['results'].items()))
            row = x['results']['fg']
            if row['status']=='bounded':
                print('bound',row['lower'],row['upper'])
    for name in ('memory','symmetry','scale'):
        rows = [x['results'] for x in stress if x['test']==name]
        for m in rows[0]:
            vals = [x[m] for x in rows if m in x]
            print(name,m,len(vals),round(sum(x['ms'] for x in vals),1),
                  round(mean(x.get('peak',0) for x in vals)/1024,1),sum(x.get('nodes',0) for x in vals))
    ch = read('challenge')
    assert len(ch)==64
    for fee in (None,0,.05,.2,1):
        ids = [x['id'] for x in data if fee is None or x['x'][6]==fee]
        print('fee',fee,len(ids),'initial vs fg',*[round(sum(data[i]['results'][m]['ms'] for i in ids),2)
                                                  for m in ('initial','fg')])
        for m in ch[0]['times']:
            print(m,round(sum(median(ch[i]['times'][m]) for i in ids),1),end=' ')
        print()
    for m in ('enhanced','initial','direct','unguided'):
        d = [median(x['times'][m])-median(x['times']['fg']) for x in ch]
        print(m,'minus fg',rounded(mean(d),median(d),min(d),max(d)),sum(x>0 for x in d))
    fig,axes = plt.subplots(1,2,figsize=(6.45,2.4),layout='constrained')
    x = next(x for x in data if depth(x)==3)
    a,b = axes
    a.step(range(7),x['risk'],where='post',color='#006e70',marker='o')
    a.axhline(.15,color='#b44903',ls='--',label='Budget')
    a.legend(frameon=False,fontsize=8)
    a.set(xlabel='Maximum probe depth',ylabel='Minimum violation risk',xticks=range(7))
    for name,label,col in [('lower','Lower','#b44903'),('upper','Incumbent','#006e70')]:
        pts = [v for v in x['results']['fg']['trace'] if v[name] is not None]
        b.step([v['ms'] for v in pts],[v[name] for v in pts],where='post',label=label,color=col,marker='.')
    b.set(xlabel='Solver wall time (ms)',ylabel='Total cost (units)')
    b.legend(frameon=False,fontsize=8)
    for ax in axes:
        ax.spines[['top','right']].set_visible(False)
    fig.savefig('manuscripts/extended/figures/fgdepth.pdf',metadata={'CreationDate':None})

    integer = read('integer')
    cf = read('conflict')
    assert len(integer)==64 and len(cf)==69
    for ids in [range(64),[x['id'] for x in data if x['x'][0]=='independent_tasks' and x['x'][1]==1.25]]:
        print('audit',len(ids),*[sum(median(integer[i]['times'][m]) for i in ids)
                                  for m in ('integer_dp','conflict_curve')])
    print('n risk ms',[(x['n'],x['risk'][-1],x['ms']) for x in cf if 'n' in x])
    for x in data:
        z = x['results']['fg']
        if z['total'] is not None:
            a = next(t for t in cf if t.get('id')==x['id'])
            assert a['floor']<=z['fees']+1e-8
            if a['floor']>0:
                print('positive floor',a['floor'])
    for k in ('fg','direct','initial','cg'):
        print('e2e',k,sum(x['build']+x['results'][k]['ms'] for x in data))
    pairs = [x['results'] for x in stress if x['test']=='memory' and x['results']['fg']['total'] is not None]
    print('fixed',len(pairs),sum(x['fixed_set']['total']>x['fg']['total']+1e-8 for x in pairs))
    for x in stress:
        if x['test'] in ('scale','symmetry','memory'):
            a = x['results']['fg']
            for k,b in x['results'].items():
                if k in ('fixed_set','cap3'):
                    continue
                if a['status']=='infeasible':
                    assert b['total'] is None
                if b['total'] is not None:
                    assert b['total']>=a['lower']-1e-8
                    if 'lower' in b and a['total'] is not None:
                        assert b['lower']<=a['total']+1e-8
                    if a['status']=='optimal' and b['status'] in ('optimal','solved'):
                        assert abs(a['total']-b['total'])<1e-8
