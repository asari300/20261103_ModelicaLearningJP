# S288 `language-media`

| | |
| --- | --- |
| 日付 | 2026-12-30 |
| ブランチ | `feature/s288-language-media` |
| worktree | `.git-worktree/s288-language-media` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S288-language-media/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

言語の資料の持ち分 `names` に、L2-6「媒体の構造と選び方」を 1 ページ書く（`Medium` の中身、`BaseProperties` を使う書き方と関数だけの書き方、4 つの媒体、壊した 3 つの形）。もう 1 つ、L3-3（外部関数）の「1.27.2 では未実行」を、CI の run 52575472434 の `openmodelica` ジョブのログで読めた事実に置き換える（手元の記録と行ごとに比べ、違う所は両方書く）。

## 決めたこと

- 媒体 4 つは `Water.ConstantPropertyLiquidWater`・`Incompressible.Examples.Glycol47`・`Air.DryAirNasa`・`Water.StandardWater`。湿り空気と冷媒は書かず、hvac の L3-1・L3-4 へのリンクだけ。
- 参照値は版に依らない値だけ（定数・IAPWS の検証値・NASA の式・同じ最小二乗の多項式）。許容は定数・閉じた式 1e-9、IAPWS 1e-8（9 桁）、IF97 の `cp` は 1e-4（実測 2.3e-5。導いた値ではない）。
- `Glycol47` は表の節点を通らず 2 次の最小二乗の多項式を評価する（`Incompressible.mo:148`）。依頼の想定と違ったので、ページはそう書いた。
- 1.27.2 で動いたことのないモデルなので、STRICT で必須にするのは連続な量（3 つの点の積分の状態・加熱の `h(t)`・定数の水の `T(t)`）だけ。式と変数の数・行と列は LANG-DIAG に出すだけ。STRICT の omc は 4 回。
- 見張りの表（`tests/test_ch07_msl_usage.py`）には `MediaLab.mo` を名前で 1 つ足した（12 から 13）。許す語は `Modelica.Media.` の 5 つの下だけ。
- L3-3 は、手元と CI で違う所（最大誤差 4.8e-9 と 4.7e-9、`BrokenExtType` の位置 27:31 と 21:29、`BrokenExtName` の番地 0x71 と 0x1・0x16）を両方書き、必須の検査は変えていない。`dd_language_data.py` の ext の節は動かしていない（prose の 1 行だけ直した）。
- coverage.csv の L18 の「計画」列は hvac の `L3-1` のまま（`lang:` を混ぜると `test_deep_dive_shape` が落ちる）。

## やったこと

- ページ `book/deep-dive/language/l2-6-media-structure.md`（字数 3979、上限 4000）。モデル `src/Modelica/language-experiments/names/MediaLab.mo`（8 モデル）、`refresh_media.py`、`src/Python/language/media.py`、記録 `data/language-names/media/`（手元の omc 1.28.0-dev.beta.2）。
- 演習 `exercises/names.md` に 3 問（names は 9 問）。`_dd_language.py` に節、ノート `dd_language_names.py` に節（ノートは 86 本のまま）。
- 試験 `tests/test_language_media.py`（44 件、`validation_groups.json` に登録）。`test_language_names.py`・`test_marimo_dd_language.py`・`test_ch07_msl_usage.py` を直した。
- 出典 [1330]〜[1334]（`references.md`・`sources-book.json`）、用語 3 つ、coverage・索引・README・FILES・HANDOFF の行。
- L3-3: ページ（字数 3785）、`data/language-ci-1272/diag_run52575472434.csv`（7 モデル 78 行）、`provenance.md` に節、`extract_ci_1272_ext.py`、`ci_runs.csv`・`ci_jobs.csv` に 1 + 15 行、`test_language_ext.py` に `CI1272`（7 件）。
- 推敲: yomiyasu の lint の候補 9 件のうち、読点を 5 か所外した（`doc/yomiyasu/2026-12-30-S288-language-media.md`）。

