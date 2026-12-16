# S144 `optimization-deep-dive-l3-b`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s144-optimization-deep-dive-l3-b` |
| worktree | `.git-worktree/s144-optimization-deep-dive-l3-b` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S144-optimization-deep-dive-l3-b/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

最適化の掘り下げ資料に L3-2（FMI の能力フラグと最適化）・L3-5（OMPython・OMSens・OMSysIdent・OMOptim の現状）・L3-8（BOPTEST と GenOpt）の 3 ページを足す。L3-2 は手元の omc 1.27.2 と FMPy で実行する。L3-5・L3-8 は入れず動かさない。出典は [660]〜[699]。push とマージはしない。

## 決めたこと

- FMPy 0.3.26 はリポジトリの外の一時の venv。requirements は変えない。FMU は一時のフォルダに作り、コミットしない。
- 結果は `data/optimization-fmi/`（TOPIC `optimization-fmi`）と `data/optimization-tools/`（TOPIC `optimization-tools`）。ページの表の行は、図のモジュールが CSV から作り、`CLAIMS` でページに含まれることを検査する。
- 既定の omc は状態も方向微分も false の FMU を書き出すので、`-d=fmuExperimental` を足した FMU も並べた（指示にない旗）。
- 時間は桁だけをページに書き、CSV に入れない。
- 指示から外れた点: `tests/test_deep_dive_shape.py` のページ一覧に 3 ページを足した（指示の「触らないもの」の外）。
- 実行できなかったもの: `tunable` のパラメータの実際の挙動（手元の FMU に無い）、FMI 3.0 の FMU と随伴微分（omc 1.27.2 は書き出せない）、OMPython・OMSens・OMSysIdent・OMOptim・BOPTEST・GenOpt（入れず、動かさない）。

## やったこと

- コード: `src/Modelica/optimization-experiments/refresh_optimization_{fmi,tools}.py`、`src/Python/figures/fig_optimization_{fmi,tools}.py`、`data/optimization-fmi/`（CSV 8・comparison・README・provenance）、`data/optimization-tools/`（CSV 3・README・provenance）。
- 試験: `tests/test_optimization_fmi_results.py`・`tests/test_optimization_tools_results.py`（core に登録）。
- ページ: L3-2（3739 字）、L3-5（3068 字）、L3-8（2748 字）。入口 `index.md` の 3 行をリンクに。関連ページの「もっと深く」の準備中をリンクに直した（L1-3・L1-6・L1-11・L2-3・L3-1・L3-3。いずれも字数は 4000 以下で、L1-4 は触っていない）。
- 文書: `book/glossary.md`（2 項）、`book/references.md` と `doc/research/sources-book.json`（[660]〜[676] の 17 件。本文 16、一部 1。件数の表は 204・19・144・1・4・合計 372・番号のある出典 370 から 220・20・144・1・4・389・387）。欠番の行は `[606]〜[659]・[677] 以降` とした。並行のワーカーの出典が入った後に、親が数え直す。

## 検証

実行した（手元、CPU idle 99%）:

- `fig_optimization_fmi.py`: 照合 15 項目すべて一致（omc の Euler 再計算と 1e-9 以内、C 製は閉形式と 1e-9 以内）
- `build_figures.py --check`: 36 モジュール 336 ファイル、差 0・誤り 0
- `test_deep_dive_shape` 11 件・`test_references_status` 7 件 OK
- `build_slides.py`: 36 章 489 スライド

- core `validate_all.py`: PASS=654 FAIL=0 SKIP=0（177 秒）
- `check_docs`: スライド全件 OK、文書 574 件・相対リンク 1512 件・切れ 0 件
- `validate_repository.py`: 0 件の誤り
- `mise run site:check`: 14 件 OK（12 秒。`npm ci` とビルドはしていない）
- 実行した実験: omc 1.27.2 と FMPy 0.3.26（2026-12-17）、`refresh_optimization_fmi.py` を 3 回（`data/optimization-fmi/` は最後の実行の値）
- 実行した取得: `gh api`（読み取りだけ）で 9 リポジトリ、`refresh_optimization_tools.py`
- 漏洩検査: ステージした差分でホームのパス・ログイン名・メール・秘密情報の一致は、試験の中の検査用の文字列 1 件だけ。`git log main..HEAD` の作者メールは noreply のみ

未実行: GitHub Actions、`tunable` の FMU、FMI 3.0 の FMU、OMPython・OMSens・OMSysIdent・OMOptim・BOPTEST・GenOpt。

## main の取り込み（e5fb517）

- 衝突は 7 件。`book/references.md` と `doc/research/sources-book.json` は main を土台に [660]〜[676] の 17 件を足し直した（件数の表は 本文 239・一部 22・要旨 160・未取得 2・不明 4・合計 427、番号のある出典 425、欠番の行は `…[606]〜[624]・[644]〜[659]・[677] 以降`、範囲の行に `[660]〜[676]`）。`book/glossary.md` は S142 の節の後に S144 の節。`doc/sessions/README.md`・`doc/plan/rebuild.md` は S144 の後に S145。`tests/test_deep_dive_shape.py` のページ一覧は main の 25 ページの形に L3-2・L3-5・L3-8 を足した。`handoff/manifest.json` は main 側を採って作り直した。
- `l2-5-bayes.md` の「準備中: L3-5」をリンクに直した（3946 → 3945 字）。
- 最適化の 25 ページで 4000 字を超えるのは L1-4（4142、元から）だけ。
- 取り込み後の検査: core `validate_all.py` PASS=706 FAIL=0 SKIP=0（246 秒）、`build_figures.py --check` 38 モジュール 362 ファイル 差 0・誤り 0、`validate_repository.py` 0 件、`check_docs` 文書 583 件・切れ 0、`test_references_status` 7 件 OK、`mise run site:check` 14 件 OK（ビルド 129 ページ）。
- OMOptim の `archived: true`・`pushed_at: 2026-12-07` は API の応答のとおり（最後のコミットは README に非推奨の注を足したもので、同じ時刻）。

## 残したこと

- `tunable` のパラメータを持つ FMU での取り直し。BOPTEST の API と GenOpt の実行。
- omc 1.27.2 の `fmi2SetFMUstate` でパラメータが化ける原因（ソースを読んだだけで確定していない）。
- CI の結果: S144 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
