"""手元の omc の結果 CSV（data/modelica-results/）と、図のモジュールの約束を見る（S112）。omc は呼ばない。"""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
sys.path.insert(0, str(ROOT / 'src/Modelica'))

import fig_modelica_results as fig
import refresh_modelica_results as refresh

DATA = ROOT / 'data/modelica-results'


class CommittedResults(unittest.TestCase):
    def test_provenance_names_the_versions_and_every_model_has_a_csv(self):
        prov = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
        self.assertEqual((prov['omc'], prov['msl']), ('OpenModelica 1.27.2', '4.1.0'))
        self.assertEqual(set(prov['models']), {m for m, _, _ in refresh.MODELS})
        for model, stop, columns in refresh.MODELS:
            with self.subTest(model):
                rows = list(csv.reader((DATA / f'{model}.csv').read_text().splitlines()))
                self.assertEqual(rows[0], list(columns))
                self.assertAlmostEqual(float(rows[-1][0]), stop)

    def test_every_compared_value_agrees_with_the_ci_record(self):
        rows = list(csv.DictReader((DATA / 'comparison.csv').read_text().splitlines()))
        self.assertEqual(len(rows), 16)
        self.assertEqual({r['result'] for r in rows}, {'agree'})

    def test_a_value_that_differs_from_ci_is_refused(self):
        self.assertTrue(fig.same_print(2.72e-6, '2.7e-6', 2))
        self.assertFalse(fig.same_print(2.8e-6, '2.7e-6', 2))
        self.assertTrue(fig.same_print(0.0, '0', 1))
        self.assertFalse(fig.same_print(1e-9, '0', 1))

    def test_no_local_path_or_name_in_the_committed_files(self):
        for path in DATA.iterdir():
            text = path.read_text(encoding='utf-8')
            self.assertNotIn('/home/', text, path.name)
            self.assertNotIn('/Users/', text, path.name)


if __name__ == '__main__':
    unittest.main()
