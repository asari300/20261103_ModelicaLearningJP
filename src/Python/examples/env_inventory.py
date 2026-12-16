"""02 章の数（道具・タスク・CI のジョブ・依存）を、設定ファイルから読んで表示する（S083）。標準ライブラリだけ。

    python3 src/Python/examples/env_inventory.py

読むだけで、何も入れず、何も書かず、ネットワークにも出ない。ジョブの分け方（下の 4 つ）は ci.yml のコメントと
ADR-0002・0004 を読んで人が決めた。ci.yml にジョブが足されると、test_ch02_environment がどの組にも入っていないジョブを知らせる。
"""
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

# 対応する mise のタスクが手元にあるジョブ（ジョブ名 -> タスク名）。検査の範囲は同じとは限らない（core は 4 step のうち 3、rust は 5 step のうち 3）
WITH_TASK = {'core': 'check', 'lang': 'lang:test', 'rust': 'rust:test', 'fmi': 'fmi:test', 'browser': 'browser:test', 'marimo': 'marimo:check', 'site': 'site:check'}  # site は S120。site:check が site ジョブの 3 step（npm ci・build・検査）を全部回す
# タスクは無いが、README の手順で別の .venv を作れば手元で動かせるジョブ
OTHER_VENV = ('protocols',)
# 外部の道具（OpenModelica・Buildings・IBPSA と AixLib・Rumoca の CLI）を別に入れれば動かせるジョブ
OWN_TOOL = ('openmodelica', 'buildings', 'ibpsa-aixlib', 'rumoca')
# 手元に入れないジョブ（ADR-0002・0004: preCICE・OpenFOAM）
NOT_LOCAL = ('precice', 'precice-openfoam', 'openfoam')


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


def tools():
    """mise.toml の [tools]: {道具: 版の指定}。Rust は {version, ...} の表なので version だけ取る。"""
    raw = tomllib.loads(read('mise.toml'))['tools']
    return {k: (v['version'] if isinstance(v, dict) else v) for k, v in raw.items()}


def tasks():
    return list(tomllib.loads(read('mise.toml'))['tasks'])


def lock_entries():
    """mise.lock の [[tools.<名前>]] の名前を、項の数だけ並べる（Julia は 2 項）。"""
    return re.findall(r'(?m)^\[\[tools\.(\w+)\]\]', read('mise.lock'))


def ci_jobs():
    after = read('.github/workflows/ci.yml').split('\njobs:\n', 1)[1]
    return re.findall(r'(?m)^  ([a-z][a-z-]*):\s*$', after)


def requirements():
    """要求ファイルごとの == で固定した数（-r で別のファイルを読む行は数えない）。"""
    files = {'slides': 'scripts/requirements-slides.txt', 'browser': 'requirements-browser.txt', 'fmi': 'requirements-fmi.txt', 'marimo': 'requirements-marimo.txt'}
    return {k: len(re.findall(r'(?m)^[\w.-]+==', read(p))) for k, p in files.items()}


def job_split(jobs=None):
    jobs = ci_jobs() if jobs is None else jobs
    return {'with_task': [j for j in jobs if j in WITH_TASK], 'other_venv': [j for j in jobs if j in OTHER_VENV],
            'own_tool': [j for j in jobs if j in OWN_TOOL], 'not_local': [j for j in jobs if j in NOT_LOCAL]}


def main():
    t, entries, split, req = tools(), lock_entries(), job_split(), requirements()
    print(f'tools={len(t)} lock_names={len(set(entries))} lock_entries={len(entries)} tasks={len(tasks())}')
    print('ci_jobs={} {}'.format(len(ci_jobs()), ' '.join(f'{k}={len(v)}' for k, v in split.items())))
    print('requirements=' + ' '.join(f'{k}:{n}' for k, n in req.items()))


if __name__ == '__main__':
    main()
