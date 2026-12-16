#!/usr/bin/env python3
"""最適化・感度・同定の周辺の道具のリポジトリの状態を GitHub の API から拾い、手元の omc の配布物の中身と一緒に data/optimization-tools/ に書き直す（S144、L3-5・L3-8）。

使い方（リポジトリ直下）: python3 src/Modelica/optimization-experiments/refresh_optimization_tools.py
- 読むだけ。`gh api`（認証つきだが、公開リポジトリの読み取りしかしない）で GitHub の API を呼ぶ。書き込み・設定変更の呼び出しはしない
- 日付は変わっていくので、取得日（date）を provenance.json と CSV に残す。ページの表は「<取得日> に確認」と書く
- 書くのは data/optimization-tools/ の CSV と provenance.json だけ。何も入れない（OMPython も入れない）
- 手元の omc の配布物は、ファイルがあるかどうかを見るだけ（実行しない）
"""
import csv
import datetime
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'data/optimization-tools'
REPOS = ('OpenModelica/OMSens', 'OpenModelica/OMSens_Qt', 'OpenModelica/OMSysIdent', 'OpenModelica/OMOptim', 'OpenModelica/OMPython',
         'OpenModelica/OpenModelica-doc', 'OpenModelica/OpenModelica', 'ibpsa/project1-boptest', 'lbl-srg/GenOpt')
COLUMNS = {
    'repos.csv': ('repo', 'archived', 'default_branch', 'created', 'pushed', 'license_spdx', 'latest_release_tag', 'latest_release_date'),
    'omc_distribution.csv': ('item', 'present', 'where'),
    'boptest_testcases.csv': ('name',),
}


def gh(path):
    """gh api の JSON を返す。404（リリースが無いなど）は None。"""
    done = subprocess.run(['gh', 'api', path], capture_output=True, text=True)
    if done.returncode != 0:
        if 'Not Found' in done.stdout + done.stderr or '404' in done.stderr:
            return None
        raise SystemExit(f'gh api {path} failed: {done.stderr.strip()[:200]}')
    return json.loads(done.stdout)


def write_csv(name, rows):
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(COLUMNS[name])
        w.writerows([r.get(c, '') for c in COLUMNS[name]] for r in rows)


def repos_part():
    rows = []
    for repo in REPOS:
        info = gh(f'repos/{repo}')
        rel = gh(f'repos/{repo}/releases/latest')
        rows.append({'repo': repo, 'archived': str(info['archived']).lower(), 'default_branch': info['default_branch'],
                     'created': info['created_at'][:10], 'pushed': info['pushed_at'][:10],
                     'license_spdx': (info.get('license') or {}).get('spdx_id') or '（なし）',
                     'latest_release_tag': rel['tag_name'] if rel else '（なし）', 'latest_release_date': rel['published_at'][:10] if rel else ''})
        print(repo, rows[-1]['archived'], rows[-1]['pushed'], rows[-1]['latest_release_tag'])
    write_csv('repos.csv', rows)


def omc_part():
    """手元の omc の配布物（apt の 1.27.2）に、道具のファイルがあるか。実行はしない。"""
    omc = shutil.which('omc')
    if omc is None:
        print('omc not found; omc_distribution.csv is not rewritten', file=sys.stderr)
        return None
    version = subprocess.run([omc, '--version'], capture_output=True, text=True, check=True).stdout.strip()
    lib = Path('/usr/lib/x86_64-linux-gnu/omc')
    py_find = 'import importlib.util as u; print(all(u.find_spec(m) is not None for m in %r))'
    checks = [('OMSimulator (command)', shutil.which('OMSimulator'), 'bin/OMSimulator'),
              ('OMSimulatorPython3 (command)', shutil.which('OMSimulatorPython3'), 'bin/OMSimulatorPython3'),
              ('libOMSimulator.so', (lib / 'libOMSimulator.so') if (lib / 'libOMSimulator.so').exists() else None, 'lib/omc/libOMSimulator.so'),
              ('libomsensplugin.so (the OMSens_Qt plugin for OMEdit)', (lib / 'libomsensplugin.so') if (lib / 'libomsensplugin.so').exists() else None, 'lib/omc/libomsensplugin.so'),
              ('libipopt.a', (lib / 'libipopt.a') if (lib / 'libipopt.a').exists() else None, 'lib/omc/libipopt.a'),
              ('OMOptim (command)', shutil.which('OMOptim'), 'bin/OMOptim'),
              ('OMSysIdent (any file named OMSysIdent*)', next(iter(sorted(lib.glob('*OMSysIdent*'))), None) or shutil.which('OMSysIdent'), 'lib/omc/ or bin/')]
    rows = [{'item': item, 'present': 'yes' if found else 'no', 'where': where} for item, found, where in checks]
    for mod in ('OMPython', 'OMSens'):
        done = subprocess.run(['python3', '-c', py_find % ([mod],)], capture_output=True, text=True)
        rows.append({'item': f'Python module {mod} (system python3)', 'present': 'yes' if done.stdout.strip() == 'True' else 'no', 'where': 'python3 -c import'})
    write_csv('omc_distribution.csv', rows)
    return version


def boptest_part():
    items = gh('repos/ibpsa/project1-boptest/contents/testcases')
    write_csv('boptest_testcases.csv', [{'name': x['name']} for x in sorted(items, key=lambda x: x['name']) if x['type'] == 'dir'])


def main():
    if shutil.which('gh') is None:
        print('gh not found', file=sys.stderr)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    repos_part()
    version = omc_part()
    boptest_part()
    prov = {'date': datetime.date.today().isoformat(), 'omc': version,
            'command': 'python3 src/Modelica/optimization-experiments/refresh_optimization_tools.py',
            'source': 'GitHub REST API (repos/<owner>/<repo>, releases/latest, contents/testcases), read only, via gh api',
            'note': 'dates change over time; the pages say the date they were confirmed'}
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('wrote data/optimization-tools')
    return 0


if __name__ == '__main__':
    sys.exit(main())
