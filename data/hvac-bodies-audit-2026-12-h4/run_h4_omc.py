#!/usr/bin/env python3
"""S229 (hvac L3-3 audit): run the control models of H4Loops.mo and the two-reference loop of NetworkExperiments with the local omc, write omc_loops.csv and provenance.json here.

Usage (repository root): python3 data/hvac-bodies-audit-2026-12-h4/run_h4_omc.py
Uses the build/run helpers of src/Modelica/hvac-experiments/network/refresh_hvac_network.py (CPU / memory guard, one omc at a time).
The tests read the CSV only; they never call omc.
"""
import csv
import datetime
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src/Modelica/hvac-experiments/network'))
import refresh_hvac_network as R  # noqa: E402

MO = HERE / 'H4Loops.mo'


def main():
    R.guard('omc')
    version = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    tmp = Path(tempfile.mkdtemp(prefix='h4_omc_'))
    rows = []
    try:
        R.build(tmp, [str(R.MO), str(MO)], [('NetworkExperiments.LoopTwoReferences', 1), ('H4Loops.LoopAdiabaticOneRef', 20), ('H4Loops.LoopAdiabaticSteadyInit', 1)], must_succeed=False)
        data, _ = R.run_exe(tmp, 'NetworkExperiments.LoopTwoReferences', ['-override=p1=100000,p2=100000'], 'two')
        last = data[-1]
        for q, key, unit in (('pump_V_flow', 'pump.V_flow', 'm3/s'), ('pump_dp', 'pump.dp_pump', 'Pa'), ('pipe_m_flow', 'pipe.port_a.m_flow', 'kg/s'),
                             ('ref1_m_flow', 'ref1.ports[1].m_flow', 'kg/s'), ('ref2_m_flow', 'ref2.ports[1].m_flow', 'kg/s')):
            rows.append(('two_references_1bar_1bar', q, R.g(last[key]), unit))
        data, log = R.run_exe(tmp, 'H4Loops.LoopAdiabaticOneRef', [], 'adi')
        rows.append(('adiabatic_default_initial', 'initialization', 'finished successfully' if 'initialization finished successfully' in log else 'not finished', ''))
        for t_row, tag in ((data[0], 't0'), (data[-1], 'tend')):
            rows.append(('adiabatic_default_initial', f'pipe_T_{tag}', R.g(t_row['pipe.mediums[1].T']), 'K'))
            rows.append(('adiabatic_default_initial', f'time_{tag}', R.g(t_row['time']), 's'))
        exe = tmp / 'H4Loops.LoopAdiabaticSteadyInit'
        rc, log = R.run([str(exe), f'-r={tmp / "o.csv"}', '-outputFormat=csv'], tmp)
        rows.append(('adiabatic_steady_initial', 'return_code', str(rc), ''))
        for line in log.splitlines():
            if 'pump.heatTransfer.states[1].T=' in line:
                rows.append(('adiabatic_steady_initial', 'T_at_initialization', line.split('states[1].T=')[1].split(')')[0].strip(), 'K'))
                break
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    with (HERE / 'omc_loops.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['case', 'quantity', 'value', 'unit'])
        w.writerows(rows)
    prov = {'omc': version, 'msl': '4.1.0', 'date': datetime.date.today().isoformat(), 'not_run_with': 'omc 1.27.2 (the version the book and CI pin)',
            'command': 'python3 data/hvac-bodies-audit-2026-12-h4/run_h4_omc.py', 'models': 'NetworkExperiments.LoopTwoReferences (p1 = p2 = 100000), H4Loops.LoopAdiabaticOneRef, H4Loops.LoopAdiabaticSteadyInit (H4Loops.mo)',
            'what': 'controls for the L3-3 audit: the pipe flow of the two-boundary loop; the loop without the wall heat sink with the default and with a steady initial state'}
    (HERE / 'provenance.json').write_text(json.dumps(prov, indent=2) + '\n', encoding='utf-8')
    print('written', HERE)


if __name__ == '__main__':
    main()
