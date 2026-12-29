"""Modelica 言語と道具の掘り下げ資料 analysis の L3-6（回帰試験の仕組み、S287）の試験。標準ライブラリだけ、通信しない、omc を呼ばない。

- 小さい直し B-1: L1-5 の「`Error:` が出ると結果は出ません」の言い切りが、監査の記録の反例（InitFew に initial equation TA = 3 を足した形。
  `Error:` が出て結果も出る）と食い違わないこと
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import test_deep_dive_shape as S  # noqa: E402

PAGES = ROOT / 'book/deep-dive/language'
L15 = (PAGES / 'l1-5-read-diagnostics.md').read_text(encoding='utf-8')
PROBES = ROOT / 'data/language-diag-init-audit-2026-12/omc_probes.json'


class L15ErrorSentence(unittest.TestCase):
    """S278 の監査が見つけた反例（omc_probes.json の count/few_twice_on_TA）と、L1-5 の言い切りを照合する。"""

    def test_the_audit_record_has_an_error_that_still_gives_a_result(self):
        d = json.loads(PROBES.read_text(encoding='utf-8'))
        case = d['groups']['count']['few_twice_on_TA']
        self.assertIs(case['has_result'], True)
        self.assertTrue(case['diag'].startswith('Error: Initialization problem is structural singular'))
        self.assertEqual(case['rows'], 102)
        self.assertEqual(d['omc'], 'v1.28.0-dev.beta.2+cmake')       # 反例は手元の版の観察で、1.27.2 では未確認

    def test_the_sentence_does_not_say_every_error_stops_the_result(self):
        line = next(l for l in L15.splitlines() if l.startswith('omc の診断は'))
        sentence = next(s for s in line.split('。') if '結果は出ません' in s)
        self.assertIn('を除', sentence)                                # 「…を除いて」の形で、反例の種類を名指しする
        self.assertIn('初期条件', sentence)
        self.assertIn('実行の途中の例外は下', sentence)                 # もとの断り書きは残す

    def test_the_page_still_fits_and_the_old_claims_stay(self):
        self.assertLessEqual(S.prose_chars(L15), 4000)
        self.assertIn('`Warning:` だけなら結果は出ます（`Grow3` は `Error:` も並びます）', L15)


if __name__ == '__main__':
    unittest.main()