## 検証

- 新しい試験 `test_language_media`: 44 件 OK（実行した）。
- 関連の試験（実行した）: `test_language_ext` 46 件（失敗を先に確かめてから直した）、`test_ci_run_numbers`・`test_language_data`・`test_language_data_nodes`・`test_marimo_prose_numbers` を合わせて 166 件 OK、`test_deep_dive_shape`・`test_entry_docs_counts`・`test_curriculum_gaps`・`test_language_names`・`test_language_names_audit`・`test_ch07_msl_usage`・`test_hvac_hx`・`test_marimo_dd_language` を合わせて 312 件のうち失敗 1 件（coverage の L18 の計画。直して `test_deep_dive_shape`・`test_curriculum_gaps` 45 件 OK）。
- 手元の omc 1.28.0-dev.beta.2 の起動: 記録の書き直しで 9 回（`refresh_media.py` の `OMC_PROCESSES`）。1.27.2 では L2-6 は未実行。
- `check_docs.py`: 切れ 0 件（文書 1172 件・相対リンク 2463 件）、S288 のスライド OK。
- `validate_repository.py`: 0 error（索引の行を足したあと）。
- `build_figures.py --check`: 67 modules、710 files、差 0、誤り 0。
- ノート（他の worktree の `.venv-marimo` を読むだけで使った）: `marimo check` 問題 0、`dd_language_names.py`・`dd_language_data.py` をスクリプトとして実行 OK（omc のセルは動かさない）、`tests.marimo_strict` 8 件 OK。
- ブラウザの検査（`--skip-label omc`）: 1 回目は不具合 4（媒体を `AirIdeal` にすると、記録に無い `h` の `None` を書式にかけて落ちた）。表を「—」で書くよう直し、試験を足してから 2 回目は部品 7、変化を確かめた 6、押さなかった 1（omc のボタン）、不具合 0。
- サイトの検査（`npm run build`・`test_site_build`）は回していない（未実行）。
- `validate_all.py`（core。実行した）: main の S286 を取り込んだ木で PASS=3915 FAIL=0 SKIP=0 EXPECTED_FAIL=0、main の f04c7bd2（S287）を取り込んだあとの木で PASS=3956 FAIL=0 SKIP=0 EXPECTED_FAIL=0（約 40 分）。FMI・SSP・protocols・lang・site・browser の群は回していない。
- S287 の取り込み後: `refresh_regress.py` を回して `data/language-regress/` を作り直し、`regress.py` の `TOL_KINDS` に `MD_FILE_TOL`（相対）を足した。L3-6 の数字は、omc の呼び出し 261 から 265（names は 36 から 40）、記録の層の照合 866 から 942（names は 114 から 190）、`compare(` 155 から 156、`at_most(` 108 から 116、`Check(` 70 から 73、`tolerance_of` 31 から 33、固定の定数 17 から 18（相対 2 から 3）、写し 14 ファイル 1870 行から 15 ファイル 1948 行、言語の run 17 から 18 に直した（`tests/test_language_regress.py`・S287 の解説書・スライド・索引の行も同じ数に揃えた）。`test_language_regress`・`test_language_analysis` 144 件 OK。字数は 3900 以下。
- 取り込み後の試験（実行した）: 319 件 OK（`test_deep_dive_shape`・`test_entry_docs_counts`・`test_curriculum_gaps`・`test_language_names`・`test_ch07_msl_usage`・`test_marimo_dd_language`・`test_marimo_prose_numbers`・`test_language_media`・`test_language_ext`・`test_ci_run_numbers`・`test_language_regress`）、`test_references_status` 7 件 OK、`check_docs.py` 切れ 0 件（文書 1178 件・相対リンク 2472 件）、`validate_repository.py` 0 error。
- 取得: 6 回（上限どおり）。`gh` は読み取りだけ（run 52575472434 の JSON とジョブのログ）。
- ステージした差分の漏洩検査: コミットごとに `/home/` を確認（試験の文字列だけ）。
- セッション記録の `--check`: 親が行う。
- CI の run ID: S288 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）（マージと push のあと。CI の openmodelica ジョブで、L2-6 の 4 つの STRICT の omc が初めて 1.27.2 で動く）
- 親の確認（2026-12-30、統合の前）: `_dd_language.py` の names の媒体の節（必須の照合まで）、記録 `points.csv` の全部の行、見張りの試験と `test_language_names.py`・`test_language_regress.py` の差分を読んだ。**IF97 の参照値を、親が覚えている IAPWS-IF97 の検証の表（領域 1 の 3 点）と突き合わせた**: 300 K・3 MPa は h 115.331273 kJ/kg・v 0.100215168e-2（d 997.85294）・cp 4.17301218、300 K・80 MPa は h 184.142828・v 0.971180894e-3（d 1029.67429）・cp 4.01008987、500 K・3 MPa は h 975.542239・v 0.120241800e-2（d 831.657543）・cp 4.65580682 で、記録の `reference` の 9 つと同じ（親は資料を取得し直していない。記憶との一致で、出典の確認はワーカーの取得による）。手元の omc の値との相対の差は h・d が 2.2e-11〜2.8e-09（許容 1e-8。参照値が 9 桁なので、丸めだけで 3e-9 まで在りうる。余裕は 3.6 倍から）、cp が 1.3e-06〜2.3e-05（許容 1e-4）。必須の照合は、点の物性を時間で積分した状態（一次式）と、加熱の h(t)、物性一定の水の T(t) で、事実の 29 のとおり連続な量だけ。見張りの表は 12 → 13（`MediaLab.mo` を名前で。使ってよいのは `Modelica.Media` の 5 つのパッケージだけ）。L3-6 の数字の更新（261 → 265 など）は、作り直した記録と試験が合っている。台帳は 758 件がそのままで 5 件（[1330]〜[1334]）。字数は L2-6 3979（余り 21 字）・L3-3 3785・L3-6 3437。親が回した試験: `test_language_media`・`test_language_ext`・`test_language_regress`・`test_language_analysis`・`test_language_names`・`test_ch07_msl_usage`・`test_hvac_hx`・`test_marimo_dd_language`・`test_ci_run_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_references_status`・`test_curriculum_gaps`・`test_tooling` は 450 件 OK。core の全体はワーカーが main f04c7bd2 を取り込んだあとに PASS 3956・FAIL 0・SKIP 0。**CI の omc 1.27.2 で媒体の 4 モデルは未実行で、通るかは親も確かめていない**（落ちうる所: 1.27.2 での媒体のモデルの翻訳、IF97 の h・d の差が許容 1e-8 を超える形。値は MSL の同じ式なので同じはず）。サイトの build はワーカーが回していない（CI の `site` ジョブに回す）。L2-6 の本文、モデル `MediaLab.mo`、試験 44 件の中身、L3-3 の直した文は読んでいない。ワーカーの逸脱（中身の無い標準入力の Python 1 回を拒否された）は報告のとおり。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 残したこと

- `Glycol47` が節点を通らない件。ページは「2 次の最小二乗」と書いた。節点を通る媒体の例を足すかは未定。
- IF97 の `cp` の許容 1e-4 は導いた値でなく、実測に余裕を持たせた値。
- `WrongXSize` は手元の版で止まらない（診断なし）。1.27.2 の結果は最初の run のあと。
- 【未確認】: 1.27.2 での L2-6 の 8 モデル、`Modelica.Fluid` の部品が `Medium` をどう使うか、IF97 の領域 2・3・5。
- 自動モードの確認で、標準入力で Python を渡す呼び出し（中身は空）が 1 回拒否された。打ち間違いで、実行されていない。以後は Python をファイルに書いて `-I` で動かした。
