"""ci.yml の静的な検査（S035、監査の指摘 9・10）。PyYAML を使わず、ci.yml の決まった字下げで読む。

- 全ジョブに timeout-minutes がある（無いと既定の 360 分待つ）。
- パイプ（a | b）のある run は、shell: bash（-eo pipefail）か set -o pipefail で動く（既定の shell は bash -e で、a の失敗が隠れる）。
- OpenModelica の apt 鍵を keyring にする step は、公式の指紋（OPENMODELICA_KEY_FPRS）を照合する。
- 外部から取った内容を確かめずに shell へ流す形（`curl ... | sudo bash`、`| sh`）が無い。OpenFOAM の追加スクリプトは先頭が `#!` かを確かめてから実行する（S044、断片は偽の curl で動かす）。
- `apt-get install` は scripts/apt-install.sh を通す（取得に時間の上限を付けてやり直す。S041）。やり直しの合計時間はジョブの timeout-minutes に収まる。
- scripts/apt-install.sh の動き（S043）は、偽の sudo・timeout・apt-get を PATH に置いて確かめる（実際の apt とミラーでは回していない）。
- ESI の deb のキャッシュが当たったら、SHA-256 の一覧と照合して配布元に接続せず入れる（S134）。一覧が無い・合わないときの落ち先、一覧と ESI_DEB_MIN・ファイル名の整合、stale が接続できなくても落ちないこと。
- どの試験の群もどこかのジョブで回る。core を回すのは core ジョブだけで、ほかのジョブは `validate_all.py --no-core` で自分の群だけを回す（S148）。
- ESI の deb のキャッシュと失敗時の診断（S060）: precice-openfoam の step の順（戻す → 入れる → 保存）、キーに版が入ること、actions の固定の流儀、scripts/esi-deb-cache.sh の動き（偽の archives・partial で。実際の apt・キャッシュでは回していない）。
- OpenModelica を入れる 3 か所は、版ごとの保管庫（1.27.2）を取得元にし、流動の apt の release を使わない（S233、ADR-0012）。
shortcut: 字下げと `- ` 始まりで step を切るだけ。ジョブの書き方を変えたら（anchors、reusable workflow など）ここも直す。
"""
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

CI = Path(__file__).resolve().parents[1] / '.github/workflows/ci.yml'
APT_SH = CI.parents[2] / 'scripts/apt-install.sh'
ESI_SH = CI.parents[2] / 'scripts/esi-deb-cache.sh'
ESI_LIST = CI.parents[2] / 'scripts/esi-debs-2606.sha256'
APT_TRIES = 3                         # scripts/apt-install.sh の既定の試行回数（`APT_TRIES=N sh ...` で替える。S043）
PIPE = re.compile(r'(?<!\|)\|(?!\|)')


def problems(text):
    out = []
    jobs = re.split(r'^  ([a-z][a-z-]*):\n', text.split('\njobs:\n', 1)[1], flags=re.M)[1:]
    for name, body in zip(jobs[::2], jobs[1::2]):
        if not re.search(r'^    timeout-minutes: \d+$', body, re.M):
            out.append(f'{name}: timeout-minutes が無い')
        apt_seconds = 0
        for step in re.split(r'^      - ', body, flags=re.M)[1:]:
            m = re.search(r'^(?: {8})?run: (.*(?:\n(?:          .*|\s*))*)', step, re.M)
            if not m:
                continue
            run = m.group(1)
            label = step.splitlines()[0]
            if PIPE.search(run.lstrip('|')) and not (re.search(r'^        shell: bash$', step, re.M) or 'set -o pipefail' in run):
                out.append(f'{name}: {label}: パイプがあるのに pipefail が無い')
            if re.search(r'\|\s*(?:sudo(?:\s+-\S+)*\s+)?(?:ba|da)?sh\b', run):
                out.append(f'{name}: {label}: 取得した内容を確かめずに shell へ流している（ファイルに取って確かめてから動かす）')
            if 'apt-get install' in run:
                out.append(f'{name}: {label}: apt-get install を直接呼んでいる（scripts/apt-install.sh を通す）')
            for tries, limit in re.findall(r'(?:APT_TRIES=(\d+) )?sh scripts/apt-install\.sh (\d+) ', run):
                apt_seconds += int(tries or APT_TRIES) * int(limit)
            if 'openmodelica-keyring' in run and 'OPENMODELICA_KEY_FPRS' not in run:
                out.append(f'{name}: {label}: OpenModelica の鍵の指紋を照合していない')
        m = re.search(r'^    timeout-minutes: (\d+)$', body, re.M)
        if m and apt_seconds > int(m.group(1)) * 60 - 300:       # 残り 5 分は apt 以外の step の分
            out.append(f'{name}: apt のやり直しの合計 {apt_seconds} 秒が timeout-minutes に収まらない')
    return out


