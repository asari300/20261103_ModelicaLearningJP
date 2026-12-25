# S221 `hvac-refcycle`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s221-hvac-refcycle` |
| worktree | `.git-worktree/s221-hvac-refcycle` |
| Phase | 本編の掘り下げ資料（熱流体・設備の物理の第 2 バッチ (e) refcycle） |
| セッション文書 | `doc/sessions/S221-hvac-refcycle/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

第 2 バッチの持ち分 (e) refcycle の 3 ページ L1-5（冷凍サイクルと p-h 線図）・L2-8（冷凍サイクルの損失）・L3-4（冷媒の物性と R134a）を、実験・図と記録・試験・出典・用語集つきで書く。出典の番号は [991]〜[1002]。マージと push は親。使用上限で一度止まり、続きから再開した。

## 決めたこと

- 15 章 96 行の「冷媒の物性値は載せない」は、親が認めた例外として「本章は物性値を載せない」（同じ 15 字）に替えた（下の「検証の追記」）。物性ライブラリ（CoolProp など）は依存に入れず、MSL の `Modelica.Media.R134a` を手元の omc で呼んだ結果の抜粋（CSV と provenance）だけを載せる。手で写した物性表と、Python の物性式は無い。この扱いは L1-5 の冒頭に書いた。
- Python は R134a の式を持たず、記録の表から熱量と COP を計算するだけ（`src/Python/hvac/refcycle.py` は `csv` と `pathlib` だけを import。試験が見る）。
- 圧縮後の状態は、MSL の `isentropicEnthalpy` ではなく、`specificEntropy` の二分法で出す。MSL の関数は、476 条件のうち 74 条件でエントロピーが最大 6.11 J/(kg K) ずれ、COP を最大 12.4 % 高く出した（omc 1.28.0-dev.beta.2 で観測。原因は `dtofpsOnePhase` の収束判定が相対の許容で、呼ぶ側が絶対の許容を渡していること。許容を 1e-9 にすると消える）。上流へは何も送っていない。
- 過熱度・過冷却の「向きは冷媒と条件で変わりうる」は、R134a の探索（過熱 168 条件、過冷却 150 条件）では当たらなかった。蒸発器の中の過熱は常に COP を上げ、向きが逆になるのは過熱を冷却に数えない置き方だけ。これを範囲つきで書いた。
- Carnot との差は、膨張弁を等エントロピーの膨張機に替える対照で、4 条件とも 98.6〜99.3 % が埋まった。残りは切り分けていない。
- coverage は P09（L1-5・L2-8）と P10（L3-4）を「有」に。P11（圧縮機のモデル）は計画に L2-9 が残るので元のまま。
- 範囲の外でも MSL はエラーなしに値を返す（380 K の飽和圧力が -1.265e+10 Pa など）。`setState_pTX` だけは飽和の近傍を assert で止める。omc のスクリプトからの直接呼び出しは気相で失敗し、コンパイルした模型の中では通る（落とし穴として記録）。

## やったこと

- 実験 `src/Python/hvac/refcycle.py`（標準ライブラリのみ）、図と記録 `src/Python/figures/fig_hvac_refcycle.py` → `data/hvac-refcycle/`（CSV 9、SVG 4、README）。
- omc: `src/Modelica/hvac-experiments/refcycle/`（`RefCycleProbe.mo`、`refresh_hvac_refcycle.py`）→ `data/hvac-refcycle-omc/`（CSV 5、`messages.txt`、`provenance.json`）。476 条件のサイクル、61 点の飽和表、24 個の範囲の端、NIST の 8 行との照合。
- ページ 3 本、確かめる問い 9 問（`exercises/refcycle.md`）、入口の自分の行と問いの表、出典 [991]〜[996]（`book/references.md`・`doc/research/sources-book.json`）、用語集 4 項、coverage の P09・P10、`doc/plan/hvac-deep-dive.csv` の持ち分と、試験 `tests/test_hvac_refcycle.py`（`validation_groups.json` の core に登録）。
- `tests/test_deep_dive_shape.py` の「最初のバッチの持ち分」の期待に `refcycle` を 1 項足した（S220 の `envelope` と並べた）。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` に各 1 行、yomiyasu の記録。

## 検証

