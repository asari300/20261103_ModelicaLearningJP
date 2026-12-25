# S218 `hvac-pumpfan`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s218-hvac-pumpfan` |
| worktree | `.git-worktree/s218-hvac-pumpfan` |
| Phase | 本編の掘り下げ資料（熱流体・設備の物理の最初のバッチ (c) pumpfan） |
| セッション文書 | `doc/sessions/S218-hvac-pumpfan/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

S215 が固定した持ち分 (c) pumpfan の 3 ページ L1-4（ポンプ・ファンの特性曲線と運転点）・L2-3（相似則・回転数制御・動力）・L3-2（ポンプ・ファンのモデル）を、実験・図と記録・試験・出典・用語集つきで書く。出典の番号は [967]〜[978]。マージと push は親。

## 決めたこと

- 曲線は MSL の `quadraticFlow` と同じ 3 点の 2 次式（合成。製品の曲線ではない）。配管は 09 章の直管に静圧を足す。
- 相似則は「系の曲線が原点を通るとき」だけ厳密、と本文に範囲つきで書く。静圧があると流量は回転数より速く下がり、遮断の回転数で 0 になる（逆止弁ありとして扱う。逆止弁の無いポンプは実行していない）。
- 回転数に対する動力は静圧割合 0.3 でほぼ 3 乗、0.6 では 3 乗より速く下がる。流量に対しては 3 乗より遅く下がる。親の指示にあった「静圧があると 3 乗で下がらない」は、軸（回転数か流量か）を分けて書いた。
- omc は手元の 1.28.0-dev.beta.2（MSL 4.1.0、Buildings 12.1.2）の結果を CSV に残し、試験は CSV を読むだけ。1.27.2 では未実行と各所に書いた。
- coverage（親の指示で直した）: P28（年間エネルギーの積算）・P29（ダクト網）・L19（Valves・Vessels を含む）は、このページが扱わない主題を含むので「有」にしない。「計画」の列に未執筆のページ（P28 に L2-10、P29 に L2-4、L19 に L3-3）を足し、状態・深さ・場所・錨の語を元に戻した。P05（特性曲線・運転点・相似則・回転数制御）は 3 ページで扱うので「有」のまま。

## やったこと

- 実験 `src/Python/hvac/pumpfan.py`（標準ライブラリのみ）、図と記録 `src/Python/figures/fig_hvac_pumpfan.py` → `data/hvac-pumpfan/`（CSV 7、SVG 3）。
- omc: `src/Modelica/hvac-experiments/pumpfan/`（`PumpFanExperiments/package.mo`、`refresh_hvac_pumpfan.py`）→ `data/hvac-pumpfan-omc/`（CSV 3、`messages.txt`、`provenance.json`）。
- ページ 3 本、確かめる問い 9 問（`exercises/pumpfan.md`）、入口の自分の行と問いの表、出典 [967]〜[972]（`book/references.md`・`doc/research/sources-book.json`）、用語集 3 項、coverage の P05（L19・P28・P29 は計画に未執筆のページを足して元の状態）、試験 `tests/test_hvac_pumpfan.py`（`validation_groups.json` の core に登録）。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` に各 1 行、yomiyasu の記録。

## 検証

- 自分の試験 `tests/test_hvac_pumpfan.py`: 28 件 OK（約 25 秒）。`test_deep_dive_shape` 16 件・`test_curriculum_gaps` 21 件・`test_entry_docs_counts` 3 件・`test_references_status` OK。
- 地の文の字数（`prose_chars`）: L1-4 3380、L2-3 3653、L3-2 3773（目安 2500〜4000）。
- 数字の主張: `CLAIMS` 130 件、`claims_chk` で誤り 0 件。`build_figures.py --check`: 47 モジュール・501 ファイル・差 0・エラー 0。
- Python と omc の最大差（13 条件で流量のある場合）: 流量 0.007 %、揚程 0.008 %、動力 0.004 %。PumpsParallel の合計流量は 2 台で 0.00 %、1 台停止で 0.02 %。PumpingSystem は揚程と相似則の式の差が最大 7.2e-7 m（式の自己照合に近い）。
- `validate_repository.py`: 0 エラー。`check_docs.py`: スライド OK、リンク 872 文書・切れ 0。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci --prefix site --ignore-scripts` → `npm run build --prefix site` → `tests/test_site_build.py`）: 169 ページ、16 件 OK。
- 取り込んだあと（main 452ce58）: 自分の試験 28、`test_hvac_hx`・`test_hvac_psychro`・`test_hvac_psychro_exercises` を含む 77 件、`test_ch07_msl_usage`・`test_deep_dive_shape`・`test_curriculum_gaps`・`test_entry_docs_counts`・`test_references_status` の 58 件が OK。`build_figures.py --check`: 49 モジュール・537 ファイル・差 0・エラー 0。`validate_repository.py`: 0 エラー。`check_docs.py`: 881 文書・切れ 0。サイト: 177 ページ・16 件 OK。
- omc の記録の再現（`PumpFanExperiments.mo` に戻したあと、手元の omc 1.28.0-dev.beta.2 で `refresh_hvac_pumpfan.py` を 1 回）: `git status` が空（`data/hvac-pumpfan-omc/` は 1 バイトも変わらない）。1.27.2 では未実行。
- 衝突の解消（main の取り込み）: `references.md`・`sources-book.json` は main を土台に自分の [967]〜[972] だけを足した（件数の表は 本文 353・一部 44・合計 605）。`index.md`・`glossary.md`・索引 3 つ・`coverage.csv` は両方残した。`handoff/manifest.json` は main の側を取って最後に作り直した。
- core 全体（`scripts/validate_all.py`、手元）: 1 回目（main ff0806a のまま）は PASS=1779 FAIL=1 SKIP=0。落ちた 1 件は `test_ch07_msl_usage` の見張り（想定どおり。`package.mo` への改名や `.mo.txt` への改名で避けることはしなかった）。2 回目（main 452ce58 を取り込んだあと。S217 の見張りの直しを含む）: **PASS=1829 FAIL=0 SKIP=0**（約 22 分）。
- 差分（main...HEAD）の漏洩検査: ログイン名・ホスト名・`/home/`・メール・トークン・課金や支払い・支出上限・payment・spending limit・billing の語に当たり 0 件。`git log main..HEAD --format=%ae` は noreply のみ（10 件）。`git status --porcelain --ignored` の無視に、自分の記録・データは無い（`__pycache__` と `.venv` など）。
- yomiyasu（3.4.1）: 4 文書に各 1 回、run `20261225T011202Z-5215e007` ほか、verify 合致。読点 19 か所だけ直した。「版」を「バージョン」に替えていない。
- 実行した範囲: Python（標準ライブラリ）と、手元の omc 1.28.0-dev.beta.2。**1.27.2 では未実行**。実機・実 CFD は無し。
- CI: S218 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- omc 1.27.2 での再実行、実機の特性曲線との比較、逆止弁の無いポンプの逆回転の実行、配管網・弁（A04）。
- 入口の「動かして学ぶ・確かめる問い」の前置きの「今は準備中です」は、ほかの持ち分が入るまで直していない（共有の文）。