class CiWorkflow(unittest.TestCase):
    def test_hardening(self):
        self.assertEqual(problems(CI.read_text(encoding='utf-8')), [])

    def test_step_names_with_a_colon_are_quoted(self):
        # 「- name: IBPSA: …」は YAML として読めず、run がジョブ 0 件で失敗する（run 47007255146、S107）
        bad = re.compile(r'^\s+(?:- )?name: [^"\'\n][^\n]*: ', re.M)
        self.assertEqual(bad.findall(CI.read_text(encoding='utf-8')), [])
        self.assertTrue(bad.search('      - name: IBPSA: 物理\n'))

    def test_detects_problems(self):
        bad = 'x\njobs:\n  a:\n    runs-on: x\n    steps:\n      - name: t\n        run: omc a.mos | tee b.log\n'
        self.assertEqual(len(problems(bad)), 2)

    def test_detects_a_pipe_in_a_step_that_starts_with_run(self):
        # `- run: a | b` has no indent on its first line after the split
        bad = 'x\njobs:\n  a:\n    runs-on: x\n    timeout-minutes: 5\n    steps:\n      - run: omc a.mos | tee b.log\n'
        self.assertEqual(len(problems(bad)), 1)

    def test_detects_a_bare_apt_get_install_and_a_too_short_job_timeout(self):
        job = 'x\njobs:\n  a:\n    runs-on: x\n    timeout-minutes: %d\n    steps:\n      - run: %s\n'
        self.assertEqual(len(problems(job % (5, 'sudo apt-get install -y x'))), 1)
        self.assertEqual(problems(job % (30, 'sh scripts/apt-install.sh 300 x')), [])
        self.assertEqual(len(problems(job % (10, 'sh scripts/apt-install.sh 300 x'))), 1)       # 900 秒 > 10 分 - 5 分

    def test_per_job_apt_tries_count_in_the_timeout_sum(self):
        job = 'x\njobs:\n  a:\n    runs-on: x\n    timeout-minutes: %d\n    steps:\n      - run: APT_TRIES=5 sh scripts/apt-install.sh 300 x\n'
        self.assertEqual(problems(job % 30), [])                                  # 1500 秒 = 30 分 - 5 分
        self.assertEqual(len(problems(job % 29)), 1)

    def test_apt_install_script_cuts_a_stalled_download_and_retries(self):
        sh = APT_SH.read_text(encoding='utf-8')
        self.assertIn('sudo timeout -k', sh)                  # root の timeout なので、apt の子（取得の helper）まで確実に止まる
        self.assertIn('--download-only', sh)                  # dpkg の途中で切らない。切るのは取得だけ
        self.assertEqual(subprocess.run(['sh', '-n', str(APT_SH)]).returncode, 0)

    def test_detects_a_download_piped_into_a_shell(self):
        job = 'x\njobs:\n  a:\n    runs-on: x\n    timeout-minutes: 5\n    steps:\n      - run: %s\n'
        for cmd in ('curl -fsSL https://e/x.sh | sudo bash', 'curl -fsSL https://e/x.sh | sh', 'curl -s https://e/x.sh | sudo -E bash -s'):
            self.assertEqual(len([p for p in problems(job % cmd) if 'shell へ流している' in p]), 1, cmd)
        self.assertEqual(problems(job % 'sudo bash "$f"'), [])


def job_steps(name):
    text = CI.read_text(encoding='utf-8')
    body = re.search(rf'^  {name}:\n(.*?)(?=^  [a-z][a-z-]*:\n|\Z)', text.split('\njobs:\n', 1)[1], re.M | re.S).group(1)
    return body, re.split(r'^      - ', body, flags=re.M)[1:]


GROUPS_JSON = CI.parents[2] / 'tests/validation_groups.json'
OPTIONAL_FLAGS = ('fmi', 'ssp', 'protocols', 'lang', 'site')


def validate_all_calls(text):
    """ジョブ名 -> そのジョブの validate_all の呼び出し（コメント行を除く各行の、validate_all.py|sh より後ろ）。"""
    out = {}
    jobs = re.split(r'^  ([a-z][a-z-]*):\n', text.split('\njobs:\n', 1)[1], flags=re.M)[1:]
    for name, body in zip(jobs[::2], jobs[1::2]):
        out[name] = [m for line in body.splitlines() if not line.lstrip().startswith('#') for m in re.findall(r'validate_all\.(?:py|sh)(.*)', line)]
    return out


def covered_groups(text, groups):
    """ci.yml のどこかのジョブで回る群の名前。旗（--fmi など）か、群の試験ファイルをすべて run に書いた形（lang・site のジョブ）。"""
    calls = [c for cs in validate_all_calls(text).values() for c in cs]
    runs = '\n'.join(l for l in text.splitlines() if not l.lstrip().startswith('#'))
    covered = {'core'} if any('--no-core' not in c for c in calls) else set()
    for g in OPTIONAL_FLAGS:
        if any(f'--{g}' in c for c in calls) or (groups[g] and all(f in runs for f in groups[g])):
            covered.add(g)
    return covered


