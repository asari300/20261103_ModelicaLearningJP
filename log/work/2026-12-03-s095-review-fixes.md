# S095 `review-fixes`

| | |
| --- | --- |
| 日付 | 2026-12-03 |
| ブランチ | `feature/s095-review-fixes` |
| worktree | `.git-worktree/s095-review-fixes` |
| Phase | 本編 第 4 波（S094 のレビューの直し） |
| セッション文書 | `doc/sessions/S095-review-fixes/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

S094 のレビュー（`log/review/2026-12-03-s094-book-review.md`）の指摘のうち、事実の誤りと、失敗を成功に見せる経路を直す。読んで論証しただけの指摘は、失敗する試験か再現で確かめてから直す。M2 の全体・L3〜L5・Q1〜Q3 は直さず判断待ち。

## 決めたこと

- M1: 実 omc を使わない代役の `omc`（シェルスクリプト）の試験を先に書き、4 件が落ちるのを見てから `run_modelica` を直した。検査は、終了コードが 0、`resultFile = ""` が無い、結果の最後の時刻が `stop_time` に届く。notebook の側は変えていない（omc が無い場合は `mo.stop` で先に未実行にしてあり、失敗は例外のまま STRICT で終了コードが 0 でなくなる）。
- M3: 10 章の「10 倍」は 1000 分の 1（C = 1e6 J/K を数字 1000 のまま J/K に使うと tau 10000 s → 10 s）。Q を kW の数字（3）のまま W に使うと Q/G が 30 K → 0.03 K。10 章・演習 10 の解答 5 を直し、再発の試験を `tests/test_book_figures.py` に足した。図解・notebook に同じ誤りは無かった。
- L2: run の ID は変えず、時点で古くなる「最後の記録」をやめた。
- L6: `extended.PID` の条件つき積分で、出力 0.9902 に次の積分を足すと 1.0007 になるので積分が止まり、99.02 W で止まる。36 章の字数は 10841 のまま。
- L8: `# no-mo:` の章はボタンを置かない約束（`test_omc_runs_only_behind_a_button_and_can_say_not_run` が見る）なので、コードは直さず README に例外を書いた。
- L9: 期待の個数は決め打ちにせず、環境変数 `ESI_DEB_MIN`（既定 1）で渡す。`ci.yml` が 6 を渡す（`.github/` を触ったのはこの 1 か所）。
- `CLAIMS` の行ごとの照合は 05・34・36 章だけ（既存の `CLAIMS` は消していない）。

## やったこと

- `src/marimo/_common.py`、`tests/test_marimo_common.py`（新規、`tests/validation_groups.json` の core に 1 行）
- `book/chapters/10-building-thermal.md`、`book/exercises/10.md`、`tests/test_book_figures.py`
- `book/chapters/30-bacnet.md`、`31-knx.md`、`36-integrated-hvac.md`、`28-controls.md`
- `scripts/esi-deb-cache.sh`、`.github/workflows/ci.yml`、`tests/test_ci_workflow.py`
- `src/marimo/README.md`
- `src/Python/figures/fig_numerics.py`、`fig_ip_inventory.py`、`fig_capstone_sweep.py`
- 生成物: `slides/chapters/` の 10・28・30・31・36 章、manifest

## 検証

- `tests.test_marimo_common`（直す前）: 4 件が落ちた。直した後は 7 件 OK（`.venv`）、`.venv-marimo` では STRICT のノートの試験を含めて 7 件 OK。
- `tests.test_ci_workflow`: 直す前は新しい 2 件が落ち、直した後は 29 件 OK。
- `tests.test_marimo_common tests.test_book_figures tests.test_book_shape tests.test_marimo_notebooks tests.test_check_docs tests.test_book_commands tests.test_repository_validation tests.test_ci_workflow`: 91 件 OK（1 件は marimo が無い環境で skip）。
- `build_figures.py --check`: 23 モジュール・120 ファイル・差分 0・誤り 0。値を変えての確認（K1・K3・K12・K13 と同じ箇所）で、05 章の表の `0.00371` → `0.00381`、増幅率 `-0.5` → `-0.6`、36 章 `37.32` → `37.82`、34 章「同梱 5、取得だけ 4」→「同梱 6、取得だけ 3」は、いずれも `CLAIMS not found` で落ちた（戻して差 0）。
- 手元の omc 1.27.2（実行した）: `assert(time < 0.5)` の最小モデルで、終了コード 0、CSV は t = 0.498 まで、`resultFile = ""` を確認。4 本の notebook（05・08・09・10 章）を `MODELICALEARNING_STRICT_OMC=1` で実行し、すべて終了コード 0。
- `scripts/marimo_check.sh`（36 本）: 手元で完走。
- `build_slides.py`: 36 章・486 slides。`sh scripts/explainers.sh build`: 図解 HTML に差分なし（10 章の図解のソースは変えていない）。
- `validate_repository.py`: 0 validation errors。
- `check_docs.py`: 切れ 0 件（文書 415 件・相対リンク 1159 件）。
- `mise run check`・`lang:test` などの全体は回していない（CI に回す）。
- CI の結果: main 6f1e720（S093・S094 まで）の run は、GitHub Actions の障害（2026-12-02T18:48Z から状況のページで Actions が major outage、Webhooks が degraded）で、push から 10 分たっても作られなかった。結果は次の記録に書く

## 残したこと

- 判断待ち: M2 の全体、L3・L4・L5、Q1〜Q3。解説書の「次回」に 1 行ずつ。
- 実 Modelica の成功は CI の `openmodelica` ジョブの最後の step で見る。ESI の deb の保存は CI の `precice-openfoam` ジョブで見る。いずれも手元では代役・偽の archives までで、CI では未実行。

## 追補: main の CI の失敗と直し（run 46948836594）

- 失敗: S095 を main に入れた run 46948836594（main 56bc2c0）で、core・fmi・protocols・browser が落ちた。ログは `CORE: PASS=247 FAIL=0 SKIP=1` のあと exit code 1。
- 原因: `scripts/validate_all.py` は core の群に skip が 1 件でもあると失敗にする。`tests/test_marimo_common.py` の STRICT のノートの試験が「marimo が無ければ skip」で、core（marimo の無い環境）で skip になった。
- 気づけなかった理由: 手元で指定の試験モジュールだけを回し（`.venv-marimo` でも別に回した）、core の群の全体（`validate_all.py`）を回さなかったので、skip の扱いを見落とした。今回、手元で `validate_all.py` を回して `SKIP=1`・終了コード 1 を再現した。
- 直し: STRICT のノートの試験を `tests/marimo_strict.py`（`test_` で始めず、どの群にも入れない。`browser_ui.py` と同じ流儀）に移し、`scripts/marimo_check.sh` が `.venv-marimo` で動かす（CI の `marimo` ジョブと `openmodelica` ジョブの最後の step が通る）。代役の omc が `run_modelica` を失敗させる試験 6 件は core に残した。skip を成功扱いにする変更は入れていない。
- 移した試験の見直し: 代役の CSV が `v` の列を持たず、旧コードでも別の理由（KeyError）で落ちて試験が空振りしていたので、代役が RC の解析解を書くようにし、「止まった実行で落ちる」「完全な実行では通る」の 2 件にした。旧コード（97d0d1c の `_common.py`）に戻すと前者が落ちることを確認した。
- 結果: `validate_all.py`（core）は `PASS=247 FAIL=0 SKIP=0`、終了コード 0。`.venv-marimo` で `tests.marimo_strict` 2 件 OK、`marimo_check.sh` 完走。
