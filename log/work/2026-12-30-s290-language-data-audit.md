# S290 `language-data-audit`

| | |
| --- | --- |
| 日付 | 2026-12-30 |
| ブランチ | `feature/s290-language-data-audit` |
| worktree | `.git-worktree/s290-language-data-audit` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S290-language-data-audit/` |
| セッション記録 | 親が `log/sessions/` に入れる |
| CI | S290 自身の CI は、マージ後に親が確かめる（マージ後の run の ID） |

## 依頼

言語の資料の `data` の 3 ページ（L1-7・L2-11・L3-3）を、書き手の計算を使わずに独立に監査し、確認できた指摘だけを直す。書き手の試験と別の試験を足す。

## 決めたこと

- 読み手と厳密解を `data/language-data-audit-2026-12/indep_data.py`（標準ライブラリだけ）に別に書き、`.mat` の向きは保存の寸法と中身で決める。
- 手元の omc は 3 プロセス（31 + 3 回の simulate）。試し 1 回は記述の誤りで直した。omc の実験の合計は 8 回の枠の内。
- `NODE_TOL` は変えない（遅れ・早まりは行の照合だけでは通るが、`T` の照合が約 3e-5 s から止める）。判断は持ち主に回す。
- L3-3 の 1.27.2 の文（S288 が入れた run 52575472434）は、main を取り込んだあとに写しの行と照合した。誤りは無く、直していない。

## やったこと

- 指摘 6 件（`doc/audit/2026-12-30-language-data-pages.md`）。ページ 3 枚、`data_io.table_y`（後の枝）、書き手の試験 `test_language_data.py`（2 か所）、台帳 [1300] の注（`book/references.md`・`doc/research/sources-book.json`）を直した。
- 新しい `tests/test_language_data_audit.py`（49 件）と `tests/validation_groups.json` の登録、`data/language-data-audit-2026-12/`（独立の読み手・omc の探り 2 本と要約 2 本・記録 json 2 つ・`ext/` の探りのモデル 3 本・仕様の引用 39 行と照合の道具）。
- 独立の計算で合った量: L1-7 約 30（`ResultRoom` と `ThermoWhen` の全部の行・入切 7 回・行数・csv と mat の差・1.27.2 の写し）、L2-11 約 65（10 の組の誤差・事象・刻み・失敗、外挿 12 通り、壊した表 4、書式）、L3-3 と演習 約 25（3 つの探り、仕様の引用 39 行、演習 9 問）。合わなかったのは 3（「1000 s」、転置の言い方、`table_y`）。
- 字数: L1-7 3978、L2-11 4000、L3-3 3999（`prose_chars`。上限 4000）。
- yomiyasu: `doc/yomiyasu/2026-12-30-S290-language-data-audit.md`。足した文が増やした候補 2 件を直した。

## 検証

- 新しい試験 `tests.test_language_data_audit` 49 件 OK。書き手の試験 `test_language_data`・`test_language_data_nodes`・`test_language_ext` 合計 137 件 OK（取り込み後も）、`test_language_regress` 41 件 OK、`test_site_build` 18 件 OK。
- 直す前に落ちることを確かめた試験: 100 s、転置の言い方、一定の補間の外挿の文、`table_y`、L3-3 の文の 5 件。
- `check_docs.py`: 文書 1178 件 / 相対リンク 2471 件 / 切れ 0 件。`validate_repository.py`: 0 件。`build_figures.py --check`: 67 モジュール・710 ファイル・差 0・エラー 0。`build_slides.py`: 36 章 489 枚（差なし）。
- サイト: `npm ci` と `npm run build`（255 ページ）。`ASTRO_TELEMETRY_DISABLED=1`（mise なしの手順）。
- 漏洩検査: 差分と新しいファイルでログイン名・ホスト名・トークン・メールの形・金額の語は 0 件。途中で `omc_probes_a.json` の omc のメッセージに手元の絶対パスが入っていたのを `summarize_a.py` で `~/` に直し、サイトの試験（`test_site_build`）が検知することも確かめた。`git log main..HEAD --format=%ae` は noreply だけ。
- core 全体（`scripts/validate_all.py`）: 4005 件 PASS、FAIL 0、SKIP 0（main の bf2279aa = S288 まで取り込んだ木、約 25 分）。そのあと main が 65d598d9（S289）に進んだので取り込み、core の全体は回し直していない。代わりに取り込み後の木で `test_language_*` 全部（1260 件）と `test_ci_run_numbers`・`test_curriculum_gaps`・`test_entry_docs_counts`・`test_references_status`・`test_deep_dive_shape`・`test_cards`・`test_marimo_dd_language`（141 件）・`test_site_build`（18 件）が OK。`refresh_regress.py` は差分なし（言語の run 19、写し 16 ファイル 2063 行、omc の呼び出し 265、記録の照合 942 のまま。L3-6・S287 の文書・`test_language_regress` の等号は直す必要なし）。
- 未実行: 手元に omc 1.27.2 は無いので、外挿 4×3 や外部関数の探りの 1.27.2 での値は未実行（CI の run も未実行）。

## 残したこと

- `NODE_TOL` を 1e-6 s に狭めるか（既定は変えない）。
- 滑らかな補間と `LastTwoPoints` の 45 度・1650 W の理由（確かめていない）。
- 最初の行より前の外挿（一定の補間）は omc で確かめていない（`table_y` の docstring に書いた）。
- 親の確認: CI の結果（マージ後）、`refresh_regress.py` は回していない（`_dd_language.py`・`ci_runs.csv`・`data/language-ci-1272/` を変えていないため。`test_language_regress` は通った）。
- 親の確認（2026-12-30、統合の前）: `data_io.py` の `table_y` の全体と差分、`tests/test_language_data.py` の差分、L2-11 の直した行を読んだ。**`table_y` の直しは、CI の必須の照合に届かない**: 変わったのは「一定の補間で、表の最後の行より後」の枝だけで、STRICT が動かす一定の補間の場合（`constant`）は終了が 18000 s = 表の最後の行なので、この枝を通らない（仮に丸めで 18000 s を 1e-10 s 超えても、直線の傾きとの積は許容 1e-9 より 5 桁小さい）。直しの向きは、親が覚えている MSL の説明（`LastTwoPoints` は、`LinearSegments` と `ConstantSegments` では最初または最後の 2 点を通る直線）と合う。**その説明は「最初の 2 点」も直線と言うので、ワーカーが変えなかった「一定の補間で、表の最初の行より前は定数」の枝は、MSL の説明と合わない疑いが残る**（omc で確かめていない。今の記録と照合はこの枝を通らない。持ち主の判断待ちに入れる）。書き手の試験の変更 2 か所は、誤り（1000 s）と消えた【未確認】の文を固定していた針の差し替えで、見張りを弱めていない。`.github/`・`src/marimo/`・`omc_run.py` は変わっていない。台帳は 764 件のままで [1300] の題と注だけ。字数は L1-7 3978・L2-11 **4000（余り 0）**・L3-3 **3999（余り 1）**。親が回した試験: `test_language_data_audit`・`test_language_data`・`test_language_data_nodes`・`test_language_ext`・`test_language_regress`・`test_marimo_dd_language`・`test_ci_run_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_references_status`・`test_tooling` は 337 件 OK。監査の記録のフォルダに家のパスが無いことを確かめた（当たるのは伏せる正規表現の 1 行だけ）。core の全体は、ワーカーが main bf2279aa を取り込んだ木で PASS 4005・FAIL 0・SKIP 0（65d598d9 の取り込みのあとは回していない。CI に回す）。この記録の下の行は「`refresh_regress.py` は回していない」と書くが、ワーカーの報告は「取り込みのあとに回して差分なし」と言う（親は回していない。`test_language_regress` が通ることで足りる）。L1-7・L3-3 の差分、監査の文書、独立の計算、手元の実験の記録（`.mat` の寸法、外部関数の `int` への切り捨て、滑らかな補間の 45 度・1650 W）、試験 49 件の中身は読んでいない。ワーカーの逸脱（標準入力の Python を 2 回打った。1 回は拒否、1 回は前の段が失敗して実行されず）は報告のとおり。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。
