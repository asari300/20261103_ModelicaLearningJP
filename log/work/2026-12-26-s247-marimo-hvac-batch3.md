# S247 `marimo-hvac-batch3`

| | |
| --- | --- |
| 日付 | 2026-12-26 |
| ブランチ | `feature/s247-marimo-hvac-batch3` |
| worktree | `.git-worktree/s247-marimo-hvac-batch3` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S247-marimo-hvac-batch3/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

hvac の掘り下げ資料に、S241・S244 と同じ型の marimo ノートを 3 本足す（気象ファイルと空調機 L3-6・L3-7、地中熱・太陽熱・端末・電気 L3-10・L3-11、熱源プラント L3-8・L3-9）。共有の部品 `_dd_hvac.py` への追加、ページの CSV との照合、冒頭の「確かめること」と各節の結論の主張の試験、実ブラウザでの確認。ページ・関数・データの誤りは直さず、報告する。omc は動かさない。

## 決めたこと

- 部品は `_dd_hvac.py` の末尾に節 14〜16 を足し、既存の関数・定数は変えない。照合は 11 関数（`compare_tv_altitude`・`compare_tv_sweep`・`compare_rn_ground`・`compare_rn_collector`・`compare_rn_radiator`・`compare_rn_pv`・`compare_pl_check`・`compare_pl_chiller`・`compare_pl_tower`・`compare_pl_day`・`compare_pl_staging`）。
- 3 本とも `# no-mo:`。omc の列は、ページの記録（`data/hvac-*-omc/`）を読むだけ。
- 気象のノートは線形補間だけ動かす（Akima は Python に無い）。1 年（52,555 点）の再計算は 30 秒なので、試験が `reader_errors.csv` の線形の 2 行と照合する。
- VAV の動力は水力。速度の探索の上限 1.5 に張り付いた解は「圧力を保てていない」と表示する。
- 既定のまま進めた判断（所有者の確認が要る）: 1 日の電池の既定容量は 5 kWh（ページは 10 kWh で、売電が 0 になり部品が出力を動かさない）。氷槽の入口温度は氷点との差 5〜15 K。プラントの 1 日の omc の列は冷水流量が一定のものだけ。

## やったこと

- `src/marimo/_dd_hvac.py`（節 14〜16）、`src/marimo/dd_hvac_{tmyvav,renewables,plant}.py`。
- `tests/test_marimo_dd_hvac.py`: `PAGE_OF` と `CHECKED`（11 関数、687 個）に追加。主張の試験 3 つのクラス（`ClaimsTmyvav` 9 件、`ClaimsRenewables` 13 件、`ClaimsPlant` 11 件、合わせて 33 件）。
- 本数の更新（75→78、掘り下げ 39→42、空調・熱 13→16）: `README.md`・`HANDOFF.md`・`FILES.md`・`doc/reports/STATUS.md`・`doc/plan/rebuild.md`・`book/index.md`・`book/appendix/notebooks/{index,marimo}.md`・`src/marimo/README.md`・`tests/test_fix_propagation_notebooks.py`・`tests/test_marimo_prose_numbers.py`。
- `book/deep-dive/hvac/index.md`: 「動かして学ぶノート」の表に 3 行、「準備中」の 1 文を削除、188 行の文を 16 の持ち分すべてにノートがある形に。
- yomiyasu（`doc/yomiyasu/2026-12-26-S247-marimo-hvac-batch3.md`、11 か所）、スライドと解説書、作業記録、索引の行（`doc/sessions/README.md`・`doc/yomiyasu/README.md`・`doc/plan/rebuild.md`）。

## 検証

数字で書く。すべて手元で実行した（omc・FMPy・ネットワークは使っていない。`.venv` と `.venv-browser` を作るときの pip だけネットワークを使った）。

- `tests/test_marimo_dd_hvac.py` 80 件（主張の試験 33 件を含む）が通った。
- 照合した値: 11 関数で 687 個、不一致 0（気象・VAV 6+3、地中熱ほか 40+103+42+35、プラント 16+133+181+84+44）。
- ブラウザ（Chromium、`scripts/marimo_browser_check.py`、1 本ずつ・1 つのブラウザ）: 部品 13・20・17（合計 50）が動き、不具合 0。ブラウザで初めて見つかった不具合は 0 件。終わりに、自分の PID の marimo・ブラウザは残っていない。
- 主張の試験で外れた文は 18 か所（解説書の 3 節）。
