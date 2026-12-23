# S195 `open-causes-round2-audit`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s195-open-causes-round2-audit` |
| worktree | `.git-worktree/s195-open-causes-round2-audit` |
| Phase | 保守（S194 が解いた文の独立の監査） |
| セッション文書 | `doc/sessions/S195-open-causes-round2-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

S194 が実験で解いてページに書いた 22 文を、別の書き方（Python）と回し直し・対照（omc）で独立に監査する。同じ数字が出ても結論が正しい証拠にならないので、実験が競う説明を見分けているか、文が試した範囲を超えていないか、原因の向きが合っているかを見る。確認した誤りは、先に失敗する試験で再現してから、ページを最小に直す。

## 決めたこと

- 手元の omc は 1.28.0-dev.beta.2。教材と CI の 1.27.2 は導入されておらず、再実行していない。omc の結果には版を書き、1.27.2 の読者向けの注意は弱めていない（既定で進めた）。
- 範囲の言い過ぎは、試した範囲の言葉に弱める。実験が見分けていない結論は弱める。足した実験は `data/open-causes-2026-12b-audit/` に CSV と来歴を置く。S194 の CSV は、単位の誤りがある `direct_vs_cg.csv` だけ作り直した（列名 `*_madds`）。
- 4000 字のページが 2 つ（`l2-10-sparse-krylov`・`l2-2-dormand-prince`）は、重複する文だけを削った（監査報告 §2）。
- 時間の測定（`parallel_load.csv`）は記録で、試験は定数と比べない。

## やったこと

- 監査報告 `doc/audit/2026-12-23-open-causes-round2.md`（22 文の分類、指摘 10 件、手元で確かめなかったこと）。
- 独立の再実験: `src/Python/solvers/audit2_solvers.py`、`src/Python/optimization/audit2_opt.py`、`src/Modelica/open-causes-2026-12b/audit_omc_s195.py`。標準ライブラリだけ。
- ページ 9 本（`solvers/{l2-10,l2-8,l2-2,l3-10,l3-11}`、`optimization/{l2-10,l1-13,l2-5,l1-11}`）、S194 の試験とデータの README、台帳の 11 行。
- 試験 `tests/test_open_causes_2026_12b_audit.py`（`tests/validation_groups.json` の core に登録）。

## 検証

- 新しい試験 36 件（`tests.test_open_causes_2026_12b_audit`）。直す前の `main` のページに当てると 9 件が落ち、さらに 1 件がエラー（データ未生成）になった。直した後は S194 の試験（76 件）と合わせて 112 件 OK、SKIP 0、約 7 s。
- omc（1.28.0-dev.beta.2）: S194 の構成を `ls`・`override`・`gbode`・`accept`・`init`・`optimize`・`fmu`・`threads` の 8 部分で回し直し、CSV は S194 と全行一致（`-jacobianThreads` は実行体の `-help` に無く、S194 と同じ）。対照の追加は `audit_omc_s195.py` の 1 回（`ls_other_solvers.csv` 24 行、`gbm_default.csv` 4 行）。omc を呼んだ回数は、ランナー 6 回と監査の 1 回の計 7 回（モデルのビルドと実行体は各回で複数）。試験は omc を呼ばない。
- 手元の CPU は、実行の前に idle 40 % 以上・使える RAM 2000 MB 以上を確かめた。重い 2 つ（並列の記録とベイズの被覆）は 1 つずつ回した。
- `validate_all.py`（core 全体。main の 5d67f3c を含む状態（main は切った後に進んでおらず、merge は不要））: PASS=1369 FAIL=0 SKIP=0（1367 s）。
- ページの字数（`prose_chars`、上限 4000）: `solvers/l2-10` 3991→3987、`l2-8` →3563、`l2-2` 3984→3999、`l3-10` →3256、`l3-11` →3558、`optimization/l2-10` →3697、`l1-13` →3481、`l2-5` →3998、`l1-11` →3929。
- `check_docs.py`: スライド OK、リンク 文書 769 件・相対リンク 1904 件・切れ 0 件。`validate_repository.py`: 0 エラー。`build_figures.py --check`: 46 モジュール・491 ファイル・差 0・エラー 0。`build_slides.py`: 36 章・489 枚（差なし）。`build_catalog.py build`: 差なし。サイト: `npm ci` と `npm run build` が成功、`tests.test_site_build` 15 件 OK。manifest と漏洩検査は下に書く。
- CI: S195 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- omc 1.27.2 での再実行（導入されていない）。`objective=`・`-jacobianThreads`・`-ls=umfpack` は 1.28.0-dev だけの結果。
- 事前分布から真値を引く被覆は tau = 1 だけ（tau 3・10 は真値が桁外れで MAP の探索が壊れる）。
- 並列の遅れの原因（VM の CPU の構造）は未解明のまま。負荷を記録して 4 回測り直して 1.1〜1.4 倍。
- 最適化 L1-4 の勾配の誤差の範囲（20 通りで 7e-3〜83）は、ページが 3995 字で足していない。
- 判断が要る事項は `doc/sessions/S195-open-causes-round2-audit/解説書.md` の「次回」。
