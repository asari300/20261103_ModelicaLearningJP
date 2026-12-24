# S204 `optimization-l2-bodies-audit`

| | |
| --- | --- |
| 日付 | 2026-12-24 |
| ブランチ | `feature/s204-optimization-l2-bodies-audit` |
| worktree | `.git-worktree/s204-optimization-l2-bodies-audit` |
| Phase | 保守（掘り下げ資料の本文の主張の検証） |
| セッション文書 | `doc/sessions/S204-optimization-l2-bodies-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

`book/deep-dive/optimization/l2-1`〜`l2-13` の 13 ページを頭から終わりまで読み、説明の主張（理由・条件・一般化・実行の区分・ページどうしの食い違い）を、再計算・コード・記録で独立に確かめる。再現できた誤りは先に失敗する試験で守ってから最小の変更で直し、波及（演習・ノート・用語集）を揃える。L1 は S202、ソルバーは S201・S203、章の本文は S200 が受け持つ。

## 決めたこと

- 乗数は「変化の割合」で、1 単位・1 kW を動かした実際の変化ではない（L2-2・L2-9）。実際の変化を再計算して（円は 0.99、上限 7 kW は 8.09）ページに足し、同じ言い方の用語集とノート 2 本も直した。
- L2-6 の「8 変数で EI の優位が消える」は、64 種で 0.57（先頭 16 種は 1.08）。ページの 16 種の表は残し、64 種の結果と「優位が縮む」に直した。演習 L2-6-3 は `tests/test_optimization_exercises.py` が答の数字に計算を求めるので、新しい数字（64 や 0.57）は書かず「種を増やすと EI のほうが良くなる」とした。
- L2-5 の 0.99 は `claims.json`（既存のデータ）の「0.99」を守るので、「0.998 と、(1, 1, 1) の向きの 0.99」と両方を書いた（生成コードも `claims.json` も変えない）。
- 字数: L2-2・L2-6 は 4000 のまま増やさず、同じページ内の重複だけを削った（報告の §5）。L2-6 では一度「点を 36 回置いても…埋まりません」と「BO の計算のほうが重い」を削ったが、前者は理由の文、後者は `tests/test_optimization_audit.py` が守る条件の一部だったので戻し、重複の文（`BO の計算のほうが重い` は 106 行に残る）だけを削った。
- ユーザーと決めたことは無い（すべて既定で進めた）。

## やったこと

- 報告 `doc/audit/2026-12-24-optimization-l2-bodies.md`、データ `data/deep-dive-bodies-2026-12-o2/`（11 CSV と `provenance.json`）、生成 `src/Python/optimization/bodies_o2.py`、試験 `tests/test_deep_dive_bodies_o2.py`（`tests/validation_groups.json` の core に登録）。
- ページの直し: L2-1〜L2-13 の 13 ページすべて。
- 波及: `book/glossary.md`（乗数）、`src/marimo/dd_optimization_constrained.py`（乗数、「1 桁ずつ」）、`src/marimo/dd_optimization_feasible_integer.py`（乗数の和）、`book/deep-dive/optimization/exercises/l2.md`（L2-6-3）。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` の索引の行、yomiyasu の記録 `doc/yomiyasu/2026-12-24-S204-optimization-l2-bodies-audit.md`。

## 検証

- 先に落ちる試験: `tests/test_deep_dive_bodies_o2.py` 19 件のうち、直す前のページに対して 18 件が落ちた（落ちなかったのは字数の検査だけ）。直した後は 19 件すべて通る（約 0.02 s、omc・ネットワークは呼ばない）。
- 指摘 23 件（中 9・低 14）。直した 23 件。数字の誤り 0 件。未再現（読んだだけ）は報告の §4。
- 字数（`prose_chars`、前 → 後）: L2-1 3999 → 3992、L2-2 4000 → 4000、L2-3 3830 → 3957、L2-4 3836 → 3999、L2-5 3998 → 3999、L2-6 4000 → 4000、L2-7 3552 → 3686、L2-8 3832 → 3911、L2-9 3264 → 3421、L2-10 3697 → 3752、L2-11 3245 → 3312、L2-12 2689 → 2738、L2-13 3249 → 3339。4000 字を超えたページ 0。
- 関連する既存の試験（`test_deep_dive_shape`・`test_deep_dive_bodies_o1`・`test_optimization_experiments_l2c`・`test_optimization_audit`・`test_optimization_extra_a`・`_b`・`test_optimization_new_pages_audit`・`test_unknowns_2026_12`・`test_optimization_exercises`・`test_marimo_prose_numbers`・`test_marimo_dd_optimization`・`test_optimization_mh_scaling`）: OK（直した途中で `test_optimization_experiments_l2c` の `claims` と `test_optimization_audit` の L2-6 の条件が落ち、上のとおり直した）。
- marimo（ノート 2 本を変更）: `marimo check` 終了コード 0、スクリプト実行 2 本とも 0（別の worktree の仮想環境を `MARIMO_VENV` で借りた）、`scripts/marimo_browser_check.py` はノート 2 本・部品 20・変化を確かめた 20・押さなかった 0・不具合 0。
- `build_figures.py --check`: 46 モジュール・491 ファイル・差 0・エラー 0。
- `build_catalog.py build`: `catalog/` の差 0。`validate_repository.py`: 0 エラー。`check_docs.py`: スライド OK（S204 を含む）、リンク 文書 808 件・相対リンク 1938 件・切れ 0 件。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci` と `npm run build`、164 ページ）: `tests/test_site_build.py` 15 件 OK。
- `validate_all.py`（core 全体、main 709e994 を含めた状態。`.venv/bin/python scripts/validate_all.py`）: PASS=1555 FAIL=0 SKIP=0（844.5 s）。
- 検証の区分: 実行した（手元、Python の標準ライブラリだけ）。omc・FMU・実機・外部ライブラリは動かしていない。手元の omc は 1.28.0-dev.beta.2 で、ページの omc の数値（1.27.2）は手元の実行で判定していない。
- yomiyasu: lint の候補 14 件（原文 18 件）、意味が変わる恐れ 72 件はすべて意図した事実の訂正と重複文の削除（run 2 回、verify 合う）。
- 漏洩検査（ステージした差分の追加行。ログイン名・ホスト名・`/home/`・メール・トークン・課金・支払・支出上限・payment・spending limit・billing）: 0 件（検索語を書いたこの行そのものを除く）。`git log main..HEAD --format=%ae` は noreply だけ。
- CI: S204 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- L2-7 の `q` の最大差 9.6e-07（omc との差）と、`ipopt_relax.csv` の 1.0073e-06（Python の参照との差）は別の測り方で、数字が少し違う（omc を動かしていないのでそろえていない）。
- L2-6 の `ℓ` が小さい・大きいときの機構の説明、Nelder–Mead 法が勝つ機構、L2-4 の交互作用の相手、L2-12 の入れ子でない組の単調性は、読んだだけで確かめていない（報告の §4）。
- 作業中の規則違反（報告にも書く）: 標準入力で Python を読む形（`python3 -` の heredoc）を 1 回、誤って打ち、自動モードの検査に拒否された（別の道具で通していない。同じ作業はファイルに書いた版で行った）。スクリプトを `cat > file <<'EOF'` で書いたことが数回ある（Python への入力ではない）。
