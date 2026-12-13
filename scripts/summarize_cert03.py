"""Regenerate adaptive solver comparisons without fitting or rerunning policies."""
import json
import random
from pathlib import Path
from statistics import mean
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def read(split):
    return [json.loads(l) for l in Path(f'results/cert03_{split}.jsonl').read_text().splitlines()]


def total(data, method, key):
    return sum(x['rows'][method][key] for x in data)


def report(tag,data):
    if not data:
        return
    paired = []
    for x in data:
        a = x['rows']['adaptive']['total']
        b = x['rows']['two']['total']
        for m,r in x['rows'].items():
            if m!='two':
                assert a==r['total'] or abs(a-r['total'])<1e-8
            if r['total'] is not None:
                assert abs(r['total']-r['operating']-r['fees'])<1e-8 and r['risk']<=x['params'][5]+1e-9
        if b is not None:
            paired.append(b-a)
    print(tag,len(data),'feasible',sum(x['rows']['adaptive']['total'] is not None for x in data),
          'vs two',len(paired),sum(d>1e-8 for d in paired),sum(d<-1e-8 for d in paired),
          round(mean(paired),7) if paired else '-')
    for m in ('full','static','initial','adaptive','two'):
        print(m,*(round(total(data,m,k),3) for k in ('h','ms','root','interior')))
    if tag=='locked':
        rng = random.Random(9474)
        for baseline in ('static','initial'):
            d = [x['rows'][baseline]['ms']-x['rows']['adaptive']['ms'] for x in data]
            boot = sorted(mean(rng.choices(d,k=len(d))) for _ in range(10000))
            print(baseline,mean(d),boot[249],boot[9749],sum(v>0 for v in d),d.count(0),sum(v<0 for v in d))
        for m in ('adaptive','two'):
            print(m,[mean(x['rows'][m][k] for x in data if x['rows']['two']['total'] is not None)
                     for k in ('total','fees','risk','rent')])
    return data


if __name__=='__main__':
    dev = read('dev')
    val = read('validation')
    locked = read('locked')
    assert [len(dev),len(val),len(locked)]==[48,4,48]
    report('validation',val)
    report('locked',locked)
    for eps in (.05,.1,.2):
        report(eps,[x for x in locked if x['params'][5]==eps])
    for count in (3,6,9):
        report(count,[x for x in dev if x['params'][-1]==count])
    fees = [0,.05,.2,1]
    groups = [report(fee,[x for x in dev if x['params'][-1]==9 and x['params'][6]==fee]) for fee in fees]
    fig,axes = plt.subplots(1,2,figsize=(6.45,2.5),layout='constrained')
    for ax,key,label in zip(axes,['h','ms'],['Histories saved','CPU time saved (ms)']):
        gains = [total(g,'initial',key)-total(g,'adaptive',key) for g in groups]
        bars = ax.bar(range(4),gains,color=['#006e70' if v>=0 else '#b44903' for v in gains])
        ax.axhline(0,color='#475569',lw=.8)
        ax.bar_label(bars,fmt='%.0f',padding=2,fontsize=8)
        ax.margins(y=.23)
        ax.set(xticks=range(4),xticklabels=fees,xlabel='Fee per probe (cost units)',ylabel=label)
        ax.spines[['right','top']].set_visible(False)
    fig.savefig('manuscripts/extended/figures/cert03.pdf',metadata={'CreationDate':None})

    from collections import Counter
    from statistics import median
    risks = read('risk')
    print('First feasible depth',Counter(next((i for i,v in enumerate(x['risk'])
            if v<=x['params'][5]+1e-12),None) for x in risks))
    for x in risks:
        if x['risk'][2]>x['params'][5]+1e-12 and x['risk'][-1]<=x['params'][5]+1e-12:
            print(x)
    control = read('control')
    assert len(control)==52
    for name in ['validation','locked']:
        data = [x for x in control if x['split']==name]
        gaps = [x['cap']['total']-x['ref'] for x in data if x['ref'] is not None]
        print(name,'depth three',len(gaps),sum(d>1e-8 for d in gaps),mean(gaps),
              sum(x['cap']['ms'] for x in data),sum(x['cap']['h'] for x in data))
        for method in ('static','initial','adaptive'):
            t = [sum(x['times'][method][i] for x in data) for i in range(5)]
            peak = mean(x['peak'][method] for x in data)/1024 if name=='validation' else None
            print(method,min(t),median(t),max(t),peak)
