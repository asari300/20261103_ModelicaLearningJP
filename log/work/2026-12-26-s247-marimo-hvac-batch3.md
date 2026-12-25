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
- `tests/test_marimo_prose_numbers.py`・`tests/test_entry_docs_counts.py`・`tests/test_deep_dive_shape.py`・`tests/test_fix_propagation_notebooks.py`・`tests/test_omc_version_drift.py`・`tests/test_hvac_series_consistency.py` ほか 86 件が通った（`main`（S248）を取り込んだあと）。
- `marimo check`（`ch*.py`・`dd_*.py` 78 本）終了コード 0。78 本すべてがスクリプトとして実行できた（例外なし）。`tests.marimo_strict` 7 件が通った。
- core の全体（`scripts/validate_all.py`）: 取り込み前の木で PASS 2621、FAIL 0、SKIP 0（1340 秒）。`main`（S248）を取り込んだあとの木で PASS 2629、FAIL 0、SKIP 0（1283 秒）。
- `check_docs.py`: 文書 1014 件・相対リンク 2211 件・切れ 0 件、スライド（S247 を含む）OK。`validate_repository.py`: 0 validation error(s)。`build_slides.py` と `build_catalog.py build` は、実行しても差が出なかった。
- サイトの検査（`book/deep-dive/hvac/index.md` と付録を変えたため）: `npm ci`・`npm run build`（221 ページ。取り込み前は 220）・`tests/test_site_build.py` 18 件が通った（ASTRO_TELEMETRY_DISABLED=1）。
- ステージした差分の漏洩検査: コミットごとに `git diff --cached | grep -n '/home/'` が 0 件。作者のメールは noreply だけ。
- 作業中に標準入力から Python を渡す形のコマンドは出していない。権限で拒否された呼び出しは 0 回。
- セッション記録の `--check`: 親が行う
- CI の run ID: S247 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-26、統合の前）: 3 本の冒頭の「確かめること」を読み、ページの今の本文と突き合わせた（プラント: 全電力は設定 18 → 30 ℃ で減り 32 ℃ で増える、ファン信号 0.5 の動力は 3 乗より小さい（943 と 1000 W）、固定アプローチは低い湿球で低く高い湿球で高い（9.7 と 20.2 ℃、30.7 と 28.8 ℃）。再エネ: 東向きと西向きの日射量は同じ、SOC は 0〜1 に打ち切らない。食い違いは無し）。`_dd_hvac.py` は足しただけで、既存の行は 1 行も消えていない。hvac のページ・関数・データは変わっていない。ワーカーが見つけた 2 点（`tmyvav.py` の `solve_held_pressure` が探索の上限 1.5 を黙って返す、L3-9 の「流量 0.15〜0.65 で逆」は冷水の出口 8.89 ℃ の条件つき）は、このセッションでは直していない。次のセッションで、失敗する試験で再現してから直す。主張の試験 33 件の中身は読んでいない。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 残したこと

- ページ・関数に見つけた点（直していない）: `src/Python/hvac/tmyvav.py:358` の `solve_held_pressure` は速度の探索を 0.2〜1.5 に固定し、必要な速度が 1.5 を超えると上限の値を黙って返す（保つ圧力が 240 Pa 以上で起きる）。`book/deep-dive/hvac/l3-9-chiller-cooling-tower.md:45`・`:112` の「冷却水が冷たいほど COP が良いは流量 0.15〜0.65 で逆」は冷水の出口 8.89 ℃ の範囲で、7.22 ℃では流量 0.10〜0.60、12.78 ℃では 0.15〜0.30 と 0.85〜1.0 でも逆になる。条件を足す候補。
- ノートにしていないもの: `ReaderTMY3` の Akima 補間の 2 行、VAV の電力、`pi_run` と部屋の温度（L3-7 の PI 制御と再熱）、地中熱の有限線熱源・円筒熱源、ファンコイル、氷槽の運転の組み合わせ。
- ノートの VAV の動力は水力で、ページの電力と別の量。
- 判断待ち: 1 日の電池の既定容量 5 kWh（ページ 10 kWh）、氷槽の入口温度の範囲（氷点との差 5〜15 K）、プラントの 1 日の omc の列は冷水一定のみ。
- 手元の omc は動かしていない（`.mo` の節は 3 本とも `# no-mo:`）。
