"""Repeat timings on development stress cases only, from repository root."""
import gc
import json
import random
import resource
import sys
from pathlib import Path
from run_cert01 import inputs, measure

resource.setrlimit(resource.RLIMIT_CPU,(180,181))
rng = random.Random(730922)
cases = [json.loads(line) for line in Path('results/cert01_scale3.jsonl').read_text().splitlines()]
with Path(sys.argv[1]).open('x') as out:
    for case in cases:
        if case['k'] not in (3,6):
            continue
        data = inputs(case['params'],case['k'])
        for rep in range(12):
            methods = ['dominance','exchange','block','block_only']
            rng.shuffle(methods)
            for m in methods:
                gc.collect()
                row = measure(data,m)
                assert abs(row['total']-case['results']['raw']['total']) < 1e-8
                print(json.dumps(dict(id=case['id'],k=case['k'],rep=rep,**row)),file=out,flush=True)
