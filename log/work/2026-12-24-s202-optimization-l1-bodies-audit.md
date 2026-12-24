# S202 `optimization-l1-bodies-audit`

| | |
| --- | --- |
| 日付 | 2026-12-24 |
| ブランチ | `feature/s202-optimization-l1-bodies-audit` |
| worktree | `.git-worktree/s202-optimization-l1-bodies-audit` |
| Phase | 保守（掘り下げ資料の本文の主張の検証） |
| セッション文書 | `doc/sessions/S202-optimization-l1-bodies-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

`book/deep-dive/optimization/l1-1`〜`l1-15` の 15 ページを頭から終わりまで読み、説明の主張（理由・条件・一般化・実行の区分・ページどうしの食い違い）を、再計算・コード・記録で独立に確かめる。再現できた誤りは先に失敗する試験で守ってから最小の変更で直し、波及（演習・ノート・用語集・図の `CLAIMS`）を揃える。ソルバーの L1 は S201、章の本文は S200 が同時に受け持つ。

## 決めたこと

- L1-11 の「4 並列の壁時計」は、前の結果で次の点が決まる方法（黄金分割・Nelder–Mead 法）を並列にできない列として直した。生成コード（`fig_optimization.py` の `cost_part`）、`data/optimization/cost_counts.csv`、ページの表を同時に直した（`CLAIMS` がページと生成コードの一致を見るため）。BFGS は 1 回の勾配の 4 評価だけ並列にできるとして 348 s にした。
- L1-14 は、最初 0.25 時間刻みの部屋で「先読みを伸ばしても J は下がらない」と見たが、ページの部屋（1 時間刻み）で確かめ直すと下がったので、ページの文を「理由の一部」に書き換え、試験も後者の結果にした。
- 字数のために削った文は、同じページの別の行に内容が残る重複だけ（L1-4・L1-5・L1-7。一覧は報告の §5）。条件・警告・実行の区分の文は削っていない。L1-1 の「12 s なら 139 日」は L1-10 が写しを持つので残した。
- L1-1 の 12 s にコンパイル（3.4 s）が含まれる点は、字数の余裕が無いので直さず、見送りとして報告した。
- ユーザーと決めたことは無い（すべて既定で進めた）。

## やったこと

- 報告 `doc/audit/2026-12-24-optimization-l1-bodies.md`、データ `data/deep-dive-bodies-2026-12-o1/`（11 CSV と `provenance.json`）、生成 `src/Python/optimization/bodies_o1.py`、試験 `tests/test_deep_dive_bodies_o1.py`（`tests/validation_groups.json` の core に登録）。
- ページの直し: L1-1・2・3・4・5・7・9・10・11・12・13・14 の 12 ページ。L1-6・8・15 は誤りが見つからず変更なし。
- 波及: `book/deep-dive/optimization/exercises/l1.md` の答 L1-10-1(b)、`src/Python/figures/fig_optimization.py`（L1-11 の表）、`data/optimization/cost_counts.csv`。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` の索引の行、yomiyasu の記録 `doc/yomiyasu/2026-12-24-S202-optimization-l1-bodies-audit.md`。

## 検証

- 先に落ちる試験: `tests/test_deep_dive_bodies_o1.py` 29 件のうち、直す前のページに対して 21 件が落ちた（FAIL 19・ERROR 2。ERROR 2 件は記録の CSV を作る前に走らせたため）。直した後は 29 件すべて通る（約 2 s、omc・ネットワークは呼ばない）。
- 指摘 21 件（中 7・低 14）。直した 20 件、見送り 1 件。数字の誤り 0 件。
- 字数（`prose_chars`、前 → 後）: L1-1 3978 → 3977、L1-2 3991 → 3991、L1-3 3984 → 3982、L1-4 3995 → 3993、L1-5 3994 → 3991、L1-7 3982 → 3995、L1-10 3184 → 3315、L1-11 3929 → 3974、L1-12 3786 → 3823、L1-13 3481 → 3518、L1-14 3365 → 3502。ほかは変更なし。4000 字を超えたページ 0。
- 関連する既存の試験: `test_optimization_experiments`・`_2`・`test_optimization_audit`・`test_deep_dive_shape`・`test_optimization_extra_a`・`_b` を含む 209 件 OK、`test_optimization_exercises.py` 12 件 OK。
- `build_figures.py --check`: 46 モジュール・491 ファイル・差 0・エラー 0。
- `build_catalog.py build`: `catalog/` の差 0。`validate_repository.py`: 0 エラー。`check_docs.py`: スライド OK（S202 を含む）、リンク 文書 793 件・相対リンク 1926 件・切れ 0 件。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci` と `npm run build`、164 ページ）: `tests/test_site_build.py` 15 件 OK。
- `validate_all.py`（core 全体、main c6922a2（S200 のマージ）を含めた状態。`.venv/bin/python scripts/validate_all.py`）: PASS=1511 FAIL=0 SKIP=0（1012 s）。main 674ab0a の状態でも 1 回回し、PASS=1491 FAIL=0 SKIP=0（994 s）。
- marimo: 変更なし（ノートに写しは無かった）。`marimo:check` は走らせていない。
- 検証の区分: 実行した（手元、Python の標準ライブラリだけ）。omc・FMU・実機・外部ライブラリは動かしていない。手元の omc は 1.28.0-dev.beta.2 で、ページの omc の数値（1.27.2）は手元の実行で判定していない。
- yomiyasu: lint の候補 18 件（原文 17 件）、意味が変わる恐れ 36 件はすべて意図した事実の訂正と重複文の削除（run 2 回、verify 合う）。
- 漏洩検査（ステージした差分の追加行。ログイン名・ホスト名・`/home/`・メール・トークン・課金・支払・支出上限・payment・spending limit・billing）: 0 件。`git log main..HEAD --format=%ae` は noreply だけ。
- CI: S202 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- L1-1 の「12 s なら 139 日」は、12 s にコンパイルが含まれるので 1 回ごとにコンパイルするときの上限に近い（注記を足すかは次回）。
- L1-14 の動的計画法との残りの差（MPC の目的が `J` と違うこと）は切り分けていない。
- L1-10 の 2 次の誤差の「折れ目」の説明は未確認のまま。L1-6 の `goal = 1e-8`（最小値 0 を知っている前提）の言い方は直していない。
- 作業中の規則違反（報告にも書く）: CPU が idle 40% 未満のときに 1 回走らせた。標準入力で Python を読む形（`python3 -`）を 3 回、誤って打った。1 回目は空の heredoc で、自動モードの検査に拒否された（別の道具で通していない）。2 回目は入力の無い `python3 -` で、2 分待ったので自分の PID で止めた。3 回目は空の標準入力で何も実行されなかった。
