"""ci.yml の静的な検査（S035、監査の指摘 9・10）。PyYAML を使わず、ci.yml の決まった字下げで読む。

- 全ジョブに timeout-minutes がある（無いと既定の 360 分待つ）。
- パイプ（a | b）のある run は、shell: bash（-eo pipefail）か set -o pipefail で動く（既定の shell は bash -e で、a の失敗が隠れる）。
- OpenModelica の apt 鍵を keyring にする step は、公式の指紋（OPENMODELICA_KEY_FPRS）を照合する。
- 外部から取った内容を確かめずに shell へ流す形（`curl ... | sudo bash`、`| sh`）が無い。OpenFOAM の追加スクリプトは先頭が `#!` かを確かめてから実行する（S044、断片は偽の curl で動かす）。
- `apt-get install` は scripts/apt-install.sh を通す（取得に時間の上限を付けてやり直す。S041）。やり直しの合計時間はジョブの timeout-minutes に収まる。
- scripts/apt-install.sh の動き（S043）は、偽の sudo・timeout・apt-get を PATH に置いて確かめる（実際の apt とミラーでは回していない）。
shortcut: 字下げと `- ` 始まりで step を切るだけ。ジョブの書き方を変えたら（anchors、reusable workflow など）ここも直す。
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

CI = Path(__file__).resolve().parents[1] / '.github/workflows/ci.yml'
APT_SH = CI.parents[2] / 'scripts/apt-install.sh'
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
        m = re.search(r'- name: OpenFOAM v2606[^\n]*\n        shell: bash\n        run: \|\n((?:          .*\n)+?)          sh scripts/apt-install', text)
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


class CiWorkflowFingerprints(unittest.TestCase):
    def test_fingerprints_are_pinned(self):
        text = CI.read_text(encoding='utf-8')
        m = re.search(r'^  OPENMODELICA_KEY_FPRS: "([0-9A-F ]+)"$', text, re.M)
        self.assertIsNotNone(m)
        self.assertEqual([len(x) for x in m.group(1).split()], [40, 40])


if __name__ == '__main__':
    unittest.main()
