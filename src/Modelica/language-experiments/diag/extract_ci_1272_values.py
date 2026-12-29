#!/usr/bin/env python3
"""CI の omc 1.27.2 のログから、ノートが `LANG-DIAG|<モデル>|rows: …` で出した行（結果の行数・最後の時刻・誤差）だけを写す（S270）。

使い方: python3 src/Modelica/language-experiments/diag/extract_ci_1272_values.py <LANG-DIAG の行だけを集めたログ> data/language-ci-1272/values_run52487171643.csv
- 入力は、`openmodelica` ジョブのログから `LANG-DIAG|` で始まる行を集めたもの（`Error -` は `Error:` に戻す）。同じ行は 1 回だけ写す
- 出力の列は diag_run*.csv と同じ（model, line, text）。line は入力の行番号
"""
import csv
import sys

MODELS = ('BrokenAssert', 'BrokenLoop', 'ThermoNoInit', 'FnHoldExt', 'BrokenFinalRedeclare.Use', 'UnitBadOff')
UNIT_KEY = 'INCONSISTENT due to specified unit information'      # UnitBadOff の検査の段の警告（S270）
STARTS = ('rows:', 'room.T last:')          # 結果の行数と誤差の行、BrokenFinalRedeclare.Use の最後の室温の行（S270）


def main(src, dst):
    seen, rows = set(), []
    for n, line in enumerate(open(src, encoding='utf-8'), 1):
        line = line.rstrip('\n')
        parts = line.split('|', 2)
        if len(parts) == 3 and parts[0] == 'LANG-DIAG' and parts[1] in MODELS and (parts[2].startswith(STARTS) or UNIT_KEY in parts[2]) and (parts[1], parts[2]) not in seen:
            seen.add((parts[1], parts[2]))
            rows.append([parts[1], n, parts[2]])
    with open(dst, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['model', 'line', 'text'])
        w.writerows(rows)
    print(len(rows), 'rows')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
