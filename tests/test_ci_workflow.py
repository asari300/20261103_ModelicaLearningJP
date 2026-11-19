"""ci.yml の静的な検査（S035、監査の指摘 9・10）。PyYAML を使わず、ci.yml の決まった字下げで読む。

- 全ジョブに timeout-minutes がある（無いと既定の 360 分待つ）。
- パイプ（a | b）のある run は、shell: bash（-eo pipefail）か set -o pipefail で動く（既定の shell は bash -e で、a の失敗が隠れる）。
- OpenModelica の apt 鍵を keyring にする step は、公式の指紋（OPENMODELICA_KEY_FPRS）を照合する。
- `apt-get install` は scripts/apt-install.sh を通す（取得に時間の上限を付けてやり直す。S041）。やり直しの合計時間はジョブの timeout-minutes に収まる。
shortcut: 字下げと `- ` 始まりで step を切るだけ。ジョブの書き方を変えたら（anchors、reusable workflow など）ここも直す。
"""
import re
import unittest
from pathlib import Path

CI = Path(__file__).resolve().parents[1] / '.github/workflows/ci.yml'
APT_SH = CI.parents[2] / 'scripts/apt-install.sh'
APT_TRIES = 3                         # scripts/apt-install.sh の試行回数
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
            if 'apt-get install' in run:
                out.append(f'{name}: {label}: apt-get install を直接呼んでいる（scripts/apt-install.sh を通す）')
            apt_seconds += APT_TRIES * sum(int(x) for x in re.findall(r'apt-install\.sh (\d+) ', run))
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

    def test_apt_install_script_cuts_a_stalled_download_and_retries(self):
        sh = APT_SH.read_text(encoding='utf-8')
        self.assertIn('sudo timeout -k', sh)                  # root の timeout なので、apt の子（取得の helper）まで確実に止まる
        self.assertIn('--download-only', sh)                  # dpkg の途中で切らない。切るのは取得だけ
        self.assertEqual(len(re.findall(r'for i in (?:\S+ ){%d}\S+; do' % (APT_TRIES - 1), sh)), 1)

    def test_fingerprints_are_pinned(self):
        text = CI.read_text(encoding='utf-8')
        m = re.search(r'^  OPENMODELICA_KEY_FPRS: "([0-9A-F ]+)"$', text, re.M)
        self.assertIsNotNone(m)
        self.assertEqual([len(x) for x in m.group(1).split()], [40, 40])


if __name__ == '__main__':
    unittest.main()
