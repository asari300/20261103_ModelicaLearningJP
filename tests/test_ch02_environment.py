"""02 章の数（道具・タスク・CI のジョブ・依存）を、設定ファイルから読み直して本文・演習と照合する（S083）。

mise・Python の環境・CI は動かさない。mise.toml・mise.lock・ci.yml・要求ファイルを標準ライブラリで読むだけ。
"""
import re
import subprocess
import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/examples'))

import env_inventory as inv

CHAPTER = (ROOT / 'book/chapters/02-environment.md').read_text(encoding='utf-8')
EXERCISE = (ROOT / 'book/exercises/02.md').read_text(encoding='utf-8')
TOOLS = inv.tools()
JOBS = inv.ci_jobs()
SPLIT = inv.job_split()


def ci_named_steps(job):
    """ci.yml の job の `- name:` を持つ step の `run:` 行（run の無い step は ''）。章の「N step」はこの数。"""
    after = (ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8').split('\njobs:\n', 1)[1]
    block = re.split(rf'(?m)^  {re.escape(job)}:\s*$', after, 1)[1]
    block = re.split(r'(?m)^  [a-z][a-z-]*:\s*$', block, 1)[0]
    runs = [re.search(r'(?m)^        run: (.+)$', s) for s in re.split(r'(?m)^      - name:', block)[1:]]
    return [m.group(1) if m else '' for m in runs]


def mise_run(task):
    run = tomllib.loads((ROOT / 'mise.toml').read_text(encoding='utf-8'))['tasks'][task]['run']
    return [run] if isinstance(run, str) else run


class Tools(unittest.TestCase):
    def test_nine_tools_and_the_lock_names_the_same_nine(self):
        self.assertEqual(len(TOOLS), 9)
        self.assertEqual(set(inv.lock_entries()), set(TOOLS))
        self.assertEqual(len(inv.lock_entries()), 10)  # Julia は 2 項

    def test_only_rust_is_not_a_version_number(self):
        self.assertEqual([k for k, v in TOOLS.items() if not re.match(r'\d', v)], ['rust'])
        self.assertEqual(TOOLS['rust'], 'stable')

    def test_python_is_not_a_mise_tool(self):
        self.assertNotIn('python', TOOLS)

    def test_requirement_pins(self):
        self.assertEqual(inv.requirements(), {'slides': 2, 'browser': 1, 'fmi': 19, 'marimo': 24})


class TasksAndJobs(unittest.TestCase):
    def test_thirteen_tasks_and_the_seven_ci_twins_exist(self):
        tasks = inv.tasks()
        self.assertEqual(len(tasks), 13)
        for task in inv.WITH_TASK.values():
            self.assertIn(task, tasks)
        self.assertEqual(sorted(set(tasks) - set(inv.WITH_TASK.values())), ['docs:check', 'explainers:build', 'explainers:check', 'explainers:excalidraw', 'setup', 'site:build'])

    def test_fifteen_jobs_each_in_exactly_one_group(self):
        self.assertEqual(len(JOBS), 15)
        self.assertEqual(len(set(JOBS)), 15)
        grouped = [j for group in SPLIT.values() for j in group]
        self.assertEqual(sorted(grouped), sorted(JOBS), '分けていないジョブか、ci.yml に無いジョブがある')
        self.assertEqual([len(v) for v in SPLIT.values()], [7, 1, 4, 3])

    def test_check_and_rust_test_are_only_part_of_their_ci_jobs(self):
        core, rust = ci_named_steps('core'), ci_named_steps('rust')
        # check の 3 つの検査は core の step の run と一致し、残りの 1 step は docs:check が回す
        self.assertEqual(len(core), 4)
        self.assertEqual([r for r in core if r not in mise_run('check')], ['python3 -I .claude/skills/session-docs/check_docs.py'])
        self.assertIn('python3 -I .claude/skills/session-docs/check_docs.py', mise_run('docs:check'))
        # rust:test の 3 つは rust ジョブの先頭の 3 step で、後ろの 2 step（実 FMU）は fmi:test が回す
        self.assertEqual(len(rust), 5)
        self.assertEqual(rust[:3], mise_run('rust:test'))
        self.assertIn('--ignored', rust[4])
        self.assertTrue(any('--ignored' in c for c in mise_run('fmi:test')))
        for text in (f'`core` {len(core)} step の {len(mise_run("check"))} つ', f'`rust` の {len(rust)} step のうち {len(mise_run("rust:test"))}', '実 FMU の 2 step は `fmi:test`'):
            self.assertIn(text, CHAPTER)

    def test_the_openmodelica_job_pins_1_27_2(self):
        self.assertIn('omc=1.27.2-1', (ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8'))

    def test_ci_python_is_3_12(self):
        self.assertIn('python-version: "3.12"', (ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8'))


class ChapterAndExercise(unittest.TestCase):
    def test_the_command_prints_the_counts_in_the_chapter(self):
        out = subprocess.run([sys.executable, str(ROOT / 'src/Python/examples/env_inventory.py')], capture_output=True, text=True, check=True).stdout.splitlines()
        self.assertEqual(out[0], 'tools=9 lock_names=9 lock_entries=10 tasks=13')
        self.assertEqual(out[1], 'ci_jobs=15 with_task=7 other_venv=1 own_tool=4 not_local=3')
        self.assertEqual(out[2], 'requirements=slides:2 browser:1 fmi:19 marimo:24')

    def test_the_chapter_tools_table_matches_mise_toml(self):
        rows = re.findall(r'(?m)^\| (\w+) \| ([\w.-]+) \| [^|]+ \|$', CHAPTER.split('## 数値例 2')[0])
        shown = {k: v for k, v in rows if k in TOOLS}
        self.assertEqual(shown, TOOLS)

    def test_the_chapter_job_table_matches_the_split(self):
        for group, row in zip(SPLIT.values(), ('| 対応するタスクがある |', '| 別の `.venv` で動かせる |', '| 外部の道具を別に入れる |', '| 手元に入れない |')):
            line = next(l for l in CHAPTER.splitlines() if l.startswith(row))
            for job in group:
                self.assertIn(job, line)
            self.assertTrue(line.endswith(f'| {len(group)} |'))

    def test_the_chapter_pin_table_matches(self):
        for name, n in (('scripts/requirements-slides.txt', 2), ('requirements-browser.txt', 1), ('requirements-fmi.txt', 19), ('requirements-marimo.txt', 24)):
            self.assertRegex(CHAPTER, rf'\| `{re.escape(name)}` \| {n} \|')
        self.assertIn('2・1・19・24', CHAPTER)

    def test_the_chapter_task_numbers(self):
        for text in ('9 つ', '10', '15 ジョブ', 'タスクは 13 あります', '`check`・`lang:test`・`rust:test`・`fmi:test`・`browser:test`・`marimo:check`・`site:check`', 'omc=1.27.2-1'):
            self.assertIn(text, CHAPTER)

    def test_the_chapter_keeps_the_four_result_labels_and_the_unconfirmed_notes(self):
        for text in ('「実行した」', '「合成 fixture」', '「loopback」', '「未実行」', '【未確認】'):
            self.assertIn(text, CHAPTER)

    def test_no_personal_path_in_chapter_or_exercise(self):
        for text in (CHAPTER, EXERCISE):
            self.assertNotIn('/home/', text)

    def test_exercise_answers_match(self):
        for text in ('9 個、名前は 9 個で項は 10 個（Julia が 2 項）', '`stable` と書かれているのは Rust', '7 個（core・lang・rust・fmi・browser・marimo・site）', '`tasks=13`'):
            self.assertIn(text, EXERCISE)


if __name__ == '__main__':
    unittest.main()
