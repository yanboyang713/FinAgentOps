"""Vector comparisons from exposed case 55 and the 41 feasible FG rows."""
import json
from fractions import Fraction
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt


def rows(name):
    return [json.loads(t) for t in Path('results',name+'.jsonl').read_text().splitlines()]


plt.rcParams.update({'font.size':9,'pdf.fonttype':42,'axes.spines.top':False,
                     'axes.spines.right':False})
fig,(a,b) = plt.subplots(1,2,figsize=(7,2.12),layout='constrained')
x,y = rows('fg01_confirm')[55],rows('theory01')[55]
assert x['id']==y['id']==55
a.plot(x['risk'],'o-',color='#135487',ms=4,label='Exact')
a.plot(y['bounds']['grouped'],'s--',color='#a44710',ms=3,label='Lower bound')
a.axhline(x['x'][5],ls=':',color='.25',label='Limit')
a.set(xlabel='Inspection depth',ylabel='Violation probability',xticks=range(7))
a.legend(frameon=False,fontsize=8,ncol=2,handlelength=1.3,columnspacing=.8)
data = [t for t in rows('theory02') if t['opt'] is not None]
gap = lambda key: [t['opt']-float(Fraction(t[key])) for t in data]
b.plot([0,2],[0,2],':',color='.3')
b.scatter(gap('perfect'),gap('lower'),s=14,color='#135487',alpha=.65)
b.set(xlabel='Perfect-information gap',ylabel='Prefix gap',xlim=(-.04,2),ylim=(-.03,1))
fig.savefig('manuscripts/extended/figures/overlap.pdf',metadata={'CreationDate':None})
