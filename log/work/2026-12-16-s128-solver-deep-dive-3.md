# S128 `solver-deep-dive-3`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s128-solver-deep-dive-3` |
| worktree | `.git-worktree/s128-solver-deep-dive-3` |
| Phase | ソルバーの教材（S125 の続き） |
| セッション文書 | `doc/sessions/S128-solver-deep-dive-3/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が `/finish-session` でコピー） |

## 依頼

親から S128 としてワーカー（Sonnet）に渡された。`book/deep-dive/solvers/` に L1-6・L1-7・L2-4・L2-5 の 4 ページを足す。実験は標準ライブラリだけ。出典は [359]〜[379] の範囲。omc は実行しない。マージと push は親。

## 決めたこと

- 定理は自分の計算と、原文・二次情報の記述を分けて書く。教科書（Hairer・Wanner）は書誌だけで内容を断定しない。
- SUNDIALS v7.9.0・netlib・OpenModelica v1.27.2 のソースは `curl -sL` で直読した範囲だけを書く。DDASKR の求根と CVODE の STALD の中身は【未確認】。
- 固定刻みの歩数の候補は 1.25 倍刻み（倍々だと比を過大に見せた）。FSAL を数えて 1 + 6 歩。
- 10 章の `tolerance` の記録は引用（`RECORDED` に載せて、記録ファイルとの一致を機械で照合）。

## やったこと

- ページ 4: `l1-6-step-control.md`、`l1-7-dae-events.md`、`l2-4-multistep.md`、`l2-5-implicit-newton.md`。表は `fig_solvers.py` の行の関数から生成した（数字がコードの出力と同じになる）。`index.md` の 4 行を「あり」に、「知りたいことから降りる」の表に 2 行足し 2 行を直した。既存 7 ページ（L1-2〜L1-5、L2-1〜L2-3）の「もっと深く」の節だけにリンクを足した。
- コード: `src/Python/solvers/{control,events,multistep,implicit}.py`（新）、`src/Python/figures/fig_solvers.py`（CHAPTERS 4 つ、4 つの部、行の関数、CLAIMS）。`data/solvers/` に CSV 21・SVG 4 を追加。既存の CSV・SVG は不変。
- 試験: `tests/test_solver_experiments.py` に 4 クラス（刻み制御・イベントと代数ループ・多段法・陰解法の中身）を足し、既存の 2 つの試験の対象を広げた。`tests/test_deep_dive_shape.py` のページの存在を 12 ページに。新しい試験ファイルは無い（登録済み）。
- 出典: `book/references.md` と `doc/research/sources-book.json` に [359]〜[367]（9 件、すべて本文）。件数の表（main の S126・S130 の取り込み後に数え直した）: 本文 125 → 134、一部 14、要旨 96、未取得 1、不明 4、合計 240 → 249、番号のある出典 238 → 247。欠番の行は [327]・[329]・[343]〜[349]・[368] 以降。用語集に 6 項（S128 の節）。

## 検証

数字で書く（手元で実行。実行した日: 2026-12-16、Python 3.14.7）。

- 実験の数字: 固定 / 可変の f 評価の比 1.55・1.41・2.46・3.39（λ = 5, 50 と rtol 1e-3, 1e-6）。80 s 走る `y'=y` の誤差は `rtol` 1e-6 の 14.6 倍。atol 1e-6 で終わりの値が厳密解の約 68 倍。
- イベント: RK4 の最大誤差は、ジャンプが歩の中だと 0.0136〜4.94e-5 で単調でなく、位置づけると 1.22e-5 から 2.5e-15 まで 4 次で減る。可変刻み `rtol` 1e-6 は棄却 12 回・223 評価・最大誤差 1.73e-6、止めて再開は 0 回・98 評価・3.99e-8。ボールは衝突 9 回（4.06 s に集まる）、歩の終わりの判定は 4〜8 回しか数えない。零点 2 個は刻み 0.5・0.25・0.125 で 0 個、0.0625 で 2 個。代数ループは 1 評価あたり Newton 3.85〜3.11 回。
- BDF: 係数は分数（BDF2 は 1, -4/3, 1/3、β 2/3）。多項式の検算の次数は k。他の根の最大の絶対値 0、0.3333、0.4264、0.5609、0.7087、0.8634（k = 1〜6）と 1.0222（k = 7）。A(α) は BDF3〜6 で 86.03・73.35・51.84・17.84 度、BDF1・2 は A 安定。軌跡の左端 0、0、-0.083、-0.667、-2.327、-6.075。負の実軸の最大の根は 0.932 以下。次数を上げながらの起動は観測次数が約 1.9 に落ちる。
- 陰解法: 演算回数の閉じた式は、`n` = 8・16・32・64 で数えた値と一致。n = 1000 は式だけ（密 333333000、三重対角 1998）。Newton 5 反復・LU 5 回、簡易 Newton 37 反復・LU 1 回、差分 Jacobian の相対差 1.04e-8（評価 20 回、色分けで 3 回）。目標誤差 1e-3 の演算回数は n = 20 で RK4 9120、BDF2（密）11560、BDF2（三重対角）2212、n = 100 で 1040400、793800、11172。
- `build_figures.py --check`: 26 modules, 196 files, 0 differences, 0 errors。
- `tests/test_solver_experiments.py`: 60 件 OK。`tests/test_deep_dive_shape.py`・`tests/test_references_status.py`・`tests/test_book_figures.py`: OK。
- `scripts/validate_all.py`（core）: PASS=455 FAIL=0 SKIP=0（main の d7a8e51 を取り込んだ後）。`--site`: 14 件 PASS。`mise run site:check`: 14 件 OK。
- `python3 -I .claude/skills/session-docs/check_docs.py`: 切れ 0 件。
- `scripts/validate_repository.py`: 0 validation errors（`doc/sessions/README.md` の行を足した後）。
- `scripts/build_slides.py`: 36 章 489 スライド、追跡ファイルの差分なし。
- CI の結果: S128 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## main の取り込み

- `git merge main`（d7a8e51）で衝突したのは `book/references.md`・`doc/research/sources-book.json`・`doc/plan/rebuild.md`・`doc/sessions/README.md`・`handoff/manifest.json`。references は main 側を土台に S128 の分を足して数え直し、sources-book.json は main を土台に id で [359]〜[367] を足し、plan と README は S 番号順に両方残し、manifest は main 側を採って最後に作り直した。
- L2-4 の字数を 4085 → 3985 に詰めた（出典・数値・表は変えず、地の文の重複を削った）。

## 残したこと

- 実行していない: omc（今回は回さない指示）、FMU、CI（push 後に親が確かめる）。
- 【未確認】: DDASKR の求根の機能の一次情報、CVODE の STALD の中身、Dahlquist の壁の原論文、Wolfram の手引きの版。
- 書いていない: Krylov 法の中身、fill-in と並べ替え、Rosenbrock 法、可変刻みの BDF の係数の導出、NDF、ゼノ現象。
- 次の順の提案と判断待ちは解説書の「次回」。
