#!/usr/bin/env python3
"""S290 audit: read what omc_probes_b.py left in a work folder, compare every row with the values the C code must give by the specification's mapping,
and write omc_probes_b.json.  usage: summarize_b.py <work folder>.  Standard library only."""
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import indep_data as I  # noqa: E402


def rel(a, b):
    return abs(a - b) / max(1.0, abs(b))


def prototypes(path):
    """The extern declarations omc wrote into <model>_functions.h: those inside a comment (the function has an Include annotation) and the live ones."""
    live, commented = [], []
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        m = re.search(r'extern .*;', line)
        if m:
            (commented if line.lstrip().startswith('*') else live).append(re.sub(r'\s+', ' ', m.group(0)))
    return {'live': live, 'commented': commented}


def main(work):
    work = Path(work)
    out = {'omc': (work / 'b.log').read_text(encoding='utf-8').splitlines()[0]}
    a = I.read_csv_result(work / 'ExtAuditA_res.csv')
    worst = 0.0
    for i, t in enumerate(a['time']):
        k0 = int(math.floor(t / 5000))
        best = None
        for kk in {k0, max(k0 - 1, 0)} if t % 5000 == 0 else {k0}:   # an event row may hold the value before or after the event
            m = 3 if kk > 2 else 2 if kk > 0 else 1                  # the enumeration literals are numbered from 1
            exp = dict(k=kk, z1=2 * t, i2=kk + 4, fv=t * kk, o1=kk + 1, r=kk + 10 * (kk > 1) + 100 * m + 2000, l1=4 if kk > 1 else 3, l2=4 if kk > 1 else 3)
            e = max(rel(a[n][i], v) for n, v in exp.items())
            best = e if best is None else min(best, e)
        worst = max(worst, best)
    out['ExtAuditA'] = {'rows': len(a['time']), 'max_relative_error': worst, 'columns': list(a), 'prototypes': prototypes(work / 'ExtAuditA_functions.h')}
    b = I.read_csv_result(work / 'ExtAuditB_res.csv')
    exp_b = lambda t: {'s': t + 8, 'r': 230 + 0.42 * (1 + t), 'y[1]': t, 'y[2]': 2 * t, 'y[3]': 3 * t, 'w': t + 0.5, 'c': t}   # noqa: E731
    out['ExtAuditB'] = {'rows': len(b['time']), 'max_relative_error': max(rel(b[n][i], v) for i, t in enumerate(b['time']) for n, v in exp_b(t).items()),
                        'r_at_0': b['r'][0], 'r_if_column_major': 230.54, 'prototypes': prototypes(work / 'ExtAuditB_functions.h')}
    c = I.read_csv_result(work / 'ExtAuditSilent_res.csv')
    out['ExtAuditSilent'] = {'rows': len(c['time']), 'y_at': {str(int(t)): y for t, y in zip(c['time'], c['y'])},
                             'truncated_not_rounded': all(y == math.floor(t / 4.0) for t, y in zip(c['time'], c['y']) if t < 20), 'prototypes': prototypes(work / 'ExtAuditSilent_functions.h')}
    json.dump(out, open(HERE / 'omc_probes_b.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('written')


if __name__ == '__main__':
    main(sys.argv[1])
