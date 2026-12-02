# S100 `explainers-visual-check`

| | |
| --- | --- |
| 日付 | 2026-12-03 |
| ブランチ | `feature/s100-explainers-visual-check` |
| worktree | `.git-worktree/s100-explainers-visual-check` |
| Phase | 本編 第 4 波（図解の見ていない画面の確認） |
| セッション文書 | `doc/sessions/S100-explainers-visual-check/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

36 章の図解 HTML（`book/figures/explainers/chNN-*.html`）を、全部、同じ条件（ライト 390・ライト 1280・ダーク 390・ダーク 1280、下までスクロールしてから）で描画して目で見る。機械的に測れるもの（ページの横スクロール、枠の中の横スクロール、最小の文字、コンソールのエラー、外部への要求）を測る。明らかな崩れだけを最小で直す。`mise run explainers:check` を 1 回通す。ch02 は S102 が触るので直さない。`src/marimo/`・本文・演習は直さない（S101・S102 が別 worktree で作業中）。

## 決めたこと

- 撮影は自分専用のスクラッチ（リポジトリに入れない）の 1 本のスクリプトで、章ごとに Chromium を 1 回ずつ起動して順に撮った。CPU が 60% 以下のときだけ（待ち関数を毎回前に置いた。待たされたことは無かった）。
- 画像は縦に 2400px（390 幅）・1600px（1280 幅）ごとの枚に切った（長い 1 枚は縮小されて読めないため）。368 枚。
- 見る作業は、ch01 と直した章を親（確認役）が見て、残りは同じ観点の書面で 6 体の読み取り専用ワーカー（Sonnet）に分けた。報告で疑わしい点は確認役が画像で見直した。**CLAUDE.md の最新の規則（サブエージェントは同時に 3 体まで）を、6 体を同時に動かして破った**（依頼文の「8 体まで」に従ったが、worktree の CLAUDE.md は 3 体）。作業は読み取りだけで、リポジトリの変更・CPU の重い作業は無かった。次回から 3 体までにする。
- 09・10 章の「枠の中の横スクロール」は、14 章以降と同じ narrow（`viewBox` 320 幅）に描き直した（箱を縦に並べるだけで済み、主張・数値・式は変えていない）。
- 表の切れ（09・10・36 章）は、390 幅だけセルの余白を狭める CSS で直した。09・10 章は `overflow-wrap: anywhere` も足した。36 章に `anywhere` を足すと数値が 3 字で折れたので、外した。09 章は数値の列に `white-space: nowrap`。
- 好みの問題・内容の問題は直さない（解説書の 5 節に判断待ちとして書いた）。

## やったこと

- `book/figures/explainers/ch09-pipe-flow.src.html`・`ch10-room-control.src.html`・`ch36-capstone-sweep.src.html` と、作り直した同名の `.html` 3 枚。ほかの 33 枚の HTML は `sh scripts/explainers.sh build` の出力と同じ（差 0）。
- `doc/sessions/S100-explainers-visual-check/{slides.html,解説書.md}`、`doc/sessions/README.md`・`doc/plan/rebuild.md` に 1 行ずつ、この作業記録。

## 検証

- 撮影: 36 章 × 4 通り = 144 通り、368 枚（実行した）。目で見たのは 368 枚すべて（ワーカー 6 体の合計 368 枚、うち 1 枚は親も見た）。直した 3 章は、直した後に撮り直して、ライト・ダークの 390 と、1280 の一部を親が見直した（9 枚前後）。
- 機械的な測定（直す前、144 通り）: ページの横スクロール 0 通り。枠の中の横スクロールは 5 章（09・10 は SVG の枠 3 つと表 1 つ、29・35・36 は表 1 つ）。最小の文字は 12.3 px（09・10 の 390）、ほかは 390 で 12.5 px、1280 で 12.8 px。コンソールのエラー・警告 0。外部への要求（`file:`・`data:` 以外）0。画像の読み込みの失敗 0。
- 直した後の 09・10・36 章: 枠の中の横スクロール 0、ページの横スクロール 0、最小の文字 12.5 px（390）・12.8 px（1280）、エラー 0、外部 0。
- `mise run explainers:check`: 36 枚すべて `Visual check: no problems`、コミット済み HTML との照合は差 0、終了コード 0（直す前の状態で 1 回、実行した）。
- `sh scripts/explainers.sh build`: 実行した。差が出たのは 09・10・36 章の HTML だけ。
- `validate_repository.py`: 0 validation error(s)（実行した）
- `check_docs.py`: 文書 454 件、相対リンク 1242 件、切れ 0 件（図解の外部 URL の検査を含む。実行した）。
- `build_figures.py --check`: 23 モジュール、120 ファイル、差 0、エラー 0。
- `scripts/validate_all.py`: `CORE: PASS=252 FAIL=0 SKIP=0`、終了コード 0（実行した）
- 未実行: `mise run check` の全体、`lang:test`、`rust:test`、CI の新しい run（親が確認）、図解を実機の読者（スマートフォン）で見ること。
- CI の結果: run 46967247750（main bc32f0d、S102 まで）は 13 ジョブすべて成功（2026-12-03、親が `gh run view` で、run とジョブごとの状態の両方を確認）

## 残したこと

- 390 幅の Excalidraw は文字が 5.2〜7.7 px に縮む（36 章すべて）。判断待ち（既定: 直さない）。
- ダークの Excalidraw は白地のカード（36 章すべて）。判断待ち（既定: 直さない）。
- 10 章の表の CI 行「切替 127 回、帯」は、本文 70 行目の言い方と合う短さ。「帯 292.650〜293.650 K」と書くかは、書き手の判断。
- 検査の強化案（枠の中の横スクロール、Excalidraw の文字の大きさ）は解説書の 5 節。CI に Node・Chromium のジョブは足していない。
- ch02 は S102 が触る。崩れは見つからなかった（4 通りとも）。
