"""Paired summaries for the exposed FG cases. No solver calls."""
import json
from collections import Counter
from pathlib import Path
from statistics import median
import sys

rows = [json.loads(x) for x in Path(sys.argv[1]).read_text().splitlines()]
old = [json.loads(x) for x in Path("results/fg01_confirm.jsonl").read_text().splitlines()]
assert len(rows)==len(old)==64
for x,y in zip(rows,old):
    assert x['id']==y['id']
    y['depth']=next((i for i,r in enumerate(y['risk']) if r<=y['x'][5]+1e-12),7)
    a,b,c=x['bounds']['depths']
    assert a<=b<=y['depth']<=c
    for v in x['runs'].values():
        ref=y['results']['full']['total']
        assert v['total']==ref or abs(v['total']-ref)<1e-8
        if ref is not None:
            assert v['risk']<=y['x'][5]+1e-9
            assert all(t['lower']<=ref+1e-8 and (t['upper'] is None or t['upper']>=ref-1e-8)
                       for t in v['trace'])
print('lower, grouped, upper, actual',Counter((*x['bounds']['depths'],y['depth']) for x,y in zip(rows,old)))
print('median risk audit ms',median(x['bounds']['risk_ms'] for x in rows))
print('strictly improved risk bounds',sum(v>u for x in rows for u,v in zip(x['bounds']['lower'],x['bounds']['grouped'])))
sub=[x['bounds'] for x in rows if 'stop' in x['bounds']]
print('stop',len(sub),list(map(sum,zip(*(x['certified'] for x in sub)))))
print('improved',sum(x['new']>x['old'] for x in sub),sum(x['best']>x['new'] for x in sub))
for method in ('fg','gate','overlap'):
    times=[median(x['cpu'][method]) for x in rows]
    pairs=[v-median(x['cpu']['fg']) for v,x in zip(times,rows)]
    print(method,sum(x['runs'][method]['nodes'] for x in rows),sum(times),median(times),
          Counter((v>0)-(v<0) for v in pairs),max(times))
