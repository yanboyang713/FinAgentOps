"""Draw manuscript panels from archived records only. No model or solver imports."""
from fractions import Fraction
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / 'results'
BLUE, RED, GRAY, GREEN = '#104D79', '#B14312', '#424A54', '#007365'
plt.rcParams.update({'font.size': 9.3, 'axes.spines.top': False,
                     'axes.spines.right': False, 'pdf.fonttype': 42,
                     'axes.labelpad': 3, 'legend.frameon': False,
                     'legend.fontsize': 8.5, 'lines.linewidth': 1.6,
                     'axes.titlelocation': 'left', 'axes.titlesize': 10,
                     'axes.titleweight': 'semibold', 'lines.markersize': 4})


def read(name):
    return [json.loads(line) for line in (DATA / (name+'.jsonl')).read_text().splitlines()]


def panels():
    fig, axes = plt.subplots(1, 2, figsize=(6.65, 2.36), layout='constrained')
    for ax in axes:
        ax.set_axisbelow(True)
        ax.grid(axis='y', color='#DFE4E7', linewidth=.65)
    return fig, *axes


def save(fig, name):
    fig.savefig(HERE / ('publication_'+name+'.pdf'), metadata={'CreationDate': None})
    plt.close(fig)


def certificates(rows):
    fig, a, b = panels()
    data = [t for t in read('theory02') if t['opt'] is not None]
    def gaps(key):
        return [t['opt']-float(Fraction(t[key])) for t in data]
    a.plot([0, 1], [0, 1], '--', color=GRAY, lw=1)
    a.text(.37, .55, 'Equal gaps', rotation=47, color=GRAY, fontsize=8.5)
    a.scatter(gaps('perfect'), gaps('lower'), s=22, color=BLUE, alpha=.72)
    a.set(title='(a)  Lower-bound gaps', xlabel='Free perfect information (units)',
          ylabel='Overlap bound (units)', xlim=(-.07, 2.04), ylim=(-.045, 1.02))
    trace = rows[55]['results']['fg']['trace']
    for key, label, color, ls in [('upper','Incumbent',BLUE,'-'),('lower','Lower bound',RED,'--')]:
        points = [(p['ms'],p[key]) for p in trace if p[key] is not None]
        b.step(*zip(*points),where='post',label=label, color=color, ls=ls)
    b.plot(trace[-1]['ms'],trace[-1]['upper'],'o',color=GRAY)
    b.set(title='(b)  A single pricing run', xlabel='Solver wall time (ms)',
          ylabel='Total cost (units)', ylim=(2.1, 7.2), xticks=[2,4,6,8,10,12])
    b.legend(loc='upper right', handlelength=1.7)
    save(fig,'bounds')


def depth(rows):
    fig, a, b = panels()
    case = rows[55]
    audit = read('theory01')[55]
    assert case['id']==audit['id']==55
    a.axhline(case['x'][5], color=GRAY, lw=1.2, ls=':', label='Limit')
    a.plot(case['risk'],'o-',color=BLUE,label='Exact')
    a.plot(audit['bounds']['grouped'],'s--',color=RED,label='Lower bound')
    a.set(title='(a)  Feasibility in case 55', xlabel='Maximum inspection depth',
          ylabel='Violation probability', xticks=range(7),ylim=(.115,.21))
    a.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    a.legend(loc='upper right', ncol=1, handlelength=2)
    fees = [0,.05,.2,1]
    challenge = read('fg01_challenge')
    from statistics import median
    for offset,key,label,color in [(-.19,'fg','FG-CBRIA',BLUE),(.19,'enhanced','Enhanced root',GREEN)]:
        totals = [sum(median(challenge[row['id']]['times'][key]) for row in rows
                      if row['x'][6]==fee) for fee in fees]
        b.bar([i+offset for i in range(4)],totals,.36,color=color,label=label,
              hatch='///' if offset>0 else None,edgecolor='white',linewidth=.4)
    b.set(title='(b)  Solver time by fee', xlabel='Fee per probe (units)',
          ylabel='Sum of medians (ms)', xticks=range(4),xticklabels=['0','0.05','0.20','1.00'])
    b.legend(loc='upper right',handlelength=1.3)
    save(fig,'depth')


def anytime(rows):
    fig, a, b = panels()
    times = [2,5,10,25,100,500]
    for m,name,color,mk in [('fg','FG-CBRIA',BLUE,'o'),('direct','Direct',RED,'^'),
                            ('cg','Full pricing',GREEN,'s'),('initial','Root only',GRAY,'D'),
                            ('cap3','Depth 3','#73528F','v')]:
        records = [row['results'][m] for row in rows]
        for axis in [a,b]:
            if axis is b and m=='cap3':
                continue
            def ready(r,t):
                if axis is b:
                    return r['ms']<=t and r['status'] not in ('bounded','unresolved')
                if 'trace' in r:
                    return any(v['ms']<=t and v['upper'] is not None for v in r['trace'])
                return r['ms']<=t and r['total'] is not None
            axis.plot(times,[sum(ready(r,t) for r in records) for t in times],
                      label=name,color=color,marker=mk,mfc='white',lw=1.25)
    for ax,title,limit in [(a,'(a)  Feasible policies',41),(b,'(b)  Unrestricted decisions',64)]:
        ax.set(xscale='log',xlabel='Wall-time budget (ms)',ylabel='Cases', title=title,
               ylim=(-2,limit+4),xticks=times,xticklabels=list(map(str,times)))
        ax.set_yticks([0,10,20,30,41] if ax is a else [0,16,32,48,64])
        ax.legend(loc='lower right',ncol=2,handlelength=1.3,columnspacing=.7)
    save(fig,'anytime')


if __name__=='__main__':
    rows = read('fg01_confirm')
    certificates(rows)
    depth(rows)
    anytime(rows)
