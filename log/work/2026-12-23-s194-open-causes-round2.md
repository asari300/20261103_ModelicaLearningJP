# S194 `open-causes-round2`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s194-open-causes-round2` |
| worktree | `.git-worktree/s194-open-causes-round2` |
| Phase | 保守（掘り下げ資料の「未確認」を実験で減らす） |
| セッション文書 | `doc/sessions/S194-open-causes-round2/` |
| セッション記録 | 親が `log/sessions/` に置く |
| CI | S194 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く） |

## 依頼

S172 の台帳が (u) とした 46 文（`book/deep-dive/{solvers,optimization}`・付録・`book/start/browser.md` の「理由は調べていません」など）を、仮説 2 つ以上と 1 変数だけ変える対照のある実験で切り分ける。乱数は 10 種以上。解いた・試したが未解明・手元では不可のどれかにし、ページを実験に基づく、条件つきの文に直す。

## 決めたこと

- 手元の omc は 1.28.0-dev.beta.2+cmake で、1.27.2 ではない（dpkg の記録では S178 のあとに入れ替わっていた）。1.27.2 は再実行できない。ページの既存の Chain の行（dassl 147 / 178 / 20、gbode esdirk4 64 / 527 / 5、radauIIA3 74 / 339 / 5）が 1.28.0-dev でも同じになることを対照にし、omc の結果には版を書いた。版の違いが原因かもしれない結果（`objective=`、`-jacobianThreads`、`-ls=umfpack`）は、上流の候補 10〜12 に記録だけした（送らない）。
- 順序の記録: 先に実験を回し、ページを直し、そのあとに試験を書いた（約束は試験が先）。試験を新しい試験として直す前の `main` のページに当てると、72 件のうち 20 件が落ちる（再現）ことを確かめた。
- 手元で切れない 19 文は (d) へ移し、理由を 1 行ずつ台帳に書いた。商用ツール・Java・一次資料の取得・Rumoca／SciPy を動かさない条件。
- 時間の測定（並列、CPU の速さ）は記録で、試験は定数と比べない。

## やったこと

- 実験: `src/Python/optimization/open_causes2_opt.py`（区間の分解、前線のべき、被覆の繰り返し、尾根の提案幅、切り替えの誤差、公称値の鈍感さ）、`src/Python/solvers/open_causes2_solvers.py`（見積もりの比、基準の次数、Newton の打ち切り、並列の記録、帯 Cholesky と CG、BDF の次数）、`src/Modelica/open-causes-2026-12b/`（`OpenCauses.mo`、`OptimalCauses.mo`、`refresh_open_causes_2026_12b.py`）。
- データ: `data/open-causes-2026-12b/`（CSV 23 本、`provenance.json`、`README.md`）。
- 試験: `tests/test_open_causes_2026_12b.py`（72 件、core）。`tests/validation_groups.json` に登録。`tests/opt_ex_l3.py` の FACT（L3-4-1）を、消した文の確認から 1.28.0-dev の確認に変えた。
- ページ: 19 ページ（最適化 10、ソルバー 9）、演習 `optimization/exercises/l3.md` の L3-4-1（問と答の (c)）、ノート `src/marimo/dd_optimization_experiment_design.py`・`dd_optimization_validate.py` の 2 文。
- 台帳: `doc/audit/2026-12-23-s172-unknowns-ledger.md`（件数の表、解いた 22 行、(d) へ 19 行、未解明 5 行）。上流の候補: `doc/reports/2026-12-17-upstream-candidates.md` に 10〜12 を足した。
- 字数（`prose_chars`、変更前 → 変更後）: 最適化 l1-11 3857→3921、l1-12 3786→3786、l1-13 3274→3439、l1-4 3998→3995、l1-7 3931→3982、l2-10 3520→3607、l2-5 3999→3999、l3-1 3902→3998、l3-2 3811→3837、l3-4 3997→3989。ソルバー l1-4 3328→3472、l1-8 3960→3998、l1-9 3999→3999、l2-10 3791→3999、l2-11 3998→3996、l2-2 3977→3984、l2-8 3563→3563、l3-10 3109→3179、l3-11 3275→3478。上限 4000 を超えたページは無い。
- omc の実行: スクリプトの実行は gbode 1 回、init 2 回、override 1 回、optimize 約 4 回、ls 2 回、accept 1 回、threads 3 回、fmu 1 回（FMU のビルド 8 回、45 s）。1 つずつ順に動かした（並列なし）。部ごとの時間は測っていない。

## 差し戻し（親の確認）への対応

