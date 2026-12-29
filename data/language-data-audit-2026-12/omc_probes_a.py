#!/usr/bin/env python3
"""S290 audit, omc run A (L1-7 and L2-11): ONE omc process runs every simulate of this list and leaves the results in the work folder.

usage: omc_probes_a.py <work folder inside the repository>   (checks `omc --version` first; the version is written to the log)
Writes <work>/a.mos, runs `omc a.mos`, and leaves <work>/*.csv, <work>/*.mat and <work>/a.log (the omc output).  Nothing here is imported from src/Python/language.
Own bookkeeping: `cases()` is the list; the audit test reads the committed copy of the numbers (omc_probes_a.json), not this script.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MO = ROOT / 'src/Modelica/language-experiments'
BT = 'Modelica.Blocks.Types.'
SM = {'cs': BT + 'Smoothness.ConstantSegments', 'cd': BT + 'Smoothness.ContinuousDerivative'}
EX = {'hold': BT + 'Extrapolation.HoldLastPoint', 'last2': BT + 'Extrapolation.LastTwoPoints', 'per': BT + 'Extrapolation.Periodic', 'none': BT + 'Extrapolation.NoExtrapolation'}
JUMP = '[0,10,0;1,4,0;1,4,600;3,8,600;3,8,0;5,6,0]'


def cases():
    """key -> (model, modification string, stop time s, number of intervals, output format)."""
    c = {}
    c['res_csv'] = ('ResultRoom', '', 20000, 20, 'csv')
    c['res_mat'] = ('ResultRoom', '', 20000, 20, 'mat')
    c['thermo_csv'] = ('ThermoWhen', '', 20000, 200, 'csv')
    c['thermo_mat'] = ('ThermoWhen', '', 20000, 200, 'mat')
    c['resfilt_csv'] = ('ResultRoom', '', 20000, 20, 'csv')       # with variableFilter, see the mos
    c['resfilt_mat'] = ('ResultRoom', '', 20000, 20, 'mat')
    # the eleven runs of the page (table room)
    t = {
        'linear': ('', 18000), 'constant': (f'smoothness={SM["cs"]}', 18000), 'smooth': (f'smoothness={SM["cd"]}', 18000),
        'hold': (f'extrapolation={EX["hold"]}', 28800), 'last2': ('', 28800), 'periodic': (f'extrapolation={EX["per"]}', 28800),
        'shift': ('startTime=7200', 28800), 'jump': (f'table={JUMP}', 18000),
        'noevents': (f'timeEvents={BT}TimeEvents.NoTimeEvents', 18000),
        'file_txt': ('tableOnFile=true,tableName="tab",fileName="tout_q.txt"', 18000),
        'file_csv': ('tableOnFile=true,fileName="tout_q.csv",nHeaderLines=1', 18000),
    }
    # the 3 x 4 table of interpolation by extrapolation that the page only partly shows
    for s in ('cs', 'cd'):
        for e in ('hold', 'last2', 'per', 'none'):
            t[f'x_{s}_{e}'] = (f'smoothness={SM[s]},extrapolation={EX[e]}', 28800)
    t['x_lin_none'] = (f'extrapolation={EX["none"]}', 28800)
    # the four broken tables of the page and the missing column
    t['b_nonmono'] = ('table=[0,10,0;2,4,600;1,8,600;3,8,0;4,0,0;5,6,300]', 18000)
    t['b_column'] = ('columns={2,5}', 18000)
    t['b_nofile'] = ('tableOnFile=true,tableName="tab",fileName="nofile.txt"', 18000)
    t['b_smoothdup'] = (f'smoothness={SM["cd"]},table=[0,10,0;1,4,600;1,4,600;3,8,0;4,0,0;5,6,300]', 18000)
    for k, (mods, stop) in t.items():
        c[k] = ('TableRoom', mods, stop, stop // 100, 'csv')
    c['byhand'] = ('TableByHand', '', 28800, 288, 'csv')
    return c


def build_mos(work):
    L = [f'cd("{work}");', 'loadModel(Modelica, {"4.1.0"});', 'getErrorString();',
         f'loadFile("{MO}/data/ResultRoom.mo");', f'loadFile("{MO}/events/ThermoWhen.mo");', f'loadFile("{MO}/data/TableRoom.mo");', f'loadFile("{MO}/data/TableByHand.mo");',
         'getErrorString();']
    for k, (model, mods, stop, n, fmt) in cases().items():
        cls = model
        if mods:
            L.append(f'loadString("model V_{k} = {model}({mods.replace(chr(34), chr(92) + chr(34))});");')
            cls = f'V_{k}'
        flt = ', variableFilter="T|Qloss"' if k.startswith('resfilt') else ''
        L.append(f'print("@@CASE {k} " + checkModel({cls}) + "\\n");')
        L.append(f'print("@@CHECKERR " + getErrorString() + "\\n");')
        L.append(f'r_{k} := simulate({cls}, startTime=0, stopTime={stop}, numberOfIntervals={n}, tolerance=1e-10, method="dassl", outputFormat="{fmt}", fileNamePrefix="{k}"{flt}, simflags="-lv=LOG_STATS");')
        L.append(f'print("@@SIM {k} " + r_{k}.resultFile + "\\n@@MESSAGES\\n" + r_{k}.messages + "\\n@@END\\n");')
        L.append(f'print("@@SIMERR " + getErrorString() + "\\n");')
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    work = Path(sys.argv[1]).resolve()
    assert str(work).startswith(str(ROOT)), 'the work folder must be inside the repository'
    work.mkdir(parents=True, exist_ok=True)
    for f in ('tout_q.txt', 'tout_q.csv'):
        (work / f).write_bytes((MO / 'data' / f).read_bytes())
    ver = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    (work / 'a.mos').write_text(build_mos(work), encoding='utf-8')
    with (work / 'a.log').open('w', encoding='utf-8') as log:
        log.write(f'omc {ver}\n')
        log.flush()
        subprocess.run(['omc', 'a.mos'], cwd=work, stdout=log, stderr=subprocess.STDOUT, check=False, timeout=1800)
    print('done', ver)
