#!/usr/bin/env python3
"""S240 (h8): the tolerance sensitivity of the collector and radiator records of S237 (the page says the Python-omc difference does not change with the tolerance).

Usage: python3 summarise_tolerance.py <folder tol 1e-6> <folder tol 1e-10>
The folders are what `HVAC_OUT=<folder> HVAC_TOL=<tol> python3 src/Modelica/hvac-experiments/renewables/refresh_hvac_renewables.py collector radiator` writes
(a run of about 4 minutes each with the local omc 1.28.0-dev.beta.2).  Writes omc_tolerance.csv next to this script: for each tolerance (the committed records are 1e-8),
the largest difference of the omc numbers to the committed records and the largest difference of the Python reimplementation to the omc numbers of that run.
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
import renewables as RN  # noqa: E402

OMC = ROOT / 'data/hvac-renewables-omc'


def rows(folder, name):
    with (Path(folder) / name).open(newline='') as f:
        return list(csv.DictReader(f))


def collector_diff(folder):
    worst_out = worst_use = 0.0
    for r in rows(folder, 'collector.csv'):
        gain = RN.col_absorbed(float(r['HDirTil_W_m2']), float(r['HDifTil_W_m2']), float(r['inc_deg']))
        tin, m, ns = float(r['TIn_K']), float(r['m_flow_kg_s']), int(r['nSeg'])
        worst_out = max(worst_out, abs(RN.col_outlet(gain, tin, 293.15, m, ns) - 273.15 - float(r['TOut_C'])))
        worst_use = max(worst_use, abs(RN.col_use(gain, tin, 293.15, m, ns) - float(r['QUse_W'])))
    return worst_out, worst_use


def radiator_diff(folder):
    m0 = 1000.0 / (RN.CP_W * 10.0)
    ua = {5: RN.rad_ua_ele(n_ele=5), 20: RN.rad_ua_ele(n_ele=20)}
    worst = 0.0
    for r in rows(folder, 'radiator.csv'):
        n = int(r['nEle'])
        worst = max(worst, abs(RN.rad_chain(float(r['TIn_K']), float(r['flow_over_nominal']) * m0, ua[n], n_ele=n)[1] - float(r['QRoom_W'])))
    return worst


def max_change(folder, name, cols):
    worst = 0.0
    for a, b in zip(rows(OMC, name), rows(folder, name)):
        for c in cols:
            worst = max(worst, abs(float(a[c]) - float(b[c])))
    return worst


def main(folders):
    out = []
    for tol, folder in (('1e-8', OMC),) + tuple(zip(('1e-6', '1e-10'), folders)):
        t, u = collector_diff(folder)
        out.append({'tolerance': tol, 'collector_python_minus_omc_TOut_K': t, 'collector_python_minus_omc_QUse_W': u, 'radiator_python_minus_omc_Q_W': radiator_diff(folder),
                    'omc_change_vs_1e-8_collector_TOut_K': max_change(folder, 'collector.csv', ('TOut_C',)),
                    'omc_change_vs_1e-8_radiator_Q_W': max_change(folder, 'radiator.csv', ('QRoom_W',))})
    with (HERE / 'omc_tolerance.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator='\n')
        w.writeheader()
        for r in out:
            w.writerow({k: (f'{v:.3g}' if isinstance(v, float) else v) for k, v in r.items()})
    print('written', HERE / 'omc_tolerance.csv')


if __name__ == '__main__':
    main(sys.argv[1:3])