class CiCoversEveryTestGroup(unittest.TestCase):
    def setUp(self):
        self.groups = json.loads(GROUPS_JSON.read_text(encoding='utf-8'))
        self.text = CI.read_text(encoding='utf-8')

    def test_every_group_runs_in_some_job(self):
        self.assertEqual(covered_groups(self.text, self.groups), {'core', *OPTIONAL_FLAGS})
        self.assertEqual(set(self.groups), {'core', *OPTIONAL_FLAGS})          # 群が増えたら、ここと validate_all.py と ci.yml に足す

    def test_the_browser_suite_runs_in_some_job(self):
        self.assertTrue(any('--browser' in c for cs in validate_all_calls(self.text).values() for c in cs))

    def test_only_the_core_job_runs_core(self):
        calls = validate_all_calls(self.text)
        self.assertEqual([j for j, cs in calls.items() if any('--no-core' not in c for c in cs)], ['core'])
        self.assertEqual(sorted(j for j, cs in calls.items() if cs and any('--no-core' in c for c in cs)), ['browser', 'fmi', 'protocols'])

    def test_detects_a_group_that_no_job_runs(self):
        groups = {'core': ['test_a.py'], 'fmi': ['test_f.py'], 'ssp': ['test_s.py'], 'protocols': ['test_p.py'], 'lang': ['test_l.py'], 'site': ['test_site.py']}
        ci = 'x\njobs:\n  core:\n    steps:\n      - run: sh scripts/validate_all.sh\n  fmi:\n    steps:\n      - run: py scripts/validate_all.py --no-core --fmi\n  lang:\n    steps:\n      - run: python3 -m unittest tests/test_l.py\n'
        self.assertEqual(covered_groups(ci, groups), {'core', 'fmi', 'lang'})
        self.assertEqual(covered_groups(ci.replace('sh scripts/validate_all.sh', 'echo'), groups), {'fmi', 'lang'})   # --no-core しか無ければ core は回らない
        self.assertEqual(covered_groups(ci.replace('--fmi', '').replace('tests/test_l.py', 'tests/x.py'), groups), {'core'})


class EsiDebCache(unittest.TestCase):
    def setUp(self):
        self.body, self.steps = job_steps('precice-openfoam')
        self.install = next(i for i, s in enumerate(self.steps) if s.startswith('name: OpenFOAM v2606（ESI'))      # 従来の経路（配布元から取る）
        self.offline = next(i for i, s in enumerate(self.steps) if s.startswith('name: OpenFOAM v2606 を入れる'))  # S134: キャッシュの deb だけ
        self.verify = next(i for i, s in enumerate(self.steps) if 'esi-deb-cache.sh verify' in s)

    def uses(self, action):
        return [i for i, s in enumerate(self.steps) if re.search(rf'^(?:        )?uses: {action}', s, re.M)]

    def test_the_esi_step_dumps_the_partial_files_when_a_download_fails(self):
        step = self.steps[self.install]
        self.assertRegex(step, r'(?m)^        env:\n          APT_FAIL_HOOK: .*esi-deb-cache\.sh diagnose')
        self.assertIn('sh scripts/apt-install.sh 300 openfoam', step)          # 失敗の終了コードは apt-install.sh がそのまま返す

    def test_restore_comes_before_install_and_save_after_it(self):
        restore, save = self.uses('actions/cache/restore@'), self.uses('actions/cache/save@')
        self.assertEqual((len(restore), len(save)), (1, 1))
        self.assertLess(restore[0], self.install)
        self.assertGreater(save[0], self.install)
        self.assertIn("steps.esi-cache.outputs.cache-hit != 'true'", self.steps[save[0]])      # 当たったときは保存しない
        self.assertFalse(self.uses('actions/cache@'))                                          # 一体型は job の最後に保存するので使わない
        put = next(i for i, s in enumerate(self.steps) if 'esi-deb-cache.sh restore' in s)
        self.assertTrue(restore[0] < put < self.install)
        self.assertIn("steps.esi-verify.outputs.result == 'nolist'", self.steps[put])          # 一覧が無いときだけ（S134）

    def test_the_cached_debs_are_installed_without_the_vendor_when_the_list_matches(self):
        # S134: 一致したら配布元（dl.openfoam.com）に一切触れない。合わない・一覧が無いときは従来の step に落ちる
        restore = self.uses('actions/cache/restore@')[0]
        self.assertTrue(restore < self.verify < self.offline < self.install)
        verify, off, old = self.steps[self.verify], self.steps[self.offline], self.steps[self.install]
        self.assertIn('id: esi-verify', verify)
        self.assertIn("steps.esi-cache.outputs.cache-hit == 'true'", verify)
        self.assertIn('scripts/esi-debs-${OPENFOAM_VERSION}.sha256', verify)
        self.assertIn("if: steps.esi-verify.outputs.result == 'ok'", off)
        self.assertIn("if: steps.esi-verify.outputs.result != 'ok'", old)                      # 外れ・nolist・mismatch はここ
        for word in ('dl.openfoam.com', 'add-debian-repo', 'apt-get update'):
            self.assertNotIn(word, off.split('\n', 1)[1])
        self.assertRegex(off, r'sh scripts/apt-install\.sh \d+ "\$RUNNER_TEMP"/esi-debs/\*\.deb')     # ESI の deb は ./path で渡し、依存は Ubuntu から
        save = self.steps[self.uses('actions/cache/save@')[0]]
        self.assertIn("steps.esi-cache.outputs.cache-hit != 'true'", save)                     # 保存は外れたときだけ（一覧が合わないときに上書きしない）

    def test_the_list_matches_the_workflow(self):
        rows = [l.split() for l in ESI_LIST.read_text(encoding='utf-8').splitlines() if re.match(r'^[0-9a-f]{64}  ', l)]
        self.assertEqual(len(rows), 6)
        for h, name in rows:
            self.assertRegex(name, r'^openfoam[\w.+~-]*_(?:all|amd64)\.deb$')
        self.assertEqual(len({n for _, n in rows}), 6)
        step = next(s for s in self.steps if 'esi-deb-cache.sh stage' in s)
        self.assertEqual(int(re.search(r'ESI_DEB_MIN: (\d+)', step).group(1)), len(rows))           # 期待の個数と一覧の個数
        version = re.search(r'OPENFOAM_VERSION: "(\d+)"', self.body).group(1)
        self.assertEqual(ESI_LIST.name, f'esi-debs-{version}.sha256')
        self.assertTrue(all(f'{version}.0' in n or n.startswith('openfoam-selector') for _, n in rows))

    def test_the_cache_key_carries_the_versions(self):
        step = self.steps[self.uses('actions/cache/restore@')[0]]
        key = re.search(r'(?m)^          key: (.*)$', step).group(1)
        self.assertRegex(key, r'-v\d+-')                                                        # 手で上げる形の版
        self.assertIn('${{ env.OPENFOAM_VERSION }}', key)
        self.assertIn(re.search(r'(?m)^    runs-on: (\S+)$', self.body).group(1), key)            # runner のイメージ
        save = self.steps[self.uses('actions/cache/save@')[0]]
        self.assertIn('${{ steps.esi-cache.outputs.cache-primary-key }}', save)                 # 保存の鍵は戻した鍵と同じ

    def test_actions_are_pinned_by_a_major_tag_like_the_rest(self):
        uses = re.findall(r'(?m)^\s*(?:- )?uses: (\S+)$', CI.read_text(encoding='utf-8'))
        self.assertTrue(uses)
        for u in uses:
            self.assertRegex(u, r'^[\w.-]+/[\w.-]+(?:/[\w.-]+)?@v\d+$', u)
        self.assertEqual({u.split('@')[1] for u in uses if u.startswith('actions/cache')}, {'v6'})


