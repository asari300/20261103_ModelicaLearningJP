"""S212: 本文の直しが演習の問い・ヒント・解答・解説に写っているかの監査の守り。標準ライブラリだけ、通信しない、omc を呼ばない。

2026-12-23・24 の本文の直し（章 160 件、掘り下げ資料の監査から約 30 件）のうち、演習（book/exercises/NN.md、
book/deep-dive/{solvers,optimization}/exercises/l1〜l3.md）に直す前の言い方・理由・条件の欠けが残っていた 13 件を、
文字列で見る。どの項目も「直す前の言い方が無いこと」と「本文の今の条件を表す語があること」の 2 つを見る。
数字は既存の試験（test_chapter_exercises_*・test_solver_exercises*・test_optimization_exercises）が再計算で守っており、
ここで見るのは、数字の根拠になる理由と条件の語である。

演習の写し（直す前は落ちる）:
- 13: 壁の蓄熱だけで時定数は最大 3 つと答えていた。13 章は空気の容量を足すと状態 4・時定数は最大 4
- 25: 陽 Euler の限界 2/lam は Jacobi 型だけ（25 章）。演習 3 は Jacobi 型を書いていなかった
- 26: 累積のずれは「最大」9.7e-6（26 章）。演習は「累積のずれは 9.7e-6」
- 28: 半幅 0.015 K と 0.090 K は実効の半幅の上限で、実測は外気 5 ℃で半分（28 章）
- 36: 終点が 0.098 K 低い原因は条件つき積分が出力を 99.02 W で止めたこと（36 章）。演習は症状だけ
- solvers L1-9-1: 初期条件が多くても食い違わなければ実行できるのは 1.28.0-dev の確認で、1.27.2 は未確認
- solvers L1-2-2: 並列コンデンサの index は L2-6 が 2 と書くようになり、「本文は決めていない」が古い
- solvers L1-11-3: 0.5 次は雑音が状態に比例する例の話（加法雑音なら 1 次）
- solvers L3-6-2: CVode が許容誤差で下がった記録は、指定なしと 1e-08 の 2 点だけ
- solvers L3-10-3: 演算の数にヤコビアンの成分の計算を数えていない
- optimization L1-5-1: 最急降下は 300 反復で G が解と逆向きに動いただけ（「ほとんど動かない」ではない）
- optimization L2-3-2: 連続の随伴のずれは、漸化式に右端・勾配に左端を使う形での 1 乗。節点の組で差は 0 にもなる
- optimization L3-2-2: 方向微分が fmi2Error なのは「関数が未実装」で、ヤコビアンが無いことは原因と言えない
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / 'book/exercises'
SOL = ROOT / 'book/deep-dive/solvers/exercises'
OPT = ROOT / 'book/deep-dive/optimization/exercises'

# (名前, ファイル, 直す前の言い方（無いこと）の列, 本文の今の条件を表す言い方（あること）の列)
CASES = [
    ('13', EX / '13-aixlib.md',
     ['時定数は最大 3 つ', '状態 3 と、空気の容量の【未確認】'],
     ['空気の容量を足すと 4 つで、時定数は最大 4 つ', '空気を足すと 4']),
    ('25', EX / '25-cosimulation.md',
     ['部分が刻みごとに陽 Euler を 1 回だけ使うとする。lam と'],
     ['Jacobi 型で、部分が刻みごとに陽 Euler を 1 回だけ使うとする', '3. Jacobi 型で `lam = ']),
    ('26', EX / '26-openfoam.md',
     ['累積のずれは 9.7e-6（相対）だった'],
     ['累積のずれは最大 9.7e-6（相対）だった']),
    ('28', EX / '28-controls.md',
     ['1. 半幅は 0.015 K と 0.090 K。'],
     ['1. 実効の半幅の上限は 0.015 K と 0.090 K', '外気 5 °C の実測は上限の半分']),
    ('36', EX / '36-integrated-hvac.md',
     ['達していないため（この出力で損失と釣り合う）'],
     ['条件つき積分が', '積分を止め']),
    ('solvers L1-9-1', SOL / 'l1.md',
     ['食い違わなければ警告のうえで実行できる。'],
     ['食い違わなければ警告のうえで実行できる（1.28.0-dev で確認。1.27.2 は未確認）']),
    ('solvers L1-2-2', SOL / 'l1.md',
     ['本文はこの例の index を決めていないので、ここで定義から数えた'],
     ['L2-6 が同じ例を index 2 と書く']),
    ('solvers L1-11-3', SOL / 'l1.md',
     ['傾きは 0.5 に近く、どちらの種でも 0.5 次。'],
     ['雑音が状態に比例する（乗法雑音）この例では、傾きは 0.5 に近く', '加法雑音なら 1 次']),
    ('solvers L3-6-2', SOL / 'l3.md',
     ['CVode は `relative_tolerance`。CVode は根を探すので'],
     ['CVode は根を探すので', '記録は指定なしと 1e-08 の 2 点だけ']),
    ('solvers L3-10-3', SOL / 'l3.md',
     ['1 演算は 11.84 マイクロ秒以下。'],
     ['ヤコビアンの成分の計算は演算に数えていない']),
    ('optimization L1-5-1', OPT / 'l1.md',
     ['300 反復では、ほとんど動かない'],
     ['300 反復では収束せず、`G` は解と逆向きに動くだけ']),
    ('optimization L2-3-2', OPT / 'l2.md',
     ['連続の随伴は、`J` の勾配から 1 乗のずれが残り、最適化器に渡すと勾配と `J` が食い違う'],
     ['右端の `T_{k+1}` と左端の `λ_k` を使う形では', '漸化式に `T_k`、勾配に `λ_{k+1}` を使うと、離散の随伴と同じ式で差は 0']),
    ('optimization L3-2-2', OPT / 'l3.md',
     ['書き出した FMU にヤコビアンが無いことが原因として読める'],
     ['方向微分の関数が未実装だったことまでで、ヤコビアンが無いことが原因とは言えない']),
]


class FixPropagationExercises(unittest.TestCase):
    def test_old_wording_is_gone_and_condition_word_is_present(self):
        for name, path, absent, present in CASES:
            body = path.read_text(encoding='utf-8')
            for s in absent:
                with self.subTest(item=name, absent=s):
                    self.assertNotIn(s, body)
            for s in present:
                with self.subTest(item=name, present=s):
                    self.assertIn(s, body)

    def test_cases_cover_thirteen_findings(self):
        self.assertEqual(len(CASES), 13)
        self.assertEqual(len({c[0] for c in CASES}), 13)


if __name__ == '__main__':
    unittest.main()
