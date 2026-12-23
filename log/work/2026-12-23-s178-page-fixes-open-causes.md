# S178 `page-fixes-open-causes`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s178-page-fixes-open-causes` |
| worktree | `.git-worktree/s178-page-fixes-open-causes` |
| Phase | 保守 |
| セッション文書 | `doc/sessions/S178-page-fixes-open-causes/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

(1) ソルバー・最適化のページの数字・文の食い違い（L3-6 の 1.09 s と CVode 106 回、L2-7 の `lam`、L1-12 の誤差、L2-9 の κ）を、失敗する試験で再現してから直す。問いとノートに同じ誤りがないか grep する。(2) S172 の台帳の (u) の文のうち、再計算・omc 1.27.2・ソースの読みで解決できるものを解く。使える出典番号は [932]〜[949]。

## 決めたこと

- L2-9 の κ（μ = 10 で 9 と 8.53）は誤りではない（ページは整数に丸めた値、CSV は 1 桁）。直さず、試験で固定した。
- L1-5 の「丸め誤差の見積もり 5e-7 K²」は直していない（単位の対応を確かめていない。ページは見積もりと書き、【未確認】にも「測っていない」とある）。
- 試験が先（Task 1）: 5 件の失敗を確認してからページを直した。Task 2 の試験は、実験の結果を CSV に出してから、ページと試験を書いた（「古い文が消えた」試験は直した後に足した。再計算の試験は直す前でも通る性質）。
- L3-9 の「履歴が残ると根を見落とす理由」は未解明。FMPy・SUNDIALS は動かさない決まりで、確かめられなかった。
- 追加（S179 の再現）: F（L3-11 の `S = W`。表の W = 7996、S = 4999 に対し、S = W は分解と解の部品だけ）と G（L3-5 の「通信刻みに依らず」。C 製の誤差は刻みを小さくすると増える）をページの文で直した（試験が先、4000 字以下: L3-11 3275、L3-5 4000）。問い L3-5-1・L3-6-1・L3-6-2・L3-9-1・L3-11-1 は、すでに合っており変更なし。
- 最適化のページの数字は変えていない（L1-9・L1-12・L2-6・L2-10 は文だけ。L1-12 の「誤差はそろう」は文の直しで、表は元から正しい）。
- 試験が固定する語（L1-8 の「RoomControl で 99212 歩」）に合わせ、L1-8 は「99212 歩（統計の値。実際の積分は 757 回）」と書いた。`doc/research/sources-book.json` に [932]〜[936] を足し、`book/references.md` の件数表を更新した。
- 親が見るべき点: 最適化の問い `book/deep-dive/optimization/exercises/l1.md` の 521 行（L1-12-2 の解答）の 1 か所を、数字を入れない言い方（「ごく小さい値までしか下がらず、s が大きいと 1e-6 に届かない」）に最小に直した。S180 もこのファイルを触る可能性がある。

## やったこと

- 試験: `tests/test_page_fixes_2026_12.py`（Task 1・F・G、core、16 件）、`tests/test_open_causes_2026_12.py`（Task 2、core、29 件）。どちらも `tests/validation_groups.json` に登録。`tests/test_solver_audit.py` の 2 つの文字列を新しい文に合わせた。
- ページ: L3-6、L2-7、L1-12（Task 1）。L3-1・L3-3・L3-4・L1-3・L1-8・L2-8（ソルバー）、L1-9・L1-12・L2-6・L2-10（最適化）に原因の文を足した。出典 [932]〜[936]（`book/references.md` にも）。
- ノート: `src/marimo/dd_solver_events.py`（106 回の記述）、`dd_optimization_stop_start.py`、`dd_optimization_experiment_design.py`（「切り分けていない」の文）。
- 実験: `data/open-causes-2026-12/`（`euler_steps.csv` は omc 1.27.2、手元で 2 回実行して同じ値。他の CSV は Python の再計算。README・provenance つき）、`src/Python/figures/fig_open_causes_2026_12.py`（CLAIMS 14 個）、`src/Python/optimization/open_causes_opt.py`、`src/Python/solvers/open_causes_solvers.py`、`src/Modelica/open-causes-2026-12/refresh_open_causes_2026_12.py`。
- 台帳 `doc/audit/2026-12-23-s172-unknowns-ledger.md` に S178 の結果（7 文を解消、1 文は試したが未解明、DASPK2.0 は一部）。`doc/reports/2026-12-17-upstream-candidates.md` に候補 9 を足した（送らない）。
- yomiyasu: `doc/yomiyasu/2026-12-23-S178-open-causes.md`（読点 3 か所）。
- `.venv`・`.venv-marimo`・`.venv-browser` を作った（`mise install --locked` は bun で失敗するため `sh scripts/setup.sh` と `uv`）。
- 取り違え: `refresh_open_causes_2026_12.py --help` を引数なしで動かしてしまい、omc を 1 回走らせた。出力は前回と同じで、害はなかった。

## 検証

- 失敗の再現（直す前）: `tests.test_page_fixes_2026_12` 5 件、F・G の追加で 2 件（marimo の 106 回、L3-6 の 106 回、L2-7 の lam、L3-6 の 1.09、L1-12 の誤差）。数値の試験と長さの試験は直す前も通る（想定どおり）。
- Task 1 の試験（`test_page_fixes_2026_12` + `test_solver_audit` + `test_marimo_dd_solver` + `test_deep_dive_shape`）: 69 件 OK、SKIP 0。
- Task 2 の試験（`test_open_causes_2026_12` + `test_page_fixes_2026_12`）: 41 件 OK。
- ページの長さ（prose 字数。上限 4000）: L3-6 3988 → 3998、L2-7 3743（同）、L1-12 3476 → 3680、L3-1 → 3991、L3-3 3175、L3-4 4000、L1-9 3843 → 3966、L2-6 3993 → 4000、L2-10 3409 → 3522。
- `build_figures.py --check`: 46 モジュール、491 ファイル、差分 0、エラー 1（直す前に `fig_solver_om.py` の表のセルの照合が落ちた。セルを元に戻して直した。再確認は下）。
- marimo（手元、3 ノートだけ。全体は CI）: `marimo check` 問題なし、スクリプト実行 3 本 OK、`marimo_browser_check.py` は 3 本・部品 16・不具合 0、`tests.test_marimo_dd_solver`＋`test_marimo_dd_optimization` 49 件 OK。
- core の全体 `validate_all.py`（main c5c64b7 を取り込んだ状態）: 1 回目は PASS 1126 / FAIL 6（出典 932〜936 が台帳 `sources-book.json` に無い 4 件、L1-8 の「RoomControl で 99212 歩」を固定する試験、L1-12-2 の解答の数字 8.5e-9 に計算が無い）。直して 2 回目は **PASS 1132 / FAIL 0 / SKIP 0**。
- `check_docs.py`（`.claude/skills/session-docs/`）: 切れ 0 件（相対リンク 1822 件）。`validate_repository.py`: 0 件。`build_figures.py --check`: 46 モジュール・491 ファイル・差分 0・エラー 0。`site:check` 相当（`npm ci`＋`npm run build` 163 ページ、`tests/test_site_build.py` 15 件 OK）。
- omc: 実行した（1.27.2、手元。CI ではない）。Rumoca・FMPy・SUNDIALS は未実行（Rumoca は再計算が記録の値に一致したまで）。
- CI: S178 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- L3-9 の履歴と根の見落としの理由（CVODE の内部）。
- 手引きの「DASPK2.0」と DDASKR の元の版の関係（【未確認】のまま）。
- L1-5 の「5e-7 K²」の見積もり。
- euler の統計の重複を上流に報告するか（候補 9、送らない）。