FAKE_SUDO = '#!/bin/sh\nexec "$@"\n'
FAKE_TIMEOUT = '#!/bin/sh\nshift 3\nexec "$@"\n'            # `timeout -k 10 <上限>` の 3 語を捨てて実行する
# 取得（--download-only）は DL_OK 回目の呼び出しで成功し、それまでは 124（timeout の時間切れ）で終わる。呼び出しのたびに先頭のミラーを記録する
FAKE_APT = """#!/bin/sh
echo "$*" >> "$FAKE_LOG"
case "$*" in
  *--download-only*)
    n=$(( $(cat "$FAKE_COUNT" 2>/dev/null || echo 0) + 1 )); echo $n > "$FAKE_COUNT"
    echo "first=$(head -n 1 "$APT_MIRRORS_FILE" 2>/dev/null | cut -f1)" >> "$FAKE_LOG"
    [ "$n" -ge "$DL_OK" ] || exit 124 ;;
esac
"""
MIRRORS = ('http://us-east-2.ec2.archive.ubuntu.com/ubuntu/\tpriority:1\n'
           'https://archive.ubuntu.com/ubuntu/\tpriority:2\n'
           'https://security.ubuntu.com/ubuntu/\tpriority:3\n')


class AptInstallScript(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        bin_dir = self.tmp / 'bin'
        bin_dir.mkdir()
        for name, body in (('sudo', FAKE_SUDO), ('timeout', FAKE_TIMEOUT), ('apt-get', FAKE_APT)):
            (bin_dir / name).write_text(body)
            (bin_dir / name).chmod(0o755)
        self.mirrors = self.tmp / 'apt-mirrors.txt'
        self.log = self.tmp / 'log'
        self.env = {**os.environ, 'PATH': f'{bin_dir}:{os.environ["PATH"]}', 'FAKE_LOG': str(self.log),
                    'FAKE_COUNT': str(self.tmp / 'count'), 'APT_MIRRORS_FILE': str(self.mirrors)}
        self.env.pop('APT_TRIES', None)

    def run_script(self, dl_ok, tries=None, mirrors=MIRRORS):
        if mirrors is not None:
            self.mirrors.write_text(mirrors)
        env = {**self.env, 'DL_OK': str(dl_ok), **({'APT_TRIES': str(tries)} if tries else {})}
        r = subprocess.run(['sh', str(APT_SH), '300', 'pkg=1'], env=env, capture_output=True, text=True)
        log = self.log.read_text().splitlines() if self.log.exists() else []
        return r, log

    def test_success_on_the_first_try_leaves_the_mirrors_alone(self):
        r, log = self.run_script(dl_ok=1)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.mirrors.read_text(), MIRRORS)
        self.assertEqual([x for x in log if x.startswith('install')], ['install -y -q --download-only pkg=1', 'install -y -q pkg=1'])
        self.assertFalse([x for x in log if x.startswith('update')])

    def test_the_mirror_is_switched_before_each_retry(self):
        r, log = self.run_script(dl_ok=3)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([x for x in log if x.startswith('first=')],
                         ['first=http://us-east-2.ec2.archive.ubuntu.com/ubuntu/',       # 1 回目: 元のまま
                          'first=https://archive.ubuntu.com/ubuntu/',                    # 2 回目の前に替わる
                          'first=http://azure.archive.ubuntu.com/ubuntu/'])              # 3 回目の前にさらに替わる
        self.assertEqual(len([x for x in log if x.startswith('update')]), 2)              # 替えるたびに索引を更新する
        text = self.mirrors.read_text()
        self.assertIn('http://us-east-2.ec2.archive.ubuntu.com/ubuntu/\tpriority:9\n', text)   # 元の先頭は後ろへ回る（失敗のときの予備）
        self.assertEqual(text.count('priority:1\n'), 1)                                       # 先頭は 1 本だけ
        self.assertEqual(log[-1], 'install -y -q pkg=1')

    def test_number_of_tries_follows_apt_tries(self):
        for tries, expected in ((None, 3), (5, 5)):
            self.log.unlink(missing_ok=True)
            (self.tmp / 'count').unlink(missing_ok=True)
            r, log = self.run_script(dl_ok=99, tries=tries)
            self.assertEqual(r.returncode, 1)
            self.assertEqual(len([x for x in log if '--download-only' in x]), expected)
            self.assertEqual(len([x for x in log if x.startswith('update')]), expected - 1)    # 最後の失敗の後は替えない

    def test_without_a_usable_mirror_list_it_only_retries(self):
        for mirrors in (None, 'not a mirror list\n'):
            self.log.unlink(missing_ok=True)
            (self.tmp / 'count').unlink(missing_ok=True)
            self.mirrors.unlink(missing_ok=True)
            r, log = self.run_script(dl_ok=2, mirrors=mirrors)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(len([x for x in log if '--download-only' in x]), 2)
            self.assertFalse([x for x in log if x.startswith('update')])
            self.assertEqual(self.mirrors.read_text() if mirrors else self.mirrors.exists(), mirrors or False)


