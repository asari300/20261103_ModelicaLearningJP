#!/usr/bin/env python3
"""1.27.2 の記録と違った数字・ふるまいを、教材のどのページが引いているかを探して impact.csv に書く（S196）。

使い方（リポジトリ直下）: python3 src/Modelica/omc-version-drift/find_impact.py data/omc-version-drift-2026-12/impact.csv
- book/ と src/marimo/ の .md・.py の 1 行ごとに、FAMILIES の「全部の正規表現が合う」行を拾う。match は最後の正規表現が合った文字列
- 書き込むのは出力の CSV だけ（ページは読むだけ）。試験は CSV の各行を、そのファイルのその行に match があるかで確かめる
- 拾うのは「1.27.2 の数字・ふるまいを書いた行」で、ページを直すかどうかは所有者の判断
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CVODE_NUM = r'(?<![\d.])(581|607|9419|9677|6760|7272|1552|3075|5\.523e-07|2\.37e-05|0\.00011|0\.04011|8\.957e-07)(?![\d.])'
# (家族, 変わった記録, [全部合う正規表現...])。最後の正規表現が match
FAMILIES = (
    ('default-solver', 'modelica-results/*.csv, solver-om/methods.csv', [r'(既定は dassl|dassl（既定）|既定の `dassl`|既定（dassl|既定を dassl|既定を `dassl`|ソルバ dassl)']),
    ('ci-record-values', 'modelica-results/comparison.csv', [r'(2\.72e-6|3\.58e-4|1\.19e-5|3\.99e-4)']),
    ('roomcontrol-0.0122', 'modelica-results/RoomControl.csv, solver-om/methods.csv', [r'(?<![\d.])(0\.0122)(?![\d])']),
    ('checkmodel-message', 'modelica-results/counts.csv (件数は同じ。印字の形が違う)', [r'(has N equation\(s\) and|has \d+ equation\(s\) and)']),
    ('cvode-numbers', 'solver-om/methods.csv, flags.csv, tolerance.csv', [r'(?i)cvode', CVODE_NUM]),
    ('cvode-flag-swap', 'solver-om/flags.csv', [r'(CV_ADAMS|CV_BDF)', r'(で選ばれた方法が BDF|LOG_SOLVER が印字した方法は CV_|で Adams-Moulton)']),
    ('rungekutta-fixed', 'solver-om/methods.csv, intervals.csv', [r'rungekutta', r'(?<![\d.])(2500|98237|491185|3\.091e-11|687231|25000)(?![\d.])']),
    ('euler-step-count', 'open-causes-2026-12/euler_steps.csv, solver-om/methods.csv', [r'(?<![\d.])(41595|99212|686671|37073|687231)(?![\d.])']),
    ('removed-solver-options', 'solver-om/methods.csv', [r'(symSolver|qss)', r'(deprecated|非推奨|将来の版で削除|開発中)']),
    ('auto-not-accepted', 'solver-om/methods.csv', [r'`auto`', r'(受け付け|unrecognized)']),
    ('gbode-method-numbers', 'unknowns-2026-12/gbode_methods.csv', [r'(?<![\d.])(3031|6644|1\.409e-07|5\.829e-09|4\.032e-09|1\.43e-08|2\.145e-06|3\.621e-06|7\.375e-07)(?![\d.])']),
    ('chain-radauIIA2-cvode', 'solver-extra-b/omc_stiff.csv', [r'(radauIIA2)', r'(286|793)']),
    ('objective-equals', 'optimization-om/opt_runs.csv', [r'(objective=)', r'(0\.0000|1\.27\.2|効かず|入っていない|入って)']),
    ('sens-csv-columns', 'optimization-om/sens_traps.csv', [r'(?i)csv', r'(?i)(sensitivit|感度)', r'(列|columns)']),
    ('fmi3-export-refused', 'optimization-extra-b/omc_fmi3_export.csv, solver-fmu-types/omc_export.csv', [r'(Unknown FMU version|FMI 3\.0 を書き出せ|FMI 3\.0 を拒|FMI 3\.0 の拒否)']),
    ('fmu-variability-fixed', 'optimization-extra-b/omc_tunable_probe.csv', [r'(variability|`fixed`|全部 `fixed`)', r'(どれも `fixed`|全部 `fixed`|すべて `fixed`|fixed でした)']),
    ('fmu-state-flags-false', 'solver-om/fmu_description.csv, solver-fmu-types/me_description.csv', [r'(canGetAndSetFMUstate|canSerializeFMUstate)', r'(false|既定 false)']),
    ('fmu-bundled-sources', 'solver-om/fmu_description.csv', [r'(`SourceFiles`|sundials_config\.h|libsundials_cvode\.so\.5\.4\.0|5\.4\.0)']),
    ('sundials-version', 'unknowns-2026-12/omc_libs.csv', [r'(共有ライブラリの版|SUNDIALS 5\.4\.0|omc_libs\.csv)']),
)


def main(out):
    rows = []
    for base in ('book', 'src/marimo'):
        for p in sorted((ROOT / base).rglob('*')):
            if p.suffix not in ('.md', '.py') or not p.is_file():
                continue
            lines = p.read_text(encoding='utf-8').splitlines()
            for i, line in enumerate(lines, 1):
                for fam, record, pats in FAMILIES:
                    ms = [re.search(r, line) for r in pats]
                    if all(ms):
                        rows.append((fam, record, str(p.relative_to(ROOT)), i, ms[-1].group(1)))
    with open(out, 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('family', 'record', 'path', 'line', 'match'))
        w.writerows(rows)
    counts = {}
    for r in rows:
        counts[r[0]] = counts.get(r[0], 0) + 1
    print(counts)


if __name__ == '__main__':
    main(sys.argv[1])
