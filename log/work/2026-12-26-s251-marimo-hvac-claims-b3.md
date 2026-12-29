# S251 `marimo-hvac-claims-b3`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s251-marimo-hvac-claims-b3` |
| worktree | `.git-worktree/s251-marimo-hvac-claims-b3` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S251-marimo-hvac-claims-b3/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

S247 の hvac の marimo ノート 3 本（気象と空調機・地中熱と電気・熱源プラント）の地の文の主張を独立に確かめる（A）。あわせて、`Vav.solve_held_pressure` が黙って探索の端を返すこと、`one_zone_stack` が温度差 0 で `ZeroDivisionError` になること、L3-9 の「流量 0.15〜0.65」に条件（蒸発器出口 8.89 ℃）が無いことを、失敗する試験を先に書いて直す（B）。

## 決めたこと

- 主張は 89 件（気象 23・地中熱など 35・プラント 31）。S247 の試験は当てにせず、部品の関数を細かい格子で呼んだ。誤りと条件つきは、直した文の有無を守る試験を先に書き、直す前に 24 件が失敗するのを見てから、数字を足さない最小の言葉で直した。
- 負荷 0.15〜0.60 は、細かい格子（0.01 刻み・冷却水 1401 点）で 0.10〜0.65。ノートをページの 0.15〜0.65 に合わせ、0.10 は端（上がり方 0.2 %）として CSV と監査に書いた（親の判断）。
- 集熱器の太陽は夏至（`dayNo = 172`）。ページ L3-10・演習・図に同じ誤りは無い（親の指示で確認）。
- nan の条件に説明を足した。処理時間の文は数字を外した（親の判断）。
- `solve_held_pressure` は `held` と `p_node_actual` を足し、既存のキーと値は変えない。`one_zone_stack` の温度差 0 は流量 0、冷たい側は二分法で逆向きに解く（親の判断）。鏡像の暖かい側との対称を試験した。
- 既定のまま進めた判断（所有者の確認が要る）: `solve_fixed_speed` の探索の上限（276 Pa）は直さず記録だけ。地中熱の 6 時間と 1 日の原因は独立に確かめず「確かめられない」とした。

## やったこと

- `tests/test_marimo_dd_hvac_claims_b3.py`（36 件）と `tests/test_hvac_followups_s251.py`（12 件）を足し、`tests/validation_groups.json` に登録。
- ノート 3 本の地の文を直した（誤り 7・条件つき 19。一覧は `data/marimo-hvac-claims-2026-12/claims_b3.csv`、報告は `doc/audit/2026-12-26-marimo-hvac-claims-b3.md`）。
- `src/Python/hvac/tmyvav.py`・`src/Python/hvac/vent.py` の関数と、`book/deep-dive/hvac/l3-9-chiller-cooling-tower.md` の 2 文（本文 3980 → 3999 字）を直した。記録 `data/marimo-hvac-claims-2026-12/l39_tcon_reversal.csv`（380 行）と、作る `build_l39_tcon_reversal.py`。
- セッション文書（スライドと解説書）、yomiyasu の記録、索引・計画の各 1 行。

## 検証

- 実行した（手元の Python と marimo。omc は動かしていない）。
- `tests/test_hvac_followups_s251.py` 12 件: 直す前は落ちる（`held` の KeyError、`ZeroDivisionError`、`TypeError`、CSV が無い、ページに条件が無い）。直した後は通る。
- `tests/test_marimo_dd_hvac_claims_b3.py` 36 件: 直す前に 24 件が失敗（文の有無の確かめと、数値の試験のうち書き損じの直し分を含む）。直した後は通る。
- `tests.test_marimo_dd_hvac`・`test_marimo_dd_hvac_claims`・`test_marimo_prose_numbers`・上の 2 つを合わせて 196 件が通る。許可表は足していない。
- `test_hvac_tmyvav`・`test_hvac_vent`・`test_hvac_plant`・`test_hvac_bodies_h7`・`test_hvac_bodies_h9`・`test_hvac_series_consistency`・`test_deep_dive_shape` の 206 件が通る。
- `scripts/build_figures.py --check`: 62 モジュール・702 ファイル・差 0・エラー 0（ページ・図・data の数字は変わっていない）。
- `marimo check` が 3 本とも通り、3 本をスクリプトとして実行して終了コード 0。`tests.marimo_strict` 7 件が通る。
- core の全体（`scripts/validate_all.py`。1 つ目の main の取り込みの後、S250 の取り込みの前）: 2744 件・失敗 0・SKIP 0（1718 秒）。
- サイト: `npm ci` → `npm run build`（223 ページ）→ `tests/test_site_build.py` 18 件が通る。
- `check_docs.py`: リンク 2236 件中の切れ 0 件。`validate_repository.py`: エラー 0。`build_slides.py`・`build_catalog.py build` は差なし。
- 実ブラウザ（`scripts/marimo_browser_check.py`、1 本ずつ）: 気象と空調機 部品 13・地中熱と電気 部品 20・熱源プラント 部品 17、すべて変化を確かめ、不具合 0。
- S250 の取り込み後に、`test_marimo_dd_hvac_claims_b3`・`test_hvac_followups_s251`・`test_marimo_prose_numbers`・`test_marimo_dd_hvac_claims_b2` を回し直した（87 件が通る）。
- omc は動かしていない。

## 残したこと

- 親が記入: CI の run IDS251 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: `tmyvav.py` と `vent.py` の差分、ページ L3-9 の 2 文の差分を全部読んだ（`held` は探索の両端の符号で決まり、届かないときは近い側の端の速度を返す。既存の鍵は残っている。L3-9 は条件「蒸発器出口 8.89 ℃では」を足し、「この」「流量」の 2 語を詰めただけで、字数は 3999）。`data/hvac-*`・`_dd_hvac.py`・書き手の試験・許可表・`src/Modelica/` は変わっていない。ノート 3 本の差分、試験 48 件の中身、一覧 89 行は読んでいない。ワーカーは S250 を取り込んだあと core の全体を回し直していない（関連の 87 件だけ）。CI で確かめる。この時点の main は `openmodelica` ジョブが赤（言語のノートの 1.27.2 での失敗。S253 で直している途中）で、このセッションの変更とは別の原因。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。
- 次回: `Vav.solve_fixed_speed` の探索の上限（276 Pa）、地中熱の 6 時間・1 日の原因の確認（円筒熱源の実装）。
- 次回の候補（S250 が見つけた。直していない）: `src/Python/hvac/heatpump.py` の `is_frost = loss > 0.0` は、損失 0 のとき着霜の時間を 0 と数える。