- 自分の試験 `tests/test_hvac_refcycle.py`: 21 件 OK（約 1 秒。omc は呼ばない）。
- `test_deep_dive_shape` 16 件・`test_curriculum_gaps` 21 件・`test_entry_docs_counts` 3 件・`test_references_status` 7 件が OK（main a7a4a2d を取り込んだあと）。`test_hvac_pumpfan` 28 件 OK。
- 地の文の字数（`prose_chars`）: L1-5 3119、L2-8 2587、L3-4 3984（目安 2500〜4000）。
- 数字の主張: `CLAIMS` は 100 件超、`build_figures.py --check`: 50 モジュール・551 ファイル・差 0・エラー 0（取り込む前）。
- Python と omc の差: サイクルの収支の算術は最大 7.5e-11（同じ表の算術で、物性の独立な検証ではない）。NIST の表の 8 行（234〜374 K）との照合は、温度 0.0048 K、エンタルピー 0.0169 kJ/kg、エントロピー 4.0e-05 kJ/(kg K) が最大。
- `check_docs`: スライド OK、リンク 887 文書・切れ 0。
- yomiyasu（3.4.1）: 3 ページに run 3 回・verify 3 回、記録が合った（`meaning_risk=0`）。読点 34 か所を外した。
- 実行した範囲: Python（標準ライブラリ）と、手元の omc 1.28.0-dev.beta.2（MSL 4.1.0）。**1.27.2 では未実行**。実機・実 CFD は無し。
- S221 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）CI の run ID:

## 検証の追記（main a7a4a2d・325554e を取り込んだあと）

- core 全体（`scripts/validate_all.py`、手元、取り込み前の 60ca3c44）: **PASS=1877 FAIL=0 SKIP=0**。そのあとの変更は、ページの文の直し（範囲・出典・比の向きの読み直し）と main の取り込みだけで、core の全体は回し直していない。関連の試験は取り込み後に回し直した: `test_hvac_refcycle` 21、`test_deep_dive_shape` 16、`test_curriculum_gaps` 21、`test_entry_docs_counts` 3、`test_references_status` 7（本文 359・一部 55・要旨 203・合計 623）、`test_hvac_bodies_h1`、`test_hvac_psychro_exercises` がすべて OK。
- 取り込み後: `build_figures.py --check` 51 モジュール・568 ファイル・差 0・エラー 0。`validate_repository.py` 0 エラー。`check_docs` 894 文書・切れ 0。サイト（`npm ci --ignore-scripts` → `npm run build`）185 ページ、`tests/test_site_build.py` 16 件 OK。
- 読み直し（親の指示の 6 つの型）: 「この範囲」を 2 本の掃引と書き直し（L1-5）、過冷却の凝縮器の面積の主張を削除（L2-8、出典なし）、`setState_pTX` の assert の条件を `phaseBoundaryAssert` の式どおりに直し、基礎式の出典を [991]（MSL の説明）と [996]（要旨のみ）に分けた（L3-4）、`isentropicEnthalpy` のずれの帯を 2.5 K 刻みの点として書き直し、COP の比の向きを明記した。

## 残したこと

- 手元の混雑で、各検査は idle 40 % 以上になるまで（15 回待ちの形で）待って回した。
- omc 1.27.2 での再実行、R134a 以外の冷媒での過熱度・過冷却の向き、体積効率・容量制御（L2-9）、実機の COP との比較。
- MSL の `isentropicEnthalpy` のずれを上流へ報告するかの判断（既定: 送らない）。

## 親が認めた例外と追加の直し

- 親が認めた例外 1: `book/chapters/15-vclib.md` 96 行の「ので、冷媒の物性値は載せない。」を「ので、本章は物性値を載せない。」（どちらも 15 字）に替えた。章の `prose_chars` は同じ（置換前後で空白を含まない 15 字どうし）。`slides/chapters/15-vclib.html` を `build_slides.py` で作り直した。
- 親が認めた例外 2: この 1 箇所以外の 15 章は変えていない。`book/deep-dive/hvac/l1-5-refrigeration-cycle.md` の冒頭と `index.md` の 87 行の引用を新しい字面にそろえた。
- L3-4 の地の文が 4071 字で上限を超えていたため、表の内容を言い直すだけの 1 文（範囲の端の節の「臨界温度の上の `saturationPressure` は負の圧力を返し…100 万 K を返します。」）を削った。同じ数字は表の 60・62・63 行に残る。
- 上の直しのあと: `build_figures.py --check` 51 モジュール・568 ファイル・差 0・エラー 0、`validate_repository.py` 0 エラー、`check_docs` 894 文書・切れ 0、サイト 185 ページ・`test_site_build` 16 件 OK。試験は `test_hvac_refcycle`・`test_deep_dive_shape`・`test_curriculum_gaps`・`test_entry_docs_counts`・`test_references_status`・`test_book_shape`・`test_omc_version_drift`・`test_chapter_bodies_{a,b,c,fix_audit}`・`test_hvac_{bodies_h1,psychro_exercises,hx,envelope}` が OK。core の全体はこの直しのあとは回し直していない（未実行。直前の全体は PASS=1877 FAIL=0 SKIP=0）。