# OpenFOAM の追加スクリプトを取る step の断片（`sh scripts/apt-install.sh` の手前まで）を、偽の curl・sudo・sleep で動かす（S044）。実際の dl.openfoam.com では回していない
FAKE_CURL = """#!/bin/sh
while [ $# -gt 0 ]; do [ "$1" = -o ] && out=$2; [ "$1" = -w ] && printf 'HTTP 200 type=text/html url=https://dl.openfoam.com/x'; shift; done
n=$(( $(cat "$FAKE_COUNT" 2>/dev/null || echo 0) + 1 )); echo $n > "$FAKE_COUNT"
if [ "$n" -gt "$HTML_FIRST" ]; then printf '#!/bin/bash\\necho ran >> "$FAKE_LOG"\\n' > "$out"; else { echo '<!DOCTYPE html>'; seq 1 25 | sed 's/^/line/'; } > "$out"; fi
"""


class OpenFoamScriptFetch(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        bin_dir = self.tmp / 'bin'
        bin_dir.mkdir()
        for name, body in (('sudo', FAKE_SUDO), ('curl', FAKE_CURL), ('sleep', '#!/bin/sh\n')):
            (bin_dir / name).write_text(body)
            (bin_dir / name).chmod(0o755)
        text = CI.read_text(encoding='utf-8')
        m = re.search(r'- name: OpenFOAM v2606（ESI[^\n]*\n        if: [^\n]*\n        shell: bash\n(?:        env:\n          .*\n)?        run: \|\n((?:          .*\n)+?)          sh scripts/apt-install', text)
        self.assertIsNotNone(m)
        self.fragment = '\n'.join(line[10:] for line in m.group(1).splitlines())
        self.env = {**os.environ, 'PATH': f'{bin_dir}:{os.environ["PATH"]}', 'RUNNER_TEMP': str(self.tmp),
                    'FAKE_LOG': str(self.tmp / 'log'), 'FAKE_COUNT': str(self.tmp / 'count')}

    def run_fragment(self, html_first):
        r = subprocess.run(['bash', '-eo', 'pipefail', '-c', self.fragment], env={**self.env, 'HTML_FIRST': str(html_first)}, capture_output=True, text=True)
        return r, int((self.tmp / 'count').read_text()), (self.tmp / 'log').exists()

    def test_runs_the_script_when_it_starts_with_a_shebang(self):
        r, curls, ran = self.run_fragment(0)
        self.assertEqual((r.returncode, curls, ran), (0, 1, True), r.stderr)

    def test_fetches_again_after_html_and_then_runs(self):
        r, curls, ran = self.run_fragment(2)
        self.assertEqual((r.returncode, curls, ran), (0, 3, True), r.stderr)

    def test_fails_with_the_first_lines_and_never_runs_html(self):
        r, curls, ran = self.run_fragment(99)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual((curls, ran), (3, False))
        out = r.stdout + r.stderr
        self.assertIn('<!DOCTYPE html>', out)
        self.assertIn('HTTP 200 type=text/html url=https://dl.openfoam.com/x', out)       # 状態・content-type・最終 URL
        self.assertIn('line19', out)                                                       # 先頭 20 行（DOCTYPE + line1〜19）
        self.assertNotIn('line20', out)


class AptFailHook(unittest.TestCase):
    def test_the_hook_runs_after_every_failed_attempt_and_the_exit_code_stays(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / 'bin').mkdir()
        for name, body in (('sudo', FAKE_SUDO), ('timeout', FAKE_TIMEOUT), ('apt-get', FAKE_APT)):
            (tmp / 'bin' / name).write_text(body)
            (tmp / 'bin' / name).chmod(0o755)
        env = {**os.environ, 'PATH': f'{tmp / "bin"}:{os.environ["PATH"]}', 'FAKE_LOG': str(tmp / 'log'), 'FAKE_COUNT': str(tmp / 'count'),
               'APT_MIRRORS_FILE': str(tmp / 'none'), 'DL_OK': '99', 'APT_FAIL_HOOK': 'echo hook >> "$FAKE_LOG"'}
        env.pop('APT_TRIES', None)
        r = subprocess.run(['sh', str(APT_SH), '300', 'pkg=1'], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertEqual((tmp / 'log').read_text().splitlines().count('hook'), APT_TRIES)     # 最後の失敗の後にも出す


def make_debs(d, names, size=64):
    d.mkdir(parents=True, exist_ok=True)
    for n in names:
        (d / n).write_bytes(b'!<arch>\ndebian-binary' + bytes(size))


class EsiDebCacheScript(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.arch, self.cache = self.tmp / 'archives', self.tmp / 'cache'
        self.out = self.tmp / 'gh-output'

    def sh(self, *args):
        return subprocess.run(['sh', str(ESI_SH), *map(str, args)], env={**os.environ, 'GITHUB_OUTPUT': str(self.out)}, capture_output=True, text=True)

    def test_syntax(self):
        self.assertEqual(subprocess.run(['sh', '-n', str(ESI_SH)]).returncode, 0)

    def test_stage_takes_only_the_esi_debs_and_never_html(self):
        make_debs(self.arch, ['openfoam2606_2606.0~rc2-1_amd64.deb', 'openfoam-selector_1.0.6-1_all.deb', 'libc6-dev_2.39_amd64.deb'])
        (self.arch / 'openfoam2606-dev_2606.0~rc2-1_amd64.deb').write_text('<!DOCTYPE html>\n' + 'x' * 12000)      # 壊れた取得
        r = self.sh('stage', self.arch, self.cache)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(sorted(p.name for p in self.cache.iterdir()), ['openfoam-selector_1.0.6-1_all.deb', 'openfoam2606_2606.0~rc2-1_amd64.deb'])
        self.assertEqual(self.out.read_text(), 'count=2\n')
        self.assertIn('openfoam2606-dev_2606.0~rc2-1_amd64.deb', r.stdout + r.stderr)                       # 外したものはログに出す

    def test_stage_with_nothing_to_save_reports_zero_and_still_succeeds(self):
        make_debs(self.arch, ['libc6-dev_2.39_amd64.deb'])
        r = self.sh('stage', self.arch, self.cache)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.out.read_text(), 'count=0\n')
        self.assertIn('::warning::', r.stdout)

    def stage_with_min(self, n, minimum):
        names = [f'openfoam{i}_1.0_amd64.deb' for i in range(n)]
        make_debs(self.arch, names)
        env = {**os.environ, 'GITHUB_OUTPUT': str(self.out), 'ESI_DEB_MIN': str(minimum)}
        return subprocess.run(['sh', str(ESI_SH), 'stage', str(self.arch), str(self.cache)], env=env, capture_output=True, text=True)

    def test_stage_does_not_save_a_partial_set_when_a_minimum_is_given(self):
        # S095（S094 の L9）: 5 個しか無いのに保存すると、以後は cache-hit で欠けたまま残る
        r = self.stage_with_min(5, 6)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.out.read_text(), 'count=0\n')
        self.assertIn('::warning::', r.stdout)

    def test_stage_saves_when_the_minimum_is_met(self):
        r = self.stage_with_min(6, 6)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.out.read_text(), 'count=6\n')
        self.assertEqual(len(re.findall(r'(?m)^[0-9a-f]{64}  openfoam\d_1\.0_amd64\.deb$', r.stdout)), 6)       # 一覧を作り直す材料（S134）

    def test_the_workflow_passes_the_expected_count_to_stage(self):
        body, steps = job_steps('precice-openfoam')
        step = next(s for s in steps if 'esi-deb-cache.sh stage' in s)
        self.assertRegex(step, r'(?m)^        env:\n          ESI_DEB_MIN: \d+')

    def test_restore_copies_the_debs_into_archives(self):
        make_debs(self.cache, ['openfoam2606_2606.0~rc2-1_amd64.deb'])
        self.arch.mkdir()
        r = self.sh('restore', self.cache, self.arch)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([p.name for p in self.arch.iterdir()], ['openfoam2606_2606.0~rc2-1_amd64.deb'])

    def test_stale_warns_when_apt_had_to_download_something_the_cache_did_not_have(self):
        make_debs(self.cache, ['openfoam2606_2606.0~rc2-1_amd64.deb'])
        make_debs(self.arch, ['openfoam2606_2606.0~rc2-1_amd64.deb', 'openfoam2606-dev_2606.0-1_amd64.deb'])
        r = self.sh('stale', self.cache, self.arch)
        self.assertEqual(r.returncode, 0)
        self.assertIn('::warning::', r.stdout)
        self.assertIn('openfoam2606-dev_2606.0-1_amd64.deb', r.stdout)
        self.assertNotIn('::warning::', self.sh('stale', self.arch, self.arch).stdout)

    def write_list(self, names, **kw):
        lst = self.tmp / 'list.sha256'
        lst.write_text('# コメント\n\n' + ''.join(f'{hashlib.sha256((self.cache / n).read_bytes()).hexdigest()}  {n}\n' for n in names))
        return lst

    def result(self):
        return self.out.read_text().strip().split('=')[1]

    def test_verify_ok_when_the_cache_matches_the_list_exactly(self):
        names = ['openfoam2606_2606.0~rc2-1_amd64.deb', 'openfoam-selector_1.0.6-1_all.deb']
        make_debs(self.cache, names)
        (self.cache / names[1]).write_bytes(b'!<arch>\nother')
        r = self.sh('verify', self.cache, self.write_list(names))
        self.assertEqual((r.returncode, self.result()), (0, 'ok'), r.stdout + r.stderr)
        self.assertNotIn('::warning::', r.stdout)

    def test_verify_rejects_a_changed_missing_or_extra_deb_and_never_fails_the_step(self):
        names = ['openfoam2606_2606.0~rc2-1_amd64.deb', 'openfoam-selector_1.0.6-1_all.deb']
        make_debs(self.cache, names)
        lst = self.write_list(names)
        (self.cache / names[0]).write_bytes(b'!<arch>\ntampered')                      # ハッシュ違い
        self.out.write_text('')
        r = self.sh('verify', self.cache, lst)
        self.assertEqual((r.returncode, self.result()), (0, 'mismatch'))
        self.assertIn('::warning::', r.stdout)
        (self.cache / names[0]).write_bytes(b'!<arch>\ndebian-binary' + bytes(64))
        (self.cache / names[1]).unlink()                                                # 足りない
        self.out.write_text('')
        self.assertEqual((self.sh('verify', self.cache, lst).returncode, self.result()), (0, 'mismatch'))
        make_debs(self.cache, names)
        (self.cache / 'openfoam-extra_1_all.deb').write_bytes(b'!<arch>\nx')           # 余計
        self.out.write_text('')
        self.assertEqual((self.sh('verify', self.cache, lst).returncode, self.result()), (0, 'mismatch'))

    def test_verify_without_a_list_falls_back_and_prints_the_hashes_to_make_one(self):
        make_debs(self.cache, ['openfoam2606_2606.0~rc2-1_amd64.deb'])
        for lst in (self.tmp / 'missing', self.write_list([])):                          # 無い・コメントだけ
            self.out.write_text('')
            r = self.sh('verify', self.cache, lst)
            self.assertEqual((r.returncode, self.result()), (0, 'nolist'))
            self.assertIn('::warning::', r.stdout)
            self.assertRegex(r.stdout, r'(?m)^[0-9a-f]{64}  openfoam2606_2606\.0~rc2-1_amd64\.deb$')

    def test_verify_with_a_missing_cache_directory_is_a_mismatch_not_a_crash(self):
        make_debs(self.cache, ['openfoam2606_1_amd64.deb'])
        lst = self.write_list(['openfoam2606_1_amd64.deb'])
        r = self.sh('verify', self.tmp / 'nodir', lst)
        self.assertEqual((r.returncode, self.result()), (0, 'mismatch'))

    def index(self, hashes):
        d = self.tmp / 'idx'
        d.mkdir(exist_ok=True)
        (d / 'Packages.gz').write_bytes(gzip.compress(''.join(f'Package: p\nSHA256: {h}\n\n' for h in hashes).encode()))
        return f'file://{d}/Packages.gz'

    def stale(self, url, lst):
        return subprocess.run(['sh', str(ESI_SH), 'stale', str(self.cache), str(self.arch), str(lst)], env={**os.environ, 'ESI_INDEX_URL': url}, capture_output=True, text=True)

    def test_stale_checks_the_vendor_index_when_it_can_and_only_warns_when_it_cannot(self):
        names = ['openfoam2606_1_amd64.deb']
        make_debs(self.cache, names)
        self.arch.mkdir()
        lst = self.write_list(names)
        h = hashlib.sha256((self.cache / names[0]).read_bytes()).hexdigest()
        r = self.stale(self.index([h, 'f' * 64]), lst)                                   # 索引にある → 警告なし
        self.assertEqual((r.returncode, '::warning::' in r.stdout), (0, False))
        r = self.stale(self.index(['f' * 64]), lst)                                      # 索引に無い → 古い疑い
        self.assertEqual((r.returncode, '::warning::' in r.stdout, h in r.stdout), (0, True, True))
        r = self.stale(f'file://{self.tmp}/nothing.gz', lst)                             # 取れない → 落とさず「確認できなかった」
        self.assertEqual(r.returncode, 0)
        self.assertIn('確認できなかった', r.stdout)
        (self.tmp / 'html.gz').write_text('<!DOCTYPE html><title>One moment, please...</title>')   # ボット確認の HTML
        r = self.stale(f'file://{self.tmp}/html.gz', lst)
        self.assertEqual(r.returncode, 0)
        self.assertIn('確認できなかった', r.stdout)

    def test_stale_without_a_list_does_not_touch_the_network(self):
        make_debs(self.cache, ['openfoam2606_1_amd64.deb'])
        self.arch.mkdir()
        r = self.stale('http://127.0.0.1:9/never', self.tmp / 'missing')
        self.assertEqual((r.returncode, r.stdout), (0, ''))

    def test_diagnose_lists_names_and_sizes_and_shows_only_the_head_of_text(self):
        part = self.tmp / 'partial'
        make_debs(part, ['openfoam2606_2606.0~rc2-1_amd64.deb'])
        (part / 'openfoam2606-dev_2606.0~rc2-1_amd64.deb.FAILED').write_text('<!DOCTYPE html>\n' + 'y' * 5000 + '\n' + ''.join(f'line{i}\n' for i in range(1, 40)))
        r = self.sh('diagnose', part)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = r.stdout + r.stderr
        self.assertIn('openfoam2606-dev_2606.0~rc2-1_amd64.deb.FAILED', out)
        self.assertIn('<!DOCTYPE html>', out)
        self.assertIn('line18', out)                                                                        # 先頭 20 行（DOCTYPE・長い行・line1〜18）
        self.assertNotIn('line19', out)
        self.assertNotIn('debian-binary', out)                                                             # バイナリは中身を出さない
        self.assertNotIn('y' * 300, out)                                                                    # 長い 1 行も切る
        self.assertEqual(self.sh('diagnose', self.tmp / 'missing').returncode, 0)