- 前提: 手元の omc は今日 14:48 JST の `apt upgrade` で 1.27.2 から 1.28.0-dev.beta.2 に替わった。教材と CI が固定する版は 1.27.2。omc を入れ直す・戻す操作はしていない。
- L3-4 の警告を戻した: 「この教材が固定する 1.27.2 では、`objective=` の式が問題に入っていないように見えます。Optimica の形の結果を、最適解として使わないでください。」を本文に置き、1.28.0-dev.beta.2 の結果は版の違いと読める話として続けた（1.27.2 での再実行は未）。字数は 3989 → 3996。足りない分は、同じページの重複（表の 2 行と同じ「`objective=x2` も結果は同じ」の文）を削って収めた。演習 L3-4-1 の解答、`tests/opt_ex_l3.py` の FACT、`tests/test_open_causes_2026_12b.py`（警告の文が消えたら落ちる検査）を同じ言い方に合わせた。
- omc を使った文を、(i) 1.27.2 の記録と同じ数字になる対照があるもの、(ii) 1.28.0-dev でしか確かめていないものに分けた。(ii) は、文の主語に版を書いた。
  - (i) `objective=`（L3-4）: 1.28.0-dev の `isMayer` の形の Ipopt の目的関数（-0.5578、np=3 で -0.5735）は、1.27.2 のページの記録と同じ。同じ手順で `objective=` だけが 1.27.2 で 0.0000 のまま。版による差は `objective=` の扱いに限ると言える。
  - (i)（一部）gbode の 10 通り（L1-8・L2-11）: Chain の 1e-6 の行（dassl 147/178/20、esdirk4 64/527/5、radauIIA3 74/339/5）は 1.27.2 のページと一致。残りの 9 通りは (ii)。
  - (i)（一部）`-override` の規則（L3-1）: 1.27.2 のページの観察（`a`・`g = 2e` は変えられる、`e`・`f` は変えられない）は 17 通りの表と一致。規則そのものは (ii)。
  - (i)（一部）FMU の 8 本（L3-2）: 1.27.2 の記録の「Function not implemented」は、1.28.0-dev の実行体の文言と同じ。8 本の宣言は (ii)。
  - (ii) `-ls` の範囲と `-ls=umfpack` の失敗（L2-10）、初期化の 120 通り（L1-9）、`acceptable_iter` の既定 15（L1-12）、`-jacobianThreads`（L3-11）。ページの文を「omc 1.28.0-dev.beta.2 では…」と書き直した（初期化と `acceptable_iter` は出典の【未確認】の行に、1.27.2 は未確認と書いている）。
  - `-ls` の「既定で Klu が選ばれ、手引きの LAPACK と違う」は、版の違いかどうかも (ii) で、「手引きと違いました」とだけ書いた。

## 検証

- 新しい試験: 73 件成功（約 4 秒）。直す前の `main` のページに当てると 20 件が落ちる。
- 関連する既存の試験 592 件のうち、直す前に落ちたのは 3 件（出典の【未確認】の行の消去 2 ページ、演習 L3-4-1 の FACT と数字）。直して全件成功。
- core `validate_all.py`: PASS 1330 / FAIL 0 / SKIP 0（差し戻しのあとの再実行。新しい試験 73 件を含む。最初の実行は 1329）
- `check_docs.py`: デッキ OK（S194 を含む）、リンク 1900 件中の切れ 0 件
- `validate_repository.py`: 0 error
- `build_figures.py --check`: 46 モジュール、491 ファイル、差 0、エラー 0
- `build_slides.py`（36 章 489 枚）/ `build_catalog.py build`: `slides/`・`catalog/` に差なし
- site（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci` と `npm run build`）: 164 ページ、`tests/test_site_build.py` 15 件成功
- marimo（変えたノート 2 本）: S183 の worktree の `.venv-marimo`・`.venv-browser` を借りた（新しく入れていない）。`marimo check` は指摘 0、スクリプト実行は 2 本とも終了コード 0、`scripts/marimo_browser_check.py`（`--skip-label omc`）は部品 14 すべてで出力が変わり、不具合 0。
- ステージした差分の漏洩検査: 0 件（ログイン名・メール・トークン・`/home/`・ホスト名・課金に関する語）。`git log main..HEAD --format=%ae` は noreply のみ

## 残したこと

- 1.27.2 での再実行（`objective=`、`-jacobianThreads`、`-ls=umfpack`）。
- 並列で 1 つの仕事が遅くなる原因（VM の下で CPU の構造が見えない）。
- `isValueChangeable` のソースでの条件の網羅。
- 帯 Cholesky と CG の比較に、並べ替えと前処理を入れること。
