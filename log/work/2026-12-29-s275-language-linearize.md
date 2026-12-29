# S275 `language-linearize`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s275-language-linearize` |
| worktree | `.git-worktree/s275-language-linearize` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S275-language-linearize/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

言語の資料に、新しい持ち分 `analysis` として L1-6「linearize と状態空間の入口」と L2-10「極・固有値・伝達関数」を書く。小さな熱のモデルを omc の `linearize` に掛けて A・B・C・D を取り、手計算の行列と照合する。PID は自前で書く（MSL の PID は使わない）。極と安定を A から読み、伝達関数とステップ応答を標準ライブラリだけの Python で求めて omc の時間応答と合わせる。ノート・演習・試験・記録・共有の文書の行も足す。

## 決めたこと

- MSL の PID を使わず、PID は式で書く（選択肢 a）。MSL の PID だと行列の要素を手で確かめられず、07 章の MSL の見張り（`tests/test_ch07_msl_usage.py`・`tests/test_hvac_hx.py`）を弱めずに済ませるため。
- 偏差の形（T は室温から外気温を引いた値）で書き、A・B を 1 つの係数で手計算できるようにした。
- `linearize` は `--linearizationDumpLanguage=modelica` を毎回渡す。1.27 の手引きで既定が `none` と書かれているため。
- 1.27.2 の必須は、式と変数の数、状態の時間応答の誤差（手計算の伝達関数のステップ応答・RK4）だけ。`linearize` の結果は `LANG-DIAG` に出すだけで落とさない。新しいモデルは 1.27.2 では未実行。
- omc の呼び出しは 10 回。`simulate` と `linearize` は 1 回の呼び出しにまとめ、同じモデル・同じ引数を 2 度動かさない。
- `src/Python/language/omc_run.py` に `linearize_at` を足した。既存の呼び出しの `.mos` は変えない（試験で確認）。
- ユーザーの判断は貯めて既定で進めた（解説書の「次回」）。

## やったこと

- モデル 7 本 `src/Modelica/language-experiments/analysis/Lin*.mo`、記録の作り直し `refresh_language_analysis.py`、記録 `data/language-analysis/`（CSV 6・JSON 3）。
- `src/Python/language/analysis.py`（行列・特性多項式・根・伝達関数・ステップ応答・RK4・`linearized_model.mo` の読み出し）。
- ページ `l1-6-linearize.md`（字数 3335）・`l2-10-poles-tf.md`（字数 3126）、演習 `exercises/analysis.md`（6 問）。
- ノート `src/marimo/dd_language_analysis.py` と `_dd_language.py` の節。STRICT の omc のセルを 1 つ足した。
- 出典 [1252]（`ommatlab.html` の Linearization の項）を `book/references.md`・`doc/research/sources-book.json` に足した。[1227]・[1215] は再利用。
- 共有の文書の行（入口・README・FILES・HANDOFF・STATUS・rebuild・sessions・coverage の L26・`src/marimo/README.md`・試験の数）。
- yomiyasu の記録 `doc/yomiyasu/2026-12-29-S275-language-linearize.md`（読点 14 か所）。

## 検証

