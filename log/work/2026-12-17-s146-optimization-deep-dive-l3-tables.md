# S146 `optimization-deep-dive-l3-tables`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s146-optimization-deep-dive-l3-tables` |
| worktree | `.git-worktree/s146-optimization-deep-dive-l3-tables` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S146-optimization-deep-dive-l3-tables/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

最適化の掘り下げ資料の最後の 2 ページ、L3-6（SciPy・SALib・pyDOE・Optuna・pymoo の対応表）と L3-7（商用ツールの対応表）を足す。公式の公開文書の範囲で、ライブラリも商用ツールも未実行。出典は [710]〜[759]（結果は [710]〜[758]）、字数 2500〜4000。main は 864d6b4 から。push とマージはしない。

## 決めたこと

- 取得は既定の `curl -sL` だけ（User-Agent・Cookie・Referer なし）。403・ログインの要求は 1 件も無かった。組み立てた URL 1 件が 404 だった。存在を確かめていない文書なので、出典（[759]）から外した（親の指摘）。
- SALib の既存の出典は [577]・[578]（指示の [570]〜[572] は SUNDIALS と随伴の出典）。[577]・[578] を再引用した。
- 保守の事実は `data/optimization-tools-libs/py_packages.csv`、商用の文書は `commercial.csv`。親の連絡（S144 の図モジュールの TOPIC `optimization-tools` と重なる）で、最初の `data/optimization-tools/` から移した。
- MapleSim は設定の文書に最適化・較正の機能名が無く、表に入れない。SimulationX・Amesim は探し直していない。`surrogateopt` はガウス過程と書かない。
- 指示から外れた点: `tests/test_deep_dive_shape.py` のページ一覧、`book/deep-dive/optimization/index.md`、`book/references.md`、`doc/research/sources-book.json`（[477]・[478] に確認の記録を 1 件ずつ足した。区分は一部のまま）に手を入れた。L1-4 の「準備中」3 か所（L1-5・L1-6・ソルバー L1-6・L2-2 へのリンク）を、同じページの別の文を縮めて字数を 4142 から 4141 にして直した。

## やったこと

- ページ: L3-6（2827 字）、L3-7（2741 字）。入口 `index.md` の 2 行を「あり」に。L1-1・L1-5・L1-6・L1-8・L2-4・L2-6・L2-8・L3-4 の「もっと深く」にリンクを足し、準備中をリンクに直した（いずれも 4000 以下）。
- データ: `data/optimization-tools-libs/`（CSV 2 本と README）。
- 試験: `tests/test_optimization_tools_tables.py`（core に登録。通信しない）。
- 文書: `book/references.md`・`doc/research/sources-book.json`（[710]〜[758] の 49 件、すべて本文）。件数の表は main（S144・S145 を取り込んだ 3a59fb7）を取り込んだあと、本文 288・一部 22・要旨 160・未取得 2・不明 4・合計 476・番号のある出典 474。欠番の行は `[644]〜[659]・[677]〜[709]・[759] 以降`。
- 変えていない: `book/chapters/`、`catalog/`、`.github/`、`.claude/`、`CLAUDE.md`、`site/`、`book/deep-dive/solvers/`、既存の `data/`、`src/Python/`、`mise.toml`。

## 検証

実行した（手元、CPU idle 90% 以上）:

- 新しい試験 `test_optimization_tools_tables.py`・`test_deep_dive_shape`・`test_references_status`・`test_solver_tools_libraries`: 35 件 OK（0.07 秒）
- main（3a59fb7。S144・S145）を取り込んだあとの再検査:
  - core `validate_all.py`: PASS=715 FAIL=0 SKIP=0（274 秒）。取り込み前は PASS=680 FAIL=0 SKIP=0
  - `check_docs`: 文書 586 件・相対リンク 1536 件・切れ 0 件
  - `validate_repository.py`: 0 件の誤り
  - `build_figures.py --check`: 38 モジュール 362 ファイル、差 0・誤り 0
  - `build_slides.py`: 36 章 489 スライド（生成物に差なし）
  - `mise run site:check`: 14 件 OK（`npm ci` とビルド 131 ページ）
- [759] を外した後の再検査（親の指摘）: 4 試験 35 件 OK、core `validate_all.py` PASS=715 FAIL=0 SKIP=0、`check_docs` 文書 586 件・切れ 0 件、`validate_repository.py` 0 件、`build_slides.py` 36 章 489 スライド。[710]〜[758] の 49 件は、保存した応答の `<title>`・見出し（HTML 15 件）か、取得したソース・JSON（34 件）と台帳の題を突き合わせた（違い 0 件）
- 字数（`prose_chars`）: L3-6 2827、L3-7 2741。既存で触ったページは 4000 以下、L1-4 は 4142 から 4141
- 取得: 公式の公開文書・PyPI・GitHub API（読み取りだけ）を `curl -sL` で各 1 回。403・ログインの要求 0 件、404 1 件（出典に載せていない）
- 漏洩検査: 追跡ファイルの差分で、ホームのパス・ログイン名・メール・秘密情報の一致 0 件。`git log main..HEAD` の作者メールは noreply のみ

未実行: 商用ツール・SciPy・SALib・pyDOE・Optuna・pymoo の実行、GitHub Actions。

CI の結果: S146 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 所有者の判断待ちは `doc/sessions/S146-optimization-deep-dive-l3-tables/解説書.md` の「次回」に 1 件 1 行。
- 【未確認】: Dymola の Optimization 2.x の算法、`calibrate` の算法の名前、`fmincon` の既定の算法の名前、MapleSim・SimulationX・Amesim の公式文書。
