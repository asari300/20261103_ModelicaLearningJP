"""ci.yml の静的な検査（S035、監査の指摘 9・10）。PyYAML を使わず、ci.yml の決まった字下げで読む。

- 全ジョブに timeout-minutes がある（無いと既定の 360 分待つ）。
- パイプ（a | b）のある run は、shell: bash（-eo pipefail）か set -o pipefail で動く（既定の shell は bash -e で、a の失敗が隠れる）。
- OpenModelica の apt 鍵を keyring にする step は、公式の指紋（OPENMODELICA_KEY_FPRS）を照合する。
shortcut: 字下げと `- ` 始まりで step を切るだけ。ジョブの書き方を変えたら（anchors、reusable workflow など）ここも直す。
"""
import re
import unittest
from pathlib import Path

CI = Path(__file__).resolve().parents[1] / '.github/workflows/ci.yml'
PIPE = re.compile(r'(?<!\|)\|(?!\|)')


def problems(text):
    out = []
    jobs = re.split(r'^  ([a-z][a-z-]*):\n', text.split('\njobs:\n', 1)[1], flags=re.M)[1:]
    for name, body in zip(jobs[::2], jobs[1::2]):
        if not re.search(r'^    timeout-minutes: \d+$', body, re.M):
            out.append(f'{name}: timeout-minutes が無い')
        for step in re.split(r'^      - ', body, flags=re.M)[1:]:
            m = re.search(r'^(?: {8})?run: (.*(?:\n(?:          .*|\s*))*)', step, re.M)
            if not m:
                continue
            run = m.group(1)
            label = step.splitlines()[0]
            if PIPE.search(run.lstrip('|')) and not (re.search(r'^        shell: bash$', step, re.M) or 'set -o pipefail' in run):
                out.append(f'{name}: {label}: パイプがあるのに pipefail が無い')
            if 'openmodelica-keyring' in run and 'OPENMODELICA_KEY_FPRS' not in run:
                out.append(f'{name}: {label}: OpenModelica の鍵の指紋を照合していない')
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

    def test_fingerprints_are_pinned(self):
        text = CI.read_text(encoding='utf-8')
        m = re.search(r'^  OPENMODELICA_KEY_FPRS: "([0-9A-F ]+)"$', text, re.M)
        self.assertIsNotNone(m)
        self.assertEqual([len(x) for x in m.group(1).split()], [40, 40])


if __name__ == '__main__':
    unittest.main()