class CiWorkflowFingerprints(unittest.TestCase):
    def test_fingerprints_are_pinned(self):
        text = CI.read_text(encoding='utf-8')
        m = re.search(r'^  OPENMODELICA_KEY_FPRS: "([0-9A-F ]+)"$', text, re.M)
        self.assertIsNotNone(m)
        self.assertEqual([len(x) for x in m.group(1).split()], [40, 40])


OMC_ARCHIVE = 'https://build.openmodelica.org/omc/builds/linux/releases/1.27.2/ noble release'
OMC_PIN = 'omc=1.27.2-1 omlibrary=1.27.2-1'
ADR_0012 = CI.parents[2] / 'doc/adr/0012-omc-1-27-2-from-release-archive.md'


def omc_source_problems(text):
    """OpenModelica を入れる行が、版ごとの保管庫と 1.27.2-1 の固定で揃っているか（S233）。流動の apt の release は 1.28.0 だけになった。"""
    lines = [l for l in text.splitlines() if 'sources.list.d/openmodelica.list' in l]
    out = [f'取得元が保管庫の行でない: {l.strip()}' for l in lines if f'{OMC_ARCHIVE}"' not in l]
    out += [f'流動の apt を取得元にしている: {l.strip()}' for l in text.splitlines() if re.search(r'build\.openmodelica\.org/apt\s+noble\b', l)]
    pins = text.count(f'--no-install-recommends {OMC_PIN}')
    if not lines or len(lines) != pins:
        out.append(f'取得元の行 {len(lines)} 本と固定 {pins} 本が揃わない')
    return out


class OpenModelicaArchiveSource(unittest.TestCase):
    def test_every_openmodelica_install_uses_the_1_27_2_archive(self):
        text = CI.read_text(encoding='utf-8')
        self.assertEqual(omc_source_problems(text), [])
        self.assertEqual(text.count('sources.list.d/openmodelica.list'), 3)       # buildings・openmodelica・ibpsa-aixlib

    def test_detects_the_floating_release_index(self):
        bad = 'echo "deb [signed-by=k] https://build.openmodelica.org/apt noble release" | sudo tee /etc/apt/sources.list.d/openmodelica.list\nsh scripts/apt-install.sh 300 --no-install-recommends omc=1.27.2-1 omlibrary=1.27.2-1\n'
        self.assertEqual(len(omc_source_problems(bad)), 2)

    def test_adr_0012_records_the_same_pin_and_url(self):
        adr = ADR_0012.read_text(encoding='utf-8')
        for needle in ('1.27.2-1', OMC_ARCHIVE.split(' ')[0], 'OPENMODELICA_KEY_FPRS'):
            self.assertIn(needle, adr)


if __name__ == '__main__':
    unittest.main()