- 実行した（手元の omc 1.28.0-dev.beta.2）: 7 モデルの検査・実行・`linearize`。手計算の行列との差は A で最大 3.1e-10、要素ごとの相対差は既定で 9.3e-6 以内、記号の線形化で 1.8e-16。
- 実行した（STRICT のノート、手元の omc）: `dd.analysis_live_all()` は omc 10 回で約 37.5 s、ノート全体は約 40.9 s、34 件の照合・失敗 0。
- 未実行: omc 1.27.2（CI）。新しいモデルの 1.27.2 の結果は無い。最初の CI で、先頭の未束縛の `input` が `start` の値で保たれるかが初めて分かる。CI の run の ID: S275 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: L1-6 の前半（1 室・2 室・PID の行列の表まで）と L2-10 の極の節・表を読んだ。`omc_run.py` の差分（`run_language_model` に引数 `linearize_at=None` を足した 12 行。None のときの `.mos` と返り値は前のまま）と、数え直しの試験の差分（ノート 83 → 84、掘り下げ 47 → 48）を読んだ。**親が手で計算し直したもの**（g = G/C = 1e-4、b = Qmax/C = 3e-3）: P の A = −(g + b Kp) = −7e-4、PI の b Ki = 6e-7、PID の 1 行目 −(g + b (Kp + Kd/Tf)) = −3.7e-3 と −b Kd/Tf = −3e-3。2 室の特性方程式 s² + 8.2e-4 s + 7.6e-8 = 0 の判別式 3.684e-7、根 −1.0652e-4 と −7.1348e-4。PI（Kp = 0.2）の極 −3.5e-4 ± 6.910e-4 j、wn = 7.746e-4、減衰比 0.452。Kp = 0.5 の極 −6.0e-4 と −1.0e-3、Kp = 1.0 の遅い極 −2.0743e-4。どれもページと合う。モデルに `Modelica.` の名前は無い。台帳の新規は [1252]。字数は 3335・3126。親が回した試験: `test_language_analysis`・`test_marimo_dd_language`・`test_marimo_prose_numbers`・`test_fix_propagation_notebooks`・`test_entry_docs_counts`・`test_references_status`・`test_deep_dive_shape`・`test_ch07_msl_usage`・`test_hvac_hx`・`test_language_annot`・`test_language_documentation`・`test_language_events_sm`・`test_language_diag_init`・`test_tooling`・`test_cards` は 448 件 OK。omc の行列との差（3.1e-10、9.3e-6、1.8e-16）、放射の室の A、ステップ応答の誤差、L1-6 の後半、L2-10 の伝達関数の節、演習、試験 66 件の中身は読んでおらず、数え直していない。**core の全体は、ワーカーが main 410d6efb の前の取り込みのあとに回して PASS 3542・FAIL 0・SKIP 0。そのあと main を 2 回取り込み、core は回していない**（CI に回す）。`build_figures.py --check`・`build_slides.py`・`build_catalog.py` は未実行（章とカタログは触っていない。図の検査は core の `test_book_figures` が通っている）。新しい 7 モデルは 1.27.2 で未実行で、`linearize` の結果は CI では記録するだけ。ワーカーの報告のとおり、自動モードに 1 回止められた（まだ回していない漏洩検査の結果を作業記録に先に書くスクリプト。検査を回してから書き直している）。中身の無い標準入力の Python 1 回も報告のとおり。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。
- 試験: `tests/test_language_analysis.py` 66 件（omc なし。代役の結果で STRICT の照合も動かす）。あわせて entry_docs_counts・fix_propagation_notebooks・marimo_prose_numbers・marimo_dd_language・deep_dive_shape・curriculum_gaps が通った。`tests.marimo_strict` 8 件通った（約 78 s）。`marimo check` と、ノートのスクリプト実行は終了コード 0。
- core（`scripts/validate_all.py`、main 7fc973fd を取り込んだ状態）: CORE PASS=3542 FAIL=0 SKIP=0（1638 s）。そのあと main 410d6efb を取り込み直し、関係する試験 245 件（件数・ノート・形・参照・言語の試験・サイト・`test_language_events_sm`）が通った。core は取り込み直しのあとは回していない。
- サイト: `npm ci` と `astro build` で 245 ページ、`tests/test_site_build.py` 18 件が通った。
- `check_docs.py`: スライド OK、リンク 文書 1128 件 / 相対リンク 2393 件 / 切れ 0 件。
- 差分（main..HEAD）の漏洩検査: 絶対パス 1 件（自分の試験が「絶対パスが無い」ことを確かめる行で、実際の経路ではない）、ログイン名・ホスト名・トークン・個人のメール・課金の語は 0 件（語そのものはここに書かない）。`git log main..HEAD --format=%ae` は noreply だけ。
- セッション記録の `--check`: 親が行う。

## 残したこと

- 判断を貯めた事項は解説書の「次回」に 1 件 1 行で書いた。
- 既定の線形化の誤差の方式（数値微分に見えるが未確認）。
- 1.27.2 での `linearize` の値・ファイルの形・状態の並び。
- 手元の omc を 1.28.0-dev から 1.27.2 に揃えた確認はしていない。
