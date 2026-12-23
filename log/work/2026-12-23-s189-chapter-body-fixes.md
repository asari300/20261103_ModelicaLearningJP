# S189 `chapter-body-fixes`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s189-chapter-body-fixes` |
| worktree | `.git-worktree/s189-chapter-body-fixes` |
| Phase | 保守（章の本文と演習の整合） |
| セッション文書 | `doc/sessions/S189-chapter-body-fixes/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

章の演習の監査 3 本（`doc/audit/2026-12-23-chapter-exercises-{a,b,c}.md`）が見つけた章の本文の誤りの候補 8 件を、1 件ずつ失敗する試験で再現してから、最小の変更で直す。字数の上限を超えている章は 1 字も増やさない。演習側の小さな残り 1 件（20 章のヒントの「原理の節」）も確かめる。

## 決めたこと

- 8 件とも再現した（誤りでなかった件は 0）。試験は `tests/test_chapter_fixes_2026_12.py`（core、26 件、標準ライブラリだけ、約 0.1 秒）。直す前に 18 件が落ちた。落ちなかった 8 件は、再計算した事実の側（8 章の記録、指数 1.952、cargo のソースの数、`decode_dpt9`、192 kJ など）。
- 字数は `doc/sessions/S047-book-plan/inventory.py` の「字」で数えた（表とコードを除く。監査報告の 8456 字・6718 字はファイル全体の文字数で別の数え方）。型の上限は `doc/plan/book.md`（08 B 4000、09 A 5000、11 A 5000、16 B 4000、20 B 4000、23 C 3500、31 B 4000、33 A 5000）。監査報告が 31 章を C と書いたのは誤りで、B。8 章すべて、直す前の字を超えない（試験 `CharacterCeiling`）。
- 4 件目（16 章）: 12 s・2.9 s・10.2 s は、モデル（SimpleHouse、PlugFlowPipe、SimpleRoomOneElement）・期間（1 日、1000 s、1 年）・機械（CI、手元）が違う。1 つの式には入れず、本文を「記録は 3 件あるが条件が違う」にした。`fig_catalog_matrix.T_RUN` は `{'buildings': 12.0}` のまま（コメントだけ足した）。図のモジュールの主張「15 件中 1 件」は「`t_run` を使える候補」として残した。
- 8 件目（33 章）: 演習 33 の直した解答にそろえた（99 kJ = 雑音の -93 kJ + ずれの 192 kJ、雑音の 1.1 倍）。`fig_identification` の `bal_g101_sigma` が同じ取り違え（残差そのものを雑音で割る）を持つので、真の G の残差からの動きで割るように直した（0.6 → 1.1、`bal_g110_sigma` は 11 のまま）。CSV と図は変わらない。
- 6 件目（23 章）: 自分で `cargo test --manifest-path src/Rust/fmi-feedthrough/Cargo.toml --locked --offline -j 2` を 1 回実行した（cargo 1.99.1。モック 2+1+4 の 7 件成功、実 FMU の 1 件は ignore）。実 FMU の試験は手元では未実行のまま書いた。
- 差し戻し（親の確認）: 初稿の 23 章は後始末の 4 件を「CI の記録は無い」と書いたが、誤りだった。CI の `rust` ジョブは `tests/fmi_shutdown.rs` も回す。自分で `gh run view 51244138043 --job 158287463918 --log` を 1 回読み（ログのファイルに落として Read。grep で絞らず）、`fmi_reference.rs` 2 件成功・1 件 ignore、`fmi_shutdown.rs` 4 件成功、`nan_output.rs` 1 件成功、実 FMU の step で `fmi_reference.rs` 1 件成功を確かめた。`data/chapter-fixes-2026-12/ci_rust_job_tests.csv` に写し、章・図解・ノート・演習 23 の 5 か所を直した。「モック FMU の試験 3 件」は `fmi_reference.rs` 2 件 + `nan_output.rs` 1 件で、CSV と合う。教訓: 「記録が無い」と書く前に記録を探す。ほかの 7 件に新しく書いた「記録に無い」「未実行」を見直した（残るのは 16 章の 8.48 s の内訳と 33 の確認だけ）。

## 8 件の前 → 後

| # | 章 | 前 → 後 | 先に落とした試験（クラス） |
| --- | --- | --- | --- |
| 1 | 08 | 「記録に無く【未確認】」→ dassl・1e-6・500 区間（run 48304977822） | `SolverOptionsRecorded` |
| 2 | 09 | 「f の変化を無視した別の見積もり」→ f ∝ Re^(-1/4) を含む、局所の指数 約 1.95 | `ExponentOfFlow` |
| 3 | 11 | 「14.62（09 章）」→「14.6223（09 章の解）」（Re 372354・611.8 kW と合う） | `RowOfTheTable` |
| 4 | 16 | 「12 s だけ」「`STATUS.md:14`」「15 件中 1 件」→ 3 件・条件が違う・`STATUS.md:16`・「使える候補は 15 件中 1 件」 | `RecordedRunTimes` |
| 5 | 20 | 「残る 9 個は既定の false」→ `maxOutputDerivativeOrder` は整数で 0、ほか 8 個が false。演習 20 のヒントの節名 | `MaxOutputDerivativeOrder` |
| 6 | 23 | 「手元の cargo は未実行」→ 手元でモック 7 件成功・1 件 ignore、実 FMU の試験は未実行 | `CargoRunOnThisMachine` |
| 7 | 31 | 「`decode_dpt9` は弾かない」→ 「`decode_dpt9` を通して受信側で先に弾く」 | `DecodeDpt9` |
| 8 | 33 | 「雑音の 0.6 倍で見つからず」→ 動き 192 kJ は雑音の 1.1 倍で見分けにくい | `ResidualOfTheBalance` |

## 字数（前 → 後、上限）

| 章 | 前 | 後 | 上限 | 削った文 |
| --- | --- | --- | --- | --- |
| 08 | 6523 | 6511 | 4000 | 制約の【未確認】行の「CI の `SpringMass`・`HeatCapacity` を出した積分法・許容誤差・出力間隔。」（本文に移した） |
| 09 | 4950 | 4948 | 5000 | 「3.87 倍程度になります」の繰り返し |
| 11 | 6119 | 6102 | 5000 | 表の前の「（Python の計算、手元で実行）」（直後の段落に同じ区分がある） |
| 16 | 4537 | 4537 | 4000 | 「表の版と CI の版は別である。」、「この表の欄で CI 実行は Buildings と MSL の 2 件、13 件は未実行である。」（原理と制約の行に同じ数がある）、「つまり」 |
| 20 | 3979 | 3979 | 4000 | 実行の節の「ソースの XML と `build.py` を読むだけで、FMU は作らず動かさない。」（冒頭と結果の区分に同じ内容がある） |
| 23 | 3495 | 3491 | 3500 | 「`t=1 output=2` は S009 の手元の記録で、ログに無い。」（結果の区分の表に同じ注がある）、「Python は `finally`、Rust は `Drop` で片付ける。」（直前の表の「終了」の行と同じ） |
| 31 | 3935 | 3932 | 4000 | なし（直しが -3 字） |
| 33 | 5758 | 5747 | 5000 | 構成図の下の「測定から g、G、C を求め、求めたパラメータで感度と残差を調べる。雑音を変えた繰り返しが不確かさを与える。」（図の矢印と同じ） |

表も含めた字数（`s189_count.py` の「表込み」）とファイル全体の文字数も、どの章も増えていない。11・16・23・33 章の表の直しは、削った文で相殺した。

## やったこと

- 本文: `book/chapters/` の 08・09・11・16・20・23・31・33 章。演習: `book/exercises/20-fmi.md`（ヒントの節名）、`23-rust.md`（問題 5(c)）。用語集: 保存則の残差。
- 波及（同じ古い言い方の写し）: 図解 4 枚（08・16・23・33 の `.src.html` と、`mise run explainers:build` 相当で作った `.html`）、ノート 5 本（08・16・17・23・33）、掘り下げ資料の最適化 L1-11・索引・L3-1、`slides/chapters/` の 8 章（`build_slides.py`）。
- 図のモジュール: `src/Python/figures/fig_identification.py`（`bal_g101_sigma`・`bal_g110_sigma`）、`fig_fmu_anatomy.py`（章の主張の文）、`fig_catalog_matrix.py`（コメントだけ）。`build_figures.py --check` は差 0。
- 試験: `tests/test_chapter_fixes_2026_12.py`（新規、`tests/validation_groups.json` に登録）。`tests/test_marimo_prose_numbers.py` の STALE に 6 行。
- 記録: `data/chapter-fixes-2026-12/`（CI ログの `simulationOptions` の写し 3 行、provenance つき）。
- 文書: `doc/sessions/S189-chapter-body-fixes/`、`doc/yomiyasu/2026-12-23-S189-chapter-body-fixes.md`、索引 3 つ（`doc/sessions/README.md`、`doc/plan/rebuild.md`、`doc/yomiyasu/README.md`）。

## 検証

- `tests/test_chapter_fixes_2026_12.py`: 28 件 OK（実行した、手元）。初稿の直す前は 26 件中 18 件が落ちた。差し戻しで足した 2 件は、章を直した後に書いた（落ちるところは見ていない）。
- `validate_all.py`（core）: PASS=1206 FAIL=0 SKIP=0（実行した、手元、差し戻し後の再実行、約 10 分。マージ前の main は 0e1cb67 のまま）
- `build_figures.py --check`: 46 モジュール、491 ファイル、差 0、エラー 0。
- `build_slides.py`: 36 章 489 枚。差は 8 章分だけ。`build_catalog.py build`: `catalog/` に差なし。`validate_repository.py`: 0 error。
- site: `ASTRO_TELEMETRY_DISABLED=1` で `npm ci` と `npm run build`（164 ページ）、`tests/test_site_build.py` 15 件 OK。
- marimo: `marimo_check.sh` 相当（`.venv-marimo`、Python 3.12）で 62 本を `marimo check` とスクリプト実行、`tests.marimo_strict` 7 件 OK。`marimo_browser_check.py`（5 本、`--skip-label omc`）: 部品 12、変化を確かめた 11、押さなかった 1（omc のボタン）、不具合 0。
- cargo（手元）: `cargo test --locked --offline -j 2`、7 件成功・1 件 ignore。実 FMU の試験（`REFERENCE_FMU_DIR` が要る）は未実行。
- CI のログ: `gh run view 48304977822 --log` と、差し戻しで `gh run view 51244138043 --job 158287463918 --log` を各 1 回読んだ（omc も cargo も、このためには動かしていない）。
- 差し戻し後の再検査: `build_figures.py --check` 46 モジュール・491 ファイル・差 0・エラー 0、`build_slides.py` 36 章 489 枚（差は 09・16・23 章の 3 枚）、`validate_repository.py` 0 error、`check_docs.py` 746 文書・リンク 1882・切れ 0、site 164 ページと `test_site_build.py` 15 件 OK、`marimo check` と ch23 のスクリプト実行と `marimo_browser_check.py`（ch23、部品 1、不具合 0）。
- 未実行: omc・FMPy・OpenFOAM・実機。29 章の図解の「手元の cargo は未実行」は `esp32-modbus` の話で、動かしていない。
- 規則に反して 1 回だけ、`python3 -` を引数なしで起動した（標準入力を待って止まり、タスクを止めた。何も実行されず、変更もない）。以降は使っていない。
- `check_docs.py`: 文書 746 件、相対リンク 1882 件中の切れ 0 件
- CI の run ID（マージ後）: S189 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 判断待ち: IBPSA・AixLib の `t_run` を `fig_catalog_matrix.T_RUN` に入れるか（既定は入れない。モデルと機械が違う）。
- 29 章の図解・ノートの「手元の cargo は未実行」（`src/Rust/esp32-modbus`）は今回の対象外。
- 09 章の L5（「ます」の連続）は 1 回直して 1 件残した（`doc/yomiyasu/2026-12-23-S189-chapter-body-fixes.md`）。
