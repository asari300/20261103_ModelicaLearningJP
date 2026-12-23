"""最適化・スイープ・同定の掘り下げ資料 L1・L2 の「確かめる問い」（book/deep-dive/optimization/exercises/l1.md・l2.md、S174）の形と、解答の数字の検査。標準ライブラリだけ、通信しない。

仕組みは S173 の test_solver_exercises.py と同じ（数字を拾う部分は import して使う）。解答の数字は、(a) data/optimization* の CSV の値、
(b) src/Python/optimization/ の関数を既定以外の引数で呼んだ結果、(c) 手計算の式の値、のどれかで、tests/opt_ex_l1.py・opt_ex_l2.py の CHECKS が計算し直す。
解答に書いた数字と有効数字の桁まで合わせ、逆向きも見る。問題文に書いて与えた数字は、解答で繰り返してよい。
`python3 tests/test_optimization_exercises.py --dump` は、各問いの値を表示する（解答を書くときに使う）。
"""
import importlib
import re
import sys
import unittest

from opt_ex_common import ROOT, matches, parse, significant, tokens
import opt_ex_l1
import opt_ex_l2
import opt_ex_l3

EXDIR = ROOT / 'book/deep-dive/optimization/exercises'
KINDS = {'手計算', '実行', '解釈', '誤り', '段'}
PAGES = {'l1': [f'L1-{n}' for n in range(1, 16)], 'l2': [f'L2-{n}' for n in range(1, 14)]}
CHECKS = {**opt_ex_l1.CHECKS, **opt_ex_l2.CHECKS}
FACTS = {**opt_ex_l1.FACTS, **opt_ex_l2.FACTS}


def load():
    return {name: parse(EXDIR / f'{name}.md') for name in ('l1', 'l2')}


class OptimizationExercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load()

    def test_shape_and_counts(self):
        total, per_kind = 0, {k: 0 for k in KINDS}
        for name, (text, problems, ans) in self.data.items():
            self.assertTrue(text.startswith(f'# 確かめる問い {name.upper()}（最適化・スイープ・同定の掘り下げ資料）'), name)
            self.assertEqual(set(problems), set(ans), f'{name}: 問いと答えの ID が合わない')
            stage = 0
            for pid, (kinds, body) in problems.items():
                ks = set(kinds.split('・'))
                self.assertTrue(ks <= KINDS and ks, f'{pid}: 種類 {kinds}')
                per_kind.update({k: per_kind[k] + 1 for k in ks})
                stage += '段' in ks
                self.assertGreater(len(body.strip()), 40, pid)
                total += 1
            self.assertTrue(2 <= stage <= 6, f'{name}: 段の問いが {stage} 個')
            for page in PAGES[name]:
                n = sum(1 for p in problems if p.startswith(page + '-'))
                self.assertTrue(2 <= n <= 3, f'{page}: 問いが {n} 個')
            self.assertEqual(list(problems), sorted(problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]), '問いが ID の順でない')
        self.assertTrue(60 <= total <= 75, total)
        self.assertTrue(all(per_kind[k] >= 6 for k in KINDS), per_kind)

    def test_answer_numbers_are_recomputed(self):
        verified = 0
        for name, (text, problems, ans) in self.data.items():
            for pid, (kinds, body) in problems.items():
                given = {t.lstrip('-') for t in tokens(body)}
                got = [t for t in tokens(ans[pid]) if significant(t) and t.lstrip('-') not in given]
                values = CHECKS[pid]() if pid in CHECKS else []
                for t in got:
                    self.assertTrue(any(matches(t, v) for v in values), f'{pid}: 解答の数字 {t} に対応する計算が無い（CHECKS に足すか、問題文に書いて与える）')
                for v in values:
                    self.assertTrue(any(matches(t, v) for t in tokens(ans[pid])), f'{pid}: 計算した値 {v!r} が解答に書かれていない')
                verified += len(set(got))
                if pid in FACTS:
                    self.assertTrue(FACTS[pid](), pid)
        self.assertGreater(verified, 150)

    def test_every_check_has_a_problem(self):
        ids = {p for _, (_, problems, _) in self.data.items() for p in problems}
        self.assertTrue(set(CHECKS) <= ids and set(FACTS) <= ids, sorted((set(CHECKS) | set(FACTS)) - ids))

    def test_run_problems_call_functions_that_exist(self):
        """実行の問いが示す module.function( が、実在の関数であること（記憶で関数名を書かない）。"""
        for _, (text, problems, ans) in self.data.items():
            self.assertIn('数値の出どころ', text)
            for pid, (kinds, body) in problems.items():
                if '実行' not in kinds.split('・'):
                    continue
                calls = re.findall(r'\b([a-z_][a-z0-9_]*)\.([a-z_][a-z0-9_]*)\(', body)
                self.assertTrue(calls, f'{pid}: 実行の問いに関数の呼び方が無い')
                for mod, fn in calls:
                    if mod in {'math', 'random', 'rng'}:
                        continue
                    self.assertTrue(hasattr(importlib.import_module(mod), fn), f'{pid}: {mod}.{fn} が無い')

    def test_listed_page_links_exist(self):
        for _, (text, _, _) in self.data.items():
            for target in re.findall(r'\]\((\.\./l[123]-[^)#]+\.md)', text):
                self.assertTrue((EXDIR / target).resolve().is_file(), target)

    def test_entry_lists_both_files_with_counts(self):
        index = (ROOT / 'book/deep-dive/optimization/index.md').read_text(encoding='utf-8')
        self.assertIn('確かめる問い', index)
        for name, (text, problems, ans) in self.data.items():
            row = re.search(rf'\[(?:[^\]]*)\]\(exercises/{name}\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
            self.assertTrue(row, f'入口に {name}.md の行が無い')
            self.assertEqual(int(row.group(1)), len(problems), name)


L3_KINDS = {'手計算', '実行', '解釈', '選ぶ', '誤り', '段'}
L3_PAGES = [f'L3-{n}' for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 15)]


