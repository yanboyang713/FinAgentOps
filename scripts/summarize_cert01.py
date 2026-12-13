"""Replay paired summaries and draw the two solver comparisons from repository root."""
import json
import random
from statistics import mean
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read(split):
    return [json.loads(line) for line in Path(f'results/cert01_{split}.jsonl').read_text().splitlines()]


def valid(r):
    return r['total'] is not None


def summarize(rows):
    pairs = [x['results'] for x in rows]
    for m in sorted(pairs[0]):
        p = [x[m] for x in pairs]
        q = [x for x in pairs if valid(x[m]) and valid(x['block'])]
        d = [x[m]['total']-x['block']['total'] for x in q]
        print(m,len(q),*(round(mean(x[m][k] for x in q),6) for k in
                          ('total','fee','rent','risk')),sum(v>1e-8 for v in d),
              sum(v<-1e-8 for v in d),round(mean(d),7),
              round(sum(x['ms'] for x in p),2),sum(x['histories'] for x in p),
              round(mean(x['peak_bytes'] or 0 for x in p)/1024,2),
              sum(bool(x['removed']) for x in p))
        if m in ('raw','oracle','dominance','screen','exchange'):
            assert len(q)==sum(valid(x) for x in p)==sum(valid(x['block']) for x in pairs)
            assert max(map(abs,d))<1e-8
        if m=='single' and len(rows)==48:
            rng = random.Random(731)
            sample = sorted(mean(rng.choices(d,k=len(d))) for _ in range(10000))
            print('95% paired',sample[249],sample[9749])


print('method paired total fees rent risk wins losses saving cpu_ms histories KiB deletions')
dev = read('dev2')
fresh = read('fresh')
scale = read('scale3')
assert list(map(len,[dev,fresh,scale]))==[384,48,16]
for data in (dev,fresh):
    summarize(data)
    for fee in (0,.05,.2,1) if data is dev else [None]:
        rows = [x['results'] for x in data if fee is None or x['params'][-1]==fee]
        print(fee, [sum(valid(x[m]) for x in rows) for m in ('none','single','fixed','block')],
              sum(valid(x['block']) and x['block']['probes']>1e-9 for x in rows))
sizes = range(3,7)
cells = [[x for x in scale if x['k']==k] for k in sizes]
for cell in cells:
    summarize(cell)
fig, axes = plt.subplots(1,2,figsize=(6.4,2.55),layout='constrained')
for ax,metric,label in zip(axes,['histories','ms'],['Expanded histories','Solver CPU time (ms)']):
    for method,name,style,color in zip(['dominance','exchange','block'],
            ['Dominance','+ Symmetry','+ Screening'],['o-','s--','^-.'],['#475569','#b44903','#006e70']):
        ax.plot(sizes,[sum(x['results'][method][metric] for x in cell) for cell in cells],
                style,color=color,label=name,markersize=5)
    ax.set(yscale='log',xticks=list(sizes),xlabel='Available probes',ylabel=label)
    ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='y',alpha=.25)
axes[0].legend(fontsize=8,frameon=False)
fig.savefig('manuscripts/extended/figures/cert01.pdf',metadata={'CreationDate':None})

from statistics import median
audit = [json.loads(line) for line in Path('results/cert02.jsonl').read_text().splitlines()]
assert len(audit)==384
for k in [3,6]:
    for m in ['dominance','exchange','block_only','block']:
        a = [x for x in audit if x['method']==m and x['k']==k]
        times = [sum(x['ms'] for x in a if x['rep']==i) for i in range(12)]
        print(k,m,*(round(f(times),3) for f in (min,median,max)),sum(x['histories'] for x in a)//12)

# Audit nonzero certificates separately from block independence.
from run_cert01 import inputs
from finagentops.simulation.cbria import certificate, undominated
for feasible in [True,False]:
    bounds = []
    for case in dev:
        result = case['results']['block']
        if valid(result) == feasible and 0 in result['removed']:
            p,c,r,s,_ = inputs(case['params'],3)
            b = certificate(p,c,r,s,0,[0,1],undominated(c,r))
            assert 0 < b <= s[0].cost
            bounds.append(float(b))
    print('compute deletions, feasible:',feasible,len(bounds),min(bounds),max(bounds))
