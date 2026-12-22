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


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid in sorted(CHECKS, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]):
            try:
                print(pid, [float(f'{v:.5g}') for v in CHECKS[pid]()])
            except Exception as e:  # noqa: BLE001
                print(pid, 'ERROR', repr(e))
    else:
        unittest.main()