class OptimizationExercisesL3(unittest.TestCase):
    maxDiff = None

    """L3（S180）。L1・L2 と同じ照合の関数（tokens・matches・parse）を使い、L1・L2 の検査は変えない。omc・外部のライブラリは呼ばない。"""

    @classmethod
    def setUpClass(cls):
        cls.text, cls.problems, cls.answers = parse(EXDIR / 'l3.md')

    def test_shape_and_counts(self):
        self.assertTrue(self.text.startswith('# 確かめる問い L3（最適化・スイープ・同定の掘り下げ資料）'))
        self.assertEqual(set(self.problems), set(self.answers), '問いと答えの ID が合わない')
        per_kind = {k: 0 for k in L3_KINDS}
        for pid, (kinds, body) in self.problems.items():
            ks = set(kinds.split('・'))
            self.assertTrue(ks and ks <= L3_KINDS, f'{pid}: 種類 {kinds}')
            for k in ks:
                per_kind[k] += 1
            self.assertGreater(len(body.strip()), 40, pid)
        for page in L3_PAGES:
            ids = [p for p in self.problems if p.startswith(page + '-')]
            self.assertTrue(2 <= len(ids) <= 3, f'{page}: 問いが {len(ids)} 個')
            self.assertTrue(any('段' in self.problems[p][0].split('・') for p in ids), f'{page}: 「段」の問いが無い')
        self.assertEqual(list(self.problems), sorted(self.problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]), '問いが ID の順でない')
        self.assertTrue(26 <= len(self.problems) <= 34, len(self.problems))
        self.assertTrue(all(per_kind[k] >= 4 for k in L3_KINDS), per_kind)
        self.assertEqual(len(re.findall(r'^### 問 L3-', self.text, re.M)), len(self.problems))
        # 表記: このリポジトリのページ・用語集は「版」（S182。推敲で「バージョン」に替わっていた）
        self.assertNotIn('バージョン', self.text)

    def test_answer_numbers_are_recomputed(self):
        bad, verified = [], 0
        for pid, (kinds, body) in self.problems.items():
            given = {t.lstrip('-') for t in tokens(body)}
            ans = self.answers[pid]
            got = [t for t in tokens(ans) if significant(t) and t.lstrip('-') not in given]
            try:
                values = opt_ex_l3.CHECKS[pid]() if pid in opt_ex_l3.CHECKS else []
            except Exception as e:  # noqa: BLE001
                bad.append(f'{pid}: CHECKS が落ちた {e!r}')
                continue
            for t in got:
                if not any(matches(t, v) for v in values):
                    bad.append(f'{pid}: 解答の数字 {t} に対応する計算が無い（CHECKS に足すか、問題文に書いて与える）')
            for v in values:
                if not any(matches(t, v) for t in tokens(ans)):
                    bad.append(f'{pid}: 計算した値 {v!r} が解答に書かれていない')
            verified += len(set(got))
            if pid in opt_ex_l3.FACTS and not opt_ex_l3.FACTS[pid]():
                bad.append(f'{pid}: FACT が成り立たない')
        self.assertEqual('\n'.join(bad), '')
        self.assertGreater(verified, 100)

    def test_every_check_has_a_problem(self):
        ids = set(self.problems)
        self.assertTrue(set(opt_ex_l3.CHECKS) <= ids and set(opt_ex_l3.FACTS) <= ids, sorted((set(opt_ex_l3.CHECKS) | set(opt_ex_l3.FACTS)) - ids))

    def test_run_problems_name_the_call_and_optional_ones_say_so(self):
        self.assertIn('数値の出どころ', self.text)
        for pid, (kinds, body) in self.problems.items():
            if '実行' in kinds.split('・'):
                calls = re.findall(r'\b([a-z_][a-z0-9_]*)\.([a-z_][a-z0-9_]*)\(', body)
                self.assertTrue(calls, f'{pid}: 実行の問いに関数の呼び方が無い')
                for mod, fn in calls:
                    if mod not in {'math', 'random', 'rng'}:
                        self.assertTrue(hasattr(importlib.import_module(mod), fn), f'{pid}: {mod}.{fn} が無い')
            if re.search(r'omc 1\.27\.2|FMPy 0\.3\.26|SALib 1\.6\.0', body) and '（任意）' in body:
                self.assertNotIn('実行', kinds.split('・'), f'{pid}: ツールが要る問いを必須の実行にしない')

    def test_listed_page_links_exist(self):
        for target in re.findall(r'\]\((\.\./l[123]-[^)#]+\.md)', self.text):
            self.assertTrue((EXDIR / target).resolve().is_file(), target)

    def test_entry_lists_the_file_with_the_count(self):
        index = (ROOT / 'book/deep-dive/optimization/index.md').read_text(encoding='utf-8')
        row = re.search(r'\[(?:[^\]]*)\]\(exercises/l3\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
        self.assertTrue(row, '入口に l3.md の行が無い')
        self.assertEqual(int(row.group(1)), len(self.problems))


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid in sorted({**CHECKS, **opt_ex_l3.CHECKS}, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]):
            try:
                print(pid, [float(f'{v:.5g}') for v in {**CHECKS, **opt_ex_l3.CHECKS}[pid]()])
            except Exception as e:  # noqa: BLE001
                print(pid, 'ERROR', repr(e))
    else:
        unittest.main()
