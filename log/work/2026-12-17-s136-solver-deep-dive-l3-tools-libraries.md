# S136 `solver-deep-dive-l3-tools-libraries`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s136-solver-deep-dive-l3-tools-libraries` |
| worktree | `.git-worktree/s136-solver-deep-dive-l3-tools-libraries` |
| Phase | 本編の掘り下げ資料（ソルバー） |
| セッション文書 | `doc/sessions/S136-solver-deep-dive-l3-tools-libraries/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

ソルバーの掘り下げ資料に L3-2（ほかのツールのソルバー、プロプライエタリを含む）と L3-3（ライブラリのソルバー）を足す。商用ツールは公式の公開文書だけを一次情報にして未実行と明記し、SciPy・Julia は入れない。出典は [460]〜[499]。2026-12-16 の夜に利用上限で止まり、2026-12-17 に再開した。

## 決めたこと

- 商用ツールは `curl -sL` で取れた公式の公開文書だけ。取れなかったもの（SimulationX・Amesim）は表に入れず、「見つからなかった」と書いた。
- Dymosim のページ [460] は公式のドメインではない写しなので、公式の表と同列にせず別節に参考として置いた。公式の 3ds.com の 2 文書を [477]・[478] として足し、Dymola の節の根拠にした（2026-12-17、差し戻しによる）。
- Hairer の原本のページは 403 のまま。回避せず、[476] を未取得として登録し、二次の記述だけを引いた。
- MathWorks は、ブラウザのふりをした User-Agent を最初に使ってしまい 403（Access Denied）になった。ふりをやめて `curl` の既定に戻すと 200 で取れた（回避ではなく、こちらの誤り）。
- SciPy・Julia・Fortran は実行しない。実行した数字は、手元の omc 1.27.2 の既存の結果と、自作の実装の既存の結果だけを引いた。
- 古い「準備中」: l3-1 と l2-7 の L3-2 をリンクに直した。L3-1 は 4007 字で上限を超えているので、字数を増やさず言い回しを詰めた。

## やったこと

- ページ: `book/deep-dive/solvers/l3-2-other-tools.md`（本文 3360 字）、`l3-3-libraries.md`（本文 2626 字）。
- 試験: `tests/test_solver_tools_libraries.py` 8 件（core に登録）。出典の列のある表の全行で、番号・取得状態が台帳と一致すること、「未実行」が冒頭にあること、[460]〜[476] の 17 件の状態、引いた数字が `data/` の CSV と一致することを見る。
- 出典: [460]〜[478] の 19 件を `book/references.md`（件数の表: main 取り込み後の本文 204→220、一部 19→21、未取得 1→2、合計 372→391、番号のある出典 370→389。欠番の行と範囲の行を直した）と `doc/research/sources-book.json` に足した。
- 既存ページ: `index.md`（2 行を「あり」、「知りたいこと」に 2 行）、`l3-1`・`l2-7`（準備中をリンクに）、`l3-4`・`l3-8`（「もっと深く」に 1 行）、`book/glossary.md`（2 項）。
- 変えていない: `book/chapters/`、`catalog/`、`.github/`、`.claude/`、`CLAUDE.md`、`site/`、`book/deep-dive/optimization/`、`data/`、`src/Python/solvers/`。

## 検証

実行した（手元、CPU idle 86〜92%、RAM 余裕あり）:

- 新しい試験 `test_solver_tools_libraries`: 6 件 OK。`test_deep_dive_shape`・`test_references_status`・`test_solver_sources` と合わせて 26 件 OK
- core `validate_all.py`: PASS=627 FAIL=0 SKIP=0（190 秒）
- `check_docs`: スライド 139 件 OK、文書 567 件・相対リンク 1499 件（切れ 0 件）
- `validate_repository.py`: 0 件の誤り
- `build_figures.py --check`: 33 モジュール 312 ファイル、差 0・誤り 0
- `build_slides.py`: 36 章 489 スライド（生成物に差なし）
- `mise run site:check`: 14 件 OK（12.6 秒、ビルドの確認のみ）
- ステージした差分の漏洩検査: 0 件（絶対パス・ログイン名・メール・トークンを grep）。作者メールは noreply のみ

未実行: 商用ツール（Dymola・Wolfram System Modeler・Modelon Impact・MapleSim・Simulink・Simscape・MATLAB）・SciPy・Julia・Fortran のコードの実行。`validate_all.py` の任意群。GitHub Actions。

## 残したこと

- 所有者の判断待ちは `doc/sessions/S136-solver-deep-dive-l3-tools-libraries/解説書.md` の「次回」に 1 件 1 行。
- CI: S136 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
