#!/usr/bin/env python3
"""Optimization deep dive L3-5 (OMPython, OMSens, OMSysIdent, OMOptim) and L3-8 (BOPTEST, GenOpt), S144.

The inputs are the CSVs in data/optimization-tools/ written by src/Modelica/optimization-experiments/refresh_optimization_tools.py
(GitHub REST API values read with `gh api`, and a file check of the local omc 1.27.2 packages; the date is in provenance.json).
This module never calls GitHub or omc: it copies the CSVs, writes README.md and the table rows that the pages contain verbatim.
Dates change over time, so the pages say the day they were confirmed.

    python3 src/Python/figures/fig_optimization_tools.py --rows      # print the table rows of the pages
"""
import csv
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TOPIC = 'optimization-tools'
SOURCE = ROOT / 'data' / TOPIC
CHAPTERS = ('book/deep-dive/optimization/l3-5-om-tools.md', 'book/deep-dive/optimization/l3-8-boptest-genopt.md')
L35 = ('OpenModelica/OMPython', 'OpenModelica/OMSens', 'OpenModelica/OMSens_Qt', 'OpenModelica/OMSysIdent', 'OpenModelica/OMOptim', 'OpenModelica/OpenModelica-doc')
L38 = ('ibpsa/project1-boptest', 'lbl-srg/GenOpt')
DIST_JA = {'OMSimulator (command)': '`OMSimulator`（コマンド）', 'OMSimulatorPython3 (command)': '`OMSimulatorPython3`（コマンド）', 'libOMSimulator.so': '`libOMSimulator.so`',
           'libomsensplugin.so (the OMSens_Qt plugin for OMEdit)': '`libomsensplugin.so`（OMEdit の OMSens_Qt プラグイン）', 'libipopt.a': '`libipopt.a`',
           'OMOptim (command)': '`OMOptim`（コマンド）', 'OMSysIdent (any file named OMSysIdent*)': '`OMSysIdent` という名前のファイル',
           'Python module OMPython (system python3)': 'Python のモジュール `OMPython`', 'Python module OMSens (system python3)': 'Python のモジュール `OMSens`'}


def read_csv(name, root=SOURCE):
    with (Path(root) / name).open(newline='') as f:
        return list(csv.DictReader(f))


class Data:
    def __init__(self, root=SOURCE):
        self.repos = {r['repo']: r for r in read_csv('repos.csv', root)}
        self.dist = read_csv('omc_distribution.csv', root)
        self.cases = [r['name'] for r in read_csv('boptest_testcases.csv', root)]
        self.prov = json.loads((Path(root) / 'provenance.json').read_text(encoding='utf-8'))


def short(repo):
    return repo.split('/')[1]


def release(r):
    return f"{r['latest_release_tag']}（{r['latest_release_date']}）" if r['latest_release_date'] else 'なし'


def row_state(d, repo):
    r = d.repos[repo]
    return f"| {short(repo)} | {'archive 済み' if r['archived'] == 'true' else 'archive ではない'} | {r['pushed']} | {release(r)} |"


def row_state_full(d, repo):
    r = d.repos[repo]
    lic = '識別子なし' if r['license_spdx'] in ('NOASSERTION', '（なし）') else r['license_spdx']
    return f"| {short(repo)} | {'archive 済み' if r['archived'] == 'true' else 'archive ではない'} | {r['pushed']} | {release(r)} | {lic} |"


def row_dist(r):
    return f"| {DIST_JA[r['item']]} | {'ある' if r['present'] == 'yes' else 'ない'} |"


def all_rows(d):
    return {'state l3-5': [row_state(d, r) for r in L35], 'dist': [row_dist(r) for r in d.dist], 'state l3-8': [row_state_full(d, r) for r in L38]}


def build(out):
    out = Path(out)
    d = Data()
    for path in sorted(SOURCE.glob('*.csv')) + [SOURCE / 'provenance.json']:
        if path.parent != out:
            shutil.copyfile(path, out / path.name)
    assert d.repos['OpenModelica/OMOptim']['archived'] == 'true'
    assert d.repos['OpenModelica/OMSysIdent']['pushed'] < '2022-01-01'
    assert d.repos['lbl-srg/GenOpt']['pushed'] < '2017-01-01'
    assert len(d.cases) == 12
    (out / 'README.md').write_text('\n'.join([
        '# data/optimization-tools', '',
        'State of the repositories of OpenModelica-side optimization tools, BOPTEST and GenOpt, and what the local omc 1.27.2 packages contain (L3-5, L3-8).', '',
        f'- Confirmed on {d.prov["date"]} (local run, {d.prov["omc"]}); the dates move on, so rerun the script to refresh.',
        f'- How: `{d.prov["command"]}`. Source: {d.prov["source"]}.',
        '- repos.csv: archived flag, default branch, created and last-push dates, the license identifier GitHub reports (NOASSERTION means GitHub could not match the license file to an SPDX identifier, not that there is none), and the latest GitHub release.',
        '- omc_distribution.csv: whether files exist in the apt packages of omc 1.27.2 (nothing is executed, nothing is installed).',
        '- boptest_testcases.csv: the directory names under testcases/ of ibpsa/project1-boptest.',
        '- No tool was installed or run. The page tables come from src/Python/figures/fig_optimization_tools.py, which calls neither GitHub nor omc.', ''
    ]), encoding='utf-8')
    return {'rows': all_rows(d), 'date': d.prov['date'], 'cases': str(len(d.cases))}


def CLAIMS(values):
    return [line for lines in values['rows'].values() for line in lines]


if __name__ == '__main__':
    if '--rows' in sys.argv:
        for name, lines in all_rows(Data()).items():
            print(f'## {name}')
            print('\n'.join(lines))
            print()
    else:
        build(SOURCE)
