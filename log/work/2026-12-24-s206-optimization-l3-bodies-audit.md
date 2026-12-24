# S206 `optimization-l3-bodies-audit`

| | |
| --- | --- |
| 日付 | 2026-12-24 |
| ブランチ | `feature/s206-optimization-l3-bodies-audit` |
| worktree | `.git-worktree/s206-optimization-l3-bodies-audit` |
| Phase | 保守（掘り下げ資料の本文の主張の検証） |
| セッション文書 | `doc/sessions/S206-optimization-l3-bodies-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

`book/deep-dive/optimization/l3-1`・`l3-2`・`l3-3`・`l3-4`・`l3-5`・`l3-6`・`l3-7`・`l3-8`・`l3-9`・`l3-10`・`l3-11`・`l3-15` の 12 ページを頭から終わりまで読み、説明の主張（理由・条件・一般化・実行の区分・ページどうしの食い違い）を、再計算・コード・記録で独立に確かめる。再現できた誤りは先に失敗する試験で守ってから最小の変更で直し、波及（演習・ノート・用語集・図の `CLAIMS`）を揃える。L1 は S202、ソルバーの L2 は S203、最適化の L2 は S204 が受け持つ。

## 決めたこと

- L3-3 の差分の指針は、「積分の許容誤差より小さな `h` を使わない」を「床は許容誤差が決め、小さすぎる `h` は丸めで悪化する」に直した。許容誤差 1e-6 の列は `h` を 5 桁小さくしても誤差が変わらない（雑音なら 1e5 倍）ため。L1-4 の雑音の節への参照も外した。
- L3-3 の 1.28 での `g` の感度の値（0）は、ページに版つきで足し、1.27.2 は【未確認】にした。1.27.2 の実行環境が無く、ページの 1.27.2 の数字を 1.28 の実行で判定しないため。
- L3-9 の世代ごとの置き換えは、表の 50 通りの値を残し、1000 通りの結果を本文に 1 文で足した（表には足さない。`claims.json` と既存の試験が表の値を守る）。既存の試験が固定する文（60 回の 5.77/5.21）は残した。
- L3-15 は 3999 字なので、増やさないために同じページの重複 2 文（表を指す「下の表のとおりで」、venv を作る場所の文）を削った。L3-1 も 4000 字を増やしていない。L3-3 は上限 4000 の内（3998）に収め、直前の文と重なる 1 文を削った。
- 「版」は「バージョン」にしていない。ユーザーと決めたことは無い（すべて既定で進めた）。

## やったこと

- 報告 `doc/audit/2026-12-24-optimization-l3-bodies.md`、データ `data/deep-dive-bodies-2026-12-o3/`（4 CSV と `provenance.json`）、生成 `src/Python/optimization/bodies_o3.py`、試験 `tests/test_deep_dive_bodies_o3.py`（`tests/validation_groups.json` の core に登録）。
- ページの直し: L3-1・2・3・5・6・7・9・15 の 8 ページ。L3-4・8・10・11 は誤りが見つからず変更なし。
- 波及: `book/deep-dive/optimization/exercises/l3.md`（答 L3-1-1・L3-3-2・L3-9-2）、`tests/opt_ex_l3.py`（L3-3-2 の見張る文を差し替え、L3-9-2 の `CHECKS` に 1000 通りの 3 値を追加）、`book/glossary.md`、`book/deep-dive/optimization/index.md`。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` の索引の行、yomiyasu の記録 `doc/yomiyasu/2026-12-24-S206-optimization-l3-bodies-audit.md`。

## 検証

- 先に落ちる試験: `tests/test_deep_dive_bodies_o3.py` 16 件のうち、直す前のページに対して 14 件が落ちた（FAIL 14・ERROR 0。通った 2 件は字数と記録の存在）。直した後は 16 件すべて通る（約 0.1 s、omc・ネットワークは呼ばない）。落ちた後に試験の中身を直したのは、ページの行を探す目印 3 か所だけ（判定の強さは同じ）。
- 指摘 15 件（中 5・低 10）。直した 15 件、見送り 2 件。数字の誤り 0 件。
- 字数（`prose_chars`、前 → 後）: L3-1 4000 → 4000、L3-2 3858 → 3874、L3-3 3918 → 3998、L3-5 3074 → 3143、L3-9 3618 → 3889、L3-15 3999 → 3993。ほかは変更なし（L3-6・L3-7 は表のセルだけ）。4000 字を超えたページ 0。
- 既存の試験: `test_optimization_exercises.py` 12 件 OK（opt_ex_l3 の差し替え後）。`test_deep_dive_shape`・`test_omc_version_drift`・`test_page_fixes_2026_12b`・`_12`・`test_optimization_new_pages_audit`・`_libs_run`・`_om_results`・`_extra_a`・`_fmi_results`・`_tools_tables`・`test_unknowns_2026_12`・`test_chapter_fixes_2026_12`・`test_chapter_bodies_b`・`test_open_causes_2026_12b`・`test_optimization_audit`・`test_marimo_prose_numbers` の 362 件のうち、1 件が落ちた（`test_optimization_extra_a` の「FMU を複数のプロセスで並列に動かした時間は…」の固定文を、直した文が崩した）。文を戻して通した。マージ後は `test_omc_version_drift`・`test_deep_dive_bodies_o3` の 32 件 OK。
- `build_figures.py --check`: 46 モジュール・491 ファイル・差 0・エラー 0。`build_catalog.py build`: `catalog/` の差 0。`validate_repository.py`: 0 エラー。`check_docs.py`: スライド OK（S206 を含む）、リンク 文書 818 件・相対リンク 1946 件・切れ 0 件。
- サイト・core 全体・manifest・漏洩検査: 下の「最終検査」を参照。
- 検証の区分: 実行した（手元、Python 3.14.7、標準ライブラリだけ）: `fdfloor`・`desync`・`pooltime`。実行した（手元、omc 1.28.0-dev.beta.2）: `sens128`（`OverrideProbe` の感度）。1.27.2 は動かしていない。FMU・実機・外部ライブラリは動かしていない。
- yomiyasu: lint の候補 13 件（原文 14 件）、意味が変わる恐れ 13 件はすべて意図した事実の訂正と重複文の削除（run 2 回、verify 合う）。
- CI: S206 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 最終検査

- main 98506f7（S205 のマージ）を含めた状態で、`validate_all.py`（core 全体）を 1 回: PASS=1618 FAIL=0 SKIP=0（約 25 分、手元が混んでいて待った）。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci` と `npm run build`、164 ページ）: `tests/test_site_build.py` OK。
- manifest・漏洩検査: 最後のコミットで実行（下の行）。

## 残したこと

- L3-3 の 1.27.2 での `g` の感度の値は【未確認】のまま（1.28 では 0）。1.28 の挙動は上流への報告の候補に貯める。
- L3-8 の「識別子なし」（GenOpt の license が null、BOPTEST が `NOASSERTION`）と、L3-15 の「同じ設定は自作と近い成功率」の言い方は直していない。
- 作業中の規則違反（報告にも書く）: 空の heredoc を標準入力に渡す形の Python（`python -` と空の heredoc）を 1 回、誤って打った（何も実行されなかった。拒否は無い）。`check_docs.py` を CPU の idle 40% 未満のときに 1 回走らせた（その後は待つ関数を通した）。
