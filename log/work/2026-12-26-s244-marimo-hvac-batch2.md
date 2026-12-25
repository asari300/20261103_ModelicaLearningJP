# S244 `marimo-hvac-batch2`

| | |
| --- | --- |
| 日付 | 2026-12-26 |
| ブランチ | `feature/s244-marimo-hvac-batch2` |
| worktree | `.git-worktree/s244-marimo-hvac-batch2` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S244-marimo-hvac-batch2/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

hvac の掘り下げ資料に、S241 と同じ型の marimo ノートを 6 本足す（ヒートポンプ、配管網と弁、公称値、蓄熱槽、熱負荷、温熱快適）。共有の部品 `_dd_hvac.py` への追加、ページの CSV との照合、冒頭の「確かめること」と各節の結論の主張の試験、実ブラウザでの確認。ページ・関数・データの誤りは直さず、報告する。omc は動かさない。

## 決めたこと

- 部品は `_dd_hvac.py` の末尾に節 8〜13 を足し、既存の関数・定数は変えない。照合は 14 関数（`compare_hp_cycle`・`compare_hp_day_and_part`・`compare_hp_season`・`compare_nw_throttle`・`compare_nw_valve`・`compare_nw_hardy`・`compare_nm_scale`・`compare_nm_newton_and_record`・`compare_st_chain`・`compare_st_euler`・`compare_ld_day`・`compare_ld_sizing`・`compare_cf_person`・`compare_cf_weight_and_heat`）。
- 6 本とも `# no-mo:`。公称値の属性の実験は、ページが手元の omc で作った記録（`data/hvac-nominal-omc/`）を読むだけ。冷媒の状態は R134a の表（`data/hvac-refcycle-omc/`）を補間する。
- 文を先に書いて関数の値で確かめる順に直した。外れた 8 か所の一覧は解説書の 3 節。
- PMV・PPD は置かない（有料の規格を読んでいない。`comfort.py` に式が無い）。
- 既定のまま進めた判断（所有者の確認が要る）: 熱負荷のノートで窓の面積を動かさない。蓄熱槽の陽 Euler の層の数は 1000 まで。照合から外した長い積分と 1 年の CSV。

## やったこと

- `src/marimo/_dd_hvac.py`（節 8〜13）、`src/marimo/dd_hvac_{heatpump,network,nominal,storage,loads,comfort}.py`。
- `tests/test_marimo_dd_hvac.py`: `PAGE_OF` と `CHECKED`（14 関数、1377 個）に追加。主張の試験 3 つのクラス（33 件）。
- 本数の更新（69→75、掘り下げ 33→39、空調・熱 7→13）: `README.md`・`HANDOFF.md`・`FILES.md`・`doc/reports/STATUS.md`・`doc/plan/rebuild.md`・`book/index.md`・`book/appendix/notebooks/{index,marimo}.md`・`src/marimo/README.md`・`tests/test_entry_docs_counts.py`・`tests/test_fix_propagation_notebooks.py`・`tests/test_marimo_prose_numbers.py`。
- `book/deep-dive/hvac/index.md`: 「動かして学ぶノート」の表に 6 行、下の 1 文を「気象ファイルと空調機、熱源プラント、地中熱・太陽熱・端末・電気の持ち分のノートは準備中です。」に。
- yomiyasu（`doc/yomiyasu/2026-12-26-S244-marimo-hvac-batch2.md`、1 か所）、スライドと解説書、作業記録、索引の行（`doc/sessions/README.md`・`doc/yomiyasu/README.md`・`doc/plan/rebuild.md`）。

## 検証

数字で書く。すべて手元で実行した（omc・FMPy・ネットワークは使っていない）。

- `tests/test_marimo_dd_hvac.py` 47 件（主張の試験 33 件を含む）が通った。`tests/test_marimo_prose_numbers.py`・`tests/test_entry_docs_counts.py`・`tests/test_deep_dive_shape.py`・`tests/test_fix_propagation_notebooks.py`・`tests/test_omc_version_drift.py`・`tests/test_hvac_series_consistency.py` ほかを合わせて 108 件が通った（`main` を取り込んだあと）。
- 照合した値: 14 関数で 1377 個、不一致 0（ヒートポンプ 109+76+84、配管網と弁 102+100+337、公称値 32+94、蓄熱槽 52+42、熱負荷 159+43、温熱快適 75+72）。
- `marimo check`（`dd_hvac_*.py` 13 本）終了コード 0。6 本のスクリプトとしての実行は例外なし。
- core の全体（`scripts/validate_all.py`、`main`（S243）を取り込んだ木）: PASS 2526、FAIL 0、SKIP 0（1050 秒）。
- ブラウザ（Chromium、`scripts/marimo_browser_check.py`、1 本ずつ・1 つのブラウザ）: 部品 13・10・8・10・16・12（合計 69）が動き、不具合 0。ブラウザで初めて見つかった不具合は 0 件。終わりに、自分の PID の marimo・ブラウザは残っていない。
- 主張の試験で外れた文は 8 か所（試験を書く前の確かめで 6、書いた試験が落ちて 2）。
- `check_docs.py`: 文書 996 件・相対リンク 2171 件・切れ 0 件、スライド（S244 を含む）OK。`validate_repository.py`: 0 validation error(s)。`build_figures.py --check`: 62 モジュール・702 ファイル・差 0・エラー 0。
- サイトの検査（`book/deep-dive/hvac/index.md` と付録を変えたため）: `npm ci`・`npm run build`（220 ページ）・`tests/test_site_build.py` 16 件が通った（ASTRO_TELEMETRY_DISABLED=1）。
- ステージした差分の漏洩検査: コミットごとに `git diff --cached | grep -n '/home/'` が 0 件。作者のメールは noreply だけ。
- セッション記録の `--check`: 親が行う
- CI の run ID: S244 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-26、統合の前）: 6 本の冒頭の「確かめること」を読み、ページの今の本文と突き合わせた（蓄熱槽の「数値拡散は N に反比例し、N が 1000 でもまだ水の温度拡散率より大きい」は S236 の直しのとおり。公称値の「正則化が無いと 1 つも収束しない」は L2-7 の往復の説明のとおり）。`_dd_hvac.py` は足しただけで、既存の行は 1 行も消えていない。`book/deep-dive/hvac/index.md` の 188 行の「書いた 7 つの持ち分」を「書いた 13 の持ち分」に直した（ワーカーの持ち分の外で、報告に在った点）。直したあと、関連の試験 87 件が通った。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。主張の試験の中身（33 件）は読んでいない。

## 残したこと

- ノートにしていない持ち分: 気象ファイルと空調機（L3-6・L3-7）、地中熱・太陽熱・端末・電気（L3-10・L3-11）、熱源プラント（L3-8・L3-9）。
- PMV・PPD は扱わない（規格を読むまで）。
- `book/deep-dive/hvac/index.md` の「書いた 7 つの持ち分の分だけ下の表にあります」の文は、ノートが 13 本になったあとの数に合わない（この持ち分の外で、直していない）。
- `README.md` の「約 50 分」は、1 本 1〜2 分の見積りで、39 本通しでは測っていない。
- 手元の omc は動かしていない（`.mo` の節は 6 本とも `# no-mo:`）。
- 作業中に標準入力から Python を渡す形のコマンドを 1 回誤って出した（入力が空で待ったまま。自分のタスクとして止め、Python は実行されていない）。
