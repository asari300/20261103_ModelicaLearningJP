# 本編（`book/`）を厚くする作業計画

- 起点: 2026-11-19、S047、基準 `main` e3d7e9e
- 対象: `book/chapters/` の 36 章と `book/exercises/` の 36 本。用語集 `book/glossary.md`、`book/references.md` は統合役が最後に触る
- この文書は**本編の計画の正本**。全体の進捗は [rebuild.md](rebuild.md)。波が終わるごとに、この文書の「7. 順序」の表を更新する
- 本編（36 章）の外: 掘り下げ資料の 3 つ目 `book/deep-dive/hvac/`（39 ページ）は S215〜S243 で書き上がり、監査を通った（章は増えず、この計画の 36 章と字数の上限は変えていない。進捗は [rebuild.md](rebuild.md)、決定は [ADR-0011](../adr/0011-hvac-deep-dive-series.md)）
- 本編（36 章）の外: 掘り下げ資料の 4 つ目（計画中）`book/deep-dive/language/`（Modelica 言語と道具。計画 28 ページ、書いたページ 0。S248 の骨格で、章は増えず、この計画の 36 章と字数の上限は変えていない。決定は [ADR-0013](../adr/0013-language-deep-dive-series.md)）
- 数字は実物を数えたもの。数え方は 2 節の末尾のコマンド（[inventory.py](../sessions/S047-book-plan/inventory.py)）。推測は【推測】、確かめていないものは【未確認】と書く

## 1. 目的と読み手

### 何の教材か

建築設備・熱流体・冷凍空調を主軸に、Modelica から FMI / SSP、Python / Rust、連成計算と制御までを学ぶ日本語教材（[README.md](../../README.md) の冒頭）。元の依頼の要約は [REQUIREMENTS.md](../reports/REQUIREMENTS.md)。各章に必須とされたのは、学習目標・前提・時間、原理・用語・式の変数と単位、具体例と相対コードリンク、Mermaid 図と文章説明、実行手順・期待結果・よくあるエラーと対処、演習・ヒント・解答または評価基準、制約・対応版・確認日・一次出典（同ファイル 46〜47 行）。「リンク集・同一テンプレート埋めただけは禁止」ともある。

### 読み手と、できるようになること

[book/index.md](../../book/index.md) の 3 つのコースが読み手の定義。新しい読み手は足さない。

| コース | 章 | できるようになること（出典は各章の目標） |
| --- | --- | --- |
| 初級 | 01 → 02 → 03 → 04 → 05 → 07 → 08 → 10 | 部品・接続・実行結果の関係を説明する（`01-learning-path.md:4`）。RC 回路などの数値解を解析解と比べる（`book/index.md:5`） |
| 建築設備実務 | 初級 → 06 → 09 → 11〜16 → 20〜22 → 28〜33 | 外部ライブラリの版と媒体を固定して比較する（`book/index.md:6`）。FMU を作り、Python で動かし、制御と通信を分離して検証する |
| 連成・研究 | 実務 → 23〜27 → 34〜36 | 誤差・同定・不確かさ・配布条件を記録する（`book/index.md:7`） |

この計画の狙いは、**どの章でも「式を立てる → 単位を確かめる → 数を出す → 図で見る → 自分で変えて試す」が 1 章の中で終わる**ようにすること。今は、式を示して実行コマンドを書くところで止まる章が多い（2・3 節）。

### 守る条件

[CLAUDE.md](../../CLAUDE.md) の 3 節（検証の約束）と 4 節（文書の書き方）、REQUIREMENTS の「実装・検証」。要点は 5 節に再掲する。本編を厚くしても、**実 FMU・実 CFD・実機の成功をモックや Python の成功で代用しない**。

## 2. 現状の棚卸し

### 数え方

リポジトリ直下で実行する（標準ライブラリのみ。結果は下の表と一致する）。

```bash
python3 doc/sessions/S047-book-plan/inventory.py --md
```

| 列 | 数え方 |
| --- | --- |
| 行 | 改行の数（`wc -l` と同じ） |
| 字 | コードブロック、Sources 節、見出し、表の行を除いた本文の文字数（空白と改行は数えない） |
| H2 | `## ` の数。`scripts/build_slides.py` は H2 ごとに 1 枚のスライドにする |
| H3 | `### ` の数。スライドにはならず、直前の H2 の枚に入る |
| 図 | ` ```mermaid ` の数 |
| 画 | `![` の数（画像の埋め込み） |
| 結果図 | 本文から `data/` の `.svg`・`.png`・`.csv` へのリンクの異なる数 |
| 数値行 | コード・Sources 以外で「数字＋単位（K・W・s・Pa など）」を含む行の数。正規表現が粗いので傾向を見るもの |
| コマンド | コードブロックとインラインコードの中の `python`・`omc`・`cargo`・`mise run` などの実行形の数 |
| 出典 | 章の中の異なる外部 URL の数（Sources 節を含む） |
| 未確認 | 「未確認」の出現数。`【未確認】` は章に 0 件 |
| コード | `../../src`・`tests`・`scripts`・`data`・`catalog` へのリンクの異なる数 |
| 演習問 | 対応する演習の問の数（`## 問題*`・`## 発展問題`・`## 追加課題`・`## n.`・`## 熱FMU追試` と、見出しの前の本問） |

### 36 章の表

| n | name | 行 | 字 | H2 | H3 | 図 | 画 | 結果図 | 数値行 | コマンド | 出典 | 未確認 | コード | 演習問 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | learning-path | 41 | 1125 | 9 | 1 | 1 | 0 | 0 | 1 | 2 | 1 | 0 | 2 | 2 |
| 2 | environment | 43 | 1836 | 9 | 1 | 1 | 0 | 0 | 0 | 8 | 3 | 0 | 3 | 2 |
| 3 | language | 61 | 1399 | 9 | 1 | 1 | 0 | 0 | 1 | 1 | 2 | 1 | 2 | 2 |
| 4 | acausal | 39 | 1420 | 9 | 1 | 1 | 0 | 0 | 1 | 0 | 2 | 0 | 1 | 2 |
| 5 | numerics | 43 | 1393 | 9 | 1 | 1 | 0 | 0 | 5 | 1 | 1 | 0 | 2 | 2 |
| 6 | design | 69 | 1126 | 9 | 1 | 1 | 0 | 0 | 2 | 1 | 1 | 1 | 2 | 2 |
| 7 | msl | 40 | 1667 | 9 | 1 | 1 | 0 | 0 | 1 | 1 | 2 | 1 | 1 | 2 |
| 8 | basic-models | 44 | 1956 | 9 | 1 | 1 | 0 | 0 | 6 | 4 | 1 | 0 | 3 | 2 |
| 9 | fluid-media | 41 | 1432 | 9 | 1 | 1 | 0 | 0 | 3 | 0 | 1 | 0 | 1 | 2 |
| 10 | building-thermal | 42 | 1399 | 9 | 1 | 1 | 0 | 0 | 4 | 0 | 1 | 0 | 2 | 2 |
| 11 | buildings | 56 | 1387 | 11 | 0 | 1 | 0 | 0 | 1 | 0 | 2 | 0 | 1 | 2 |
| 12 | ibpsa | 57 | 847 | 11 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 0 | 1 | 2 |
| 13 | aixlib | 57 | 842 | 11 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 2 |
| 14 | clara | 54 | 811 | 11 | 0 | 1 | 0 | 0 | 3 | 0 | 1 | 1 | 1 | 2 |
| 15 | vclib | 56 | 936 | 11 | 0 | 1 | 0 | 0 | 1 | 0 | 3 | 1 | 0 | 2 |
| 16 | library-comparison | 61 | 978 | 11 | 0 | 1 | 0 | 0 | 0 | 2 | 6 | 1 | 2 | 2 |
| 17 | other-domains | 69 | 992 | 11 | 0 | 1 | 0 | 0 | 0 | 0 | 9 | 1 | 1 | 2 |
| 18 | fossee | 79 | 1546 | 12 | 0 | 1 | 0 | 0 | 3 | 0 | 5 | 0 | 2 | 2 |
| 19 | ide-history | 63 | 1148 | 12 | 0 | 1 | 0 | 0 | 0 | 0 | 3 | 2 | 0 | 2 |
| 20 | fmi | 48 | 1187 | 10 | 0 | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 2 |
| 21 | fmu-export | 50 | 1544 | 11 | 0 | 1 | 0 | 2 | 5 | 2 | 1 | 1 | 4 | 3 |
| 22 | python-fmu | 56 | 1488 | 11 | 0 | 1 | 0 | 1 | 1 | 3 | 1 | 0 | 4 | 2 |
| 23 | rust | 45 | 1282 | 10 | 0 | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 3 | 2 |
| 24 | ssp | 47 | 1109 | 10 | 0 | 1 | 0 | 0 | 0 | 3 | 1 | 0 | 3 | 2 |
| 25 | cosimulation | 46 | 1137 | 10 | 0 | 1 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 2 |
| 26 | openfoam | 43 | 2491 | 11 | 0 | 1 | 0 | 0 | 4 | 2 | 1 | 1 | 6 | 4 |
| 27 | rumoca | 56 | 1364 | 11 | 0 | 1 | 0 | 0 | 2 | 2 | 1 | 0 | 2 | 2 |
| 28 | controls | 42 | 933 | 11 | 0 | 1 | 0 | 0 | 3 | 1 | 1 | 0 | 1 | 3 |
| 29 | modbus | 41 | 1310 | 11 | 0 | 1 | 0 | 0 | 4 | 2 | 1 | 0 | 4 | 3 |
| 30 | bacnet | 44 | 1471 | 12 | 0 | 1 | 0 | 0 | 1 | 2 | 1 | 0 | 3 | 4 |
| 31 | knx | 45 | 1362 | 12 | 0 | 1 | 0 | 0 | 3 | 2 | 1 | 0 | 3 | 4 |
| 32 | integration | 46 | 2118 | 12 | 0 | 1 | 0 | 2 | 4 | 3 | 1 | 0 | 9 | 4 |
| 33 | validation | 43 | 989 | 11 | 0 | 1 | 0 | 0 | 2 | 2 | 1 | 0 | 2 | 3 |
| 34 | ip-cases | 73 | 886 | 11 | 0 | 1 | 0 | 0 | 0 | 0 | 6 | 5 | 0 | 2 |
| 35 | fmu-distribution | 58 | 967 | 11 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 1 | 0 | 2 |
| 36 | integrated-hvac | 92 | 2784 | 18 | 0 | 1 | 0 | 2 | 4 | 1 | 3 | 0 | 5 | 10 |
合計 1890 48662 384 10 36 0 7 66 47 73 17 76 92

合計（行・字・H2・H3・図・画・結果図・数値行・コマンド・出典・未確認・コード・演習問）: 1890・48662・384・10・36・0・7・66・47・73・17・76・92

### この表から言えること

| 事実 | 数字 | 根拠 |
| --- | --- | --- |
| 本文は短い | 36 章で 48,662 字。1 章の平均 1,352 字、中央値 1,336 字、最短 811 字（14 章）、最長 2,784 字（36 章）。1,500 字未満が 28 章。1 枚（H2）の平均は 127 字 | 表の「字」「H2」 |
| 主軸の章に薄いものが多い | 1,000 字以下の 10 章は 12〜17・28・33・34・35 章。12〜17 は建築設備・冷凍空調のライブラリ章、28・33 は制御と検証 | 表の「字」 |
| 図は mermaid だけ | mermaid 36（1 章に 1 つ）、画像の埋め込み 0。章から `data/` の結果へのリンクがあるのは 21・22・32・36 章の 4 章（計 7）。`data/` の SVG は 4 本（`data/basics/basics.svg`、`data/fmi/feedthrough_result.svg`、`data/hvac/hvac_temperature.svg`、`data/thermal-native/thermal_closed_loop.svg`）で、本文からリンクされているのは `thermal_closed_loop.svg` だけ（21・32・36 章）。`basics.svg` は `01-learning-path.md:29` と `05-numerics.md:32` が内容を説明するが、埋め込まない | 表の「画」「結果図」、`grep -rn "basics.svg\|feedthrough_result\|hvac_temperature" book` |
| 数値例が少ない章が多い | 「数値行」が 1 以下の章が 20（01〜04・07・11〜13・15〜17・19・20・22〜25・30・34・35 章）。「コマンド」が 0 の章が 14 | 表の「数値行」「コマンド」 |
| 出典が薄い | 外部 URL が 1 つ以下の章が 21。20〜33 章は一次情報が 1 つで、トップページや一覧ページのものがある（`28-controls.md:42` は Modelica 言語仕様、`29-modbus.md:41` は modbus.org の仕様一覧、`30-bacnet.md:41` は bacnet.org、`31-knx.md:42` は knx.org、`33-validation.md:43` は BIPM の出版物一覧） | 表の「出典」、各行 |
| コードとつながらない章がある | 本文から `src/`・`tests/`・`data/`・`catalog/` へのリンクが 0 の章が 7（13・15・19・20・25・34・35 章） | 表の「コード」 |
| 演習は 1 章に 2 問が多い | 92 問。2 問以下が 27 章。4 問以上は 26・30・31・32・36 章だけ。`book/exercises/` の 12 本が同じヒント「対象の境界・変数・単位を先に整理する」を使う | 表の「演習問」、`grep -c` |
| 章間の参照がほぼ無い | 他の章への Markdown リンクは `36-integrated-hvac.md:73` の 1 行（3 リンク）だけ。「第9章」のような文字の参照が 18 | `grep -n "](\(\./\)\?[0-9][0-9]-[a-z-]*\.md" book/chapters/*.md` |
| 用語集は 15 語 | `book/glossary.md`。本文に出る「時定数」（6 章）、「ヒステリシス」（3 章）、「ポテンシャル / stream」（`potential`・`stream`）、「剛性」、「SSP」、「DPT」、「COP」の次の語は載っていない。載っているのは COP・ABI・DAE・MPC・FMU・BOPTEST・Spawn・IBPSA など | `book/glossary.md`、章の `grep -c` |
| 型が 4 つに分かれ、定型文が多い | 下の「型」の表 | `grep -l` |

#### 章の型（今あるもの）

| 型 | 章 | 見出しの特徴 | 定型文 |
| --- | --- | --- | --- |
| T1 手書き | 01〜10 | 目標と前提 / … / 実行と期待結果 / エラーと演習 / 版と出典。最後に `###` の追加節（10 章） | なし。ただし追加節の `###` は H3 なので、最後の「版と出典」の枚に全部入る |
| T2 生成型 | 11〜19・27・34・35・36 | 学習目標・前提・時間 / 対象と位置づけ / 構成と境界 / 原理と単位 / 手順と期待結果 / エラーと切り分け / 演習とヒント / 解答・評価基準 / 制約と確認日 / Sources | 「矢印は情報・エネルギーまたは作業の関係を示す…」が 13 章、「期待結果は境界条件と版を記した…」が 13 章、前提が全部「Modelica の基本式と単位」（13 章）、ヒント「上の境界と式に戻り…」が 13 章 |
| T3 | 20〜25 | 原理と用語 / 適用時の判断 / データの流れ / コードと具体例 / … | 6 章が**同じ mermaid**（`A[入力と単位の確認] --> B[モデル・変換]…`）と同じ説明文、「根拠と単位を説明できたかを評価する」が 6 章 |
| T4 | 26・28〜33 | 原理と変数 / 構成とデータの流れ / 信号と境界条件 / 実装と読解 / … | 「矢印は契約上の情報の流れを表し…」が 7 章 |

21・32・36 章は、`## Sources` や「制約」の**後ろ**に H2 の節が続く（`36-integrated-hvac.md:83` の Sources の後に `:90`）。スライドでは出典の枚が途中に入る。

### 数値は何で守られているか

| 守っているもの | 守られていないもの |
| --- | --- |
| `tests/test_basics.py`（RC・ばね・熱容量の Euler と解析解）、`tests/test_repro_capstone.py`（36 章の総合例の決定性）、`tests/test_thermal_native_fmi.py`（C 製熱 FMU の 3600 s）、`tests/test_controls_extended.py`、`tests/test_adapter_acceptance.py`、`tests/test_openfoam_field.py`、`tests/test_cfd_coupling.py`、`src/Modelica/verify_results.py`（CI の openmodelica ジョブ）など、コードの出力 | **本文に書いた数値と、これらの出力を結ぶ試験は無い**。S042 が本文のコマンド 5 本を手で実行して照合した（食い違い 0 件、[S042 解説書](../sessions/S042-book-open-points/解説書.md) の「本文の数値の確認」）。試験で守るのは `tests/test_book_commands.py`（本文の `import` と `python <path>.py` の実在）だけ |
| CI の外部ツールの結果（OpenModelica・OpenFOAM・preCICE・Buildings・Rumoca） | 本文の数値（例 `10-building-thermal.md:31`、`09-fluid-media.md:30`、`11-buildings.md:51`、`26-openfoam.md:31`）は文章に写したもの。CI は結果の CSV を残さない（`.github/workflows/ci.yml:414-420` の成果物は 2 つの FMU で `retention-days: 1`）ので、後から図にできない |

### 親の見立てとの照合

| 親の見立て | 結果 |
| --- | --- |
| 章が短く、原理の説明が 1〜3 文で終わる節が多い | **そのとおり**。平均 1,352 字。ただし 26・32・36 章は 2,000 字を超え、26 章と 32 章は実装と検証の記述が厚い。薄いのは 11〜19・28・33・34・35 章 |
| 結果の図が無い章がある | **「ある」ではなく、ほぼ全部**。画像の埋め込みは 36 章で 0。`data/` に SVG があるのに本文が使っていない（3 本）。10 章の「グラフは未掲載」（`10-building-thermal.md:31`）は 1 例にすぎない |
| コードと CI は結果を出している | **半分**。Python の出力は `data/` に SVG・CSV を作れる。OpenModelica などの CI の結果は文章にしか残らない（上の表）。**手元の機械に `omc` 1.27.2 が入っている**（`dpkg` で `openmodelica 1.27.2-1`、`omc --version`）。ライブラリは MSL 4.0.0+maint.om と 4.1.0+maint.om（読み込まれるのは 4.1.0。S104 で教材の要求も 4.1.0 にそろえた）、Buildings 12.1.2 など。CI は Buildings v12.1.0 なので同じ版ではない。[rebuild.md:13](rebuild.md) の「手元の機械: 外部ツールは入れていない」は今の機械では当たらない（S046 が直す持ち分なので触らない） |
| 演習は 1 章 1 本で短い | **ファイルは 1 章 1 本だが、問は 2.6 問/章**。中身は、11〜19・34・35 章が「本問 1 ＋追加課題 1」で 12 本が同じ定型のヒント、20〜25 章は本問 1 ＋追加課題 1 前後（21 章は 3 問）。26・28〜33・36 章は厚い |
| 検証の約束を守る | **そのとおり**。ただし、いまは約束を試験で守っていない（上の表） |

## 3. 足りないものの分類

記号は、(a) 原理の説明の厚み、(b) 式の導出と単位、(c) 数値例、(d) 結果の図、(e) 演習、(f) 出典、(g) 章の間のつながり、(h) 用語集との対応。●は強く足りない、○は足りない。

重みは主軸との近さ。**A**: 建築設備・熱流体・冷凍空調の主軸（09〜15・28・32・33・36 章）、**B**: 主軸の前提・道具（03〜05・08・16・20〜22・25・29〜31 章）、**C**: 周辺（01・02・06・07・17〜19・23・24・26・27・34・35 章）。

### 章ごと（(a)(b)(c)(d)(f)。根拠の `path:line` は書く前に確かめた）

| 章 | 重み | a | b | c | d | f | 根拠 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | C | | | ○ | ● | | `01-learning-path.md:29` は basics.csv と SVG を作ると書くが埋め込まない。数値例は `:41` の 1 つ（0.632 V） |
| 02 | C | | | ○ | | | `02-environment.md:22` のコマンドに期待出力が無い |
| 03 | B | ○ | ● | ● | | | `03-language.md:13` は式を与えるだけ。`:40` の例は「実行未確認」 |
| 04 | B | | ○ | ● | ● | | `04-acausal.md:21` は等式の列挙。数値例は追加節 `:38` の 1 つ。`:30` は「結果は第9章」と文字で参照 |
| 05 | B | | ● | ○ | ● | | `05-numerics.md:32` は「図の青はEuler、赤は解析解」と書くが画像が無い。`:29` のインデックスと剛性は 1 文ずつ（例は追加節 `:41-43`） |
| 06 | C | ○ | | ● | ○ | | `06-design.md:32` は basics.py の実行。`:42` の置換例は未実行 |
| 07 | C | ● | | ● | ○ | | `07-msl.md:7`・`:10`・`:13` の Blocks・Electrical・Thermal が各 1〜2 文 |
| 08 | B | | | | ● | | `08-basic-models.md:31`〜`:44` に数値が多いが図は 0 |
| 09 | A | ● | ● | ● | ● | | `09-fluid-media.md:13` に圧損の式が無い。`:30` の 14.6 kg/s は導出も図も無い |
| 10 | A | ○ | ● | ○ | ● | | `10-building-thermal.md:31` に「グラフは未掲載」。`:7` の式は導出が無い |
| 11 | A | ○ | ○ | ○ | ● | | `11-buildings.md:23` は 1 行の式。`:51` の SimpleHouse の結果は文だけ（図は CI の成果物が無く作れない。5 節） |
| 12 | A | ○ | ○ | ● | | ○ | `12-ibpsa.md:24` の Q = m_dot cp ΔT に数値例が無い（数値行 0） |
| 13 | A | ○ | ○ | ● | | | `13-aixlib.md:24` の配管の式に数値例が無い。演習 13 の「二つ」と解答の不一致（S042 の積み残し） |
| 14 | A | ● | ● | ● | ● | | `14-clara.md:22` は式 1 つ。数値は演習の 200 kW（`:42`）だけ |
| 15 | A | ● | ● | ● | ● | | `15-vclib.md:22` は COP の定義だけ。`36-integrated-hvac.md:49` の固定 COP=3 の位置づけがどこにも書かれていない |
| 16 | B | | | ● | ● | | `16-library-comparison.md:24` は式 1 つ。比較表は `:28` のリンク先 |
| 17 | C | | | ● | | | `17-other-domains.md:24` は式 1 つ |
| 18 | C | | | ○ | | | `18-fossee.md:24` は式 1 つ。表は `:55` の 1 つ |
| 19 | C | | | ● | | ○ | `19-ide-history.md:24` は式 1 つ。年表は `:48` で【未確認】 |
| 20 | B | ○ | | ● | ● | | `20-fmi.md:21` の図は 20〜25 章で同一の汎用図。FMU の ZIP 構成を一覧する図表が無い |
| 21 | B | | ○ | | ● | | `21-fmu-export.md:10` に 3 つの数値（0.96 K・0.0924 K・5.79e-4 K）が 1 段落に入る。図は無い |
| 22 | B | | | ○ | ● | | `22-python-fmu.md:24` は入力 CSV へのリンクだけ。`data/fmi/feedthrough_result.svg` は本文から参照されない |
| 23 | C | | | ● | ○ | | `23-rust.md` に数値例が無い。ライフサイクルの順序を示す図が汎用図 |
| 24 | C | | | ● | ● | | `24-ssp.md:10` は ZIP 構造を文で書く。ツリーの図表が無い |
| 25 | B | ● | ● | ● | ● | | `25-cosimulation.md:24` は疑似コード。`:34` の 5.68e-14 K が唯一の数値。「この教材に自作の双方向 master は無い」 |
| 26 | C | | | | ● | | `26-openfoam.md:31` の収束の値は文だけ（2,491 字で他章より厚い） |
| 27 | C | | | ○ | ● | | `27-rumoca.md:52` の解析解との差は文だけ |
| 28 | A | ● | ● | ● | ● | ● | `28-controls.md:7` は PID の式だけ（933 字）。`:27` は試験の件数だけ。`:42` の一次資料が Modelica 言語仕様 |
| 29 | B | | | ● | ○ | ● | `29-modbus.md:41` の一次資料が仕様の一覧ページ。レジスタの表が無い |
| 30 | B | | | ● | | ● | `30-bacnet.md:41` が bacnet.org のトップ |
| 31 | B | | | ● | ○ | ● | `31-knx.md:42` が knx.org のトップ |
| 32 | A | | | | ● | | `32-integration.md:46` の CSV と SVG はリンクだけで埋め込まない |
| 33 | A | ● | ● | ● | ● | ● | `33-validation.md:7` は利得の 1 式だけ（989 字）。`:43` の一次資料が出版物の一覧ページ |
| 34 | C | | | | | ● | `34-ip-cases.md:48` に官庁の一次公報は未取得と書く。未確認 5 |
| 35 | C | | | ● | | | `35-fmu-distribution.md:28` の `sha256sum` は例が無い |
| 36 | A | | ○ | ○ | ● | | `36-integrated-hvac.md:61` は `hvac_temperature.svg` を名前で挙げるだけ。`:83` の Sources の後に `:90` の節が続く |

### 全章に共通するもの

| 記号 | 足りないもの | 根拠 |
| --- | --- | --- |
| (e) | 問が 2 問前後。同じヒントの定型が 12 本。主軸の 11〜15 章に実行を伴う問が無い | 2 節の「演習問」の列。`grep -c "ヒント：対象の境界・変数・単位を先に整理する" book/exercises/*.md` で 12 本。`book/exercises/11-buildings.md` は 3 つの文だけの本問 |
| (g) | 前提の章と次の章へのリンクが無い。「前提」の欄は T2 の 13 章で同一の文 | 他章への Markdown リンクは 1 行（2 節） |
| (h) | 用語集 15 語に対し、本文の専門語が 50 以上ある（`時定数`・`ヒステリシス`・`potential`・`stream`・`剛性`・`SSP`・`DPT`・`MBAP`・`優先度`・`wallHeatFlux`・`比エンタルピー`・`過熱度`・`蒸発器`・`凝縮器`・`膨張弁`・`圧縮機` など。多くが 1〜3 章にしか出ない） | `book/glossary.md`、章の `grep -c` |
| (f) | 新しい文で【未確認】の記号が使われていない（`【未確認】` は章に 0、「未確認」が 17） | `grep -c "【未確認】" book/chapters/*.md` が全章 0 |
| 書式 | 01〜10 章は敬体、11〜36 章は常体と体言止め。章ごとに違う | 例 `01-learning-path.md:4` と `20-fmi.md:7`。統一は 8 節で所有者に確かめる |

### 主軸を優先した重み付け

作業の順番を決める点数は、(足りない記号の数) × (重み: A=3、B=2、C=1)。点数が高いのは 28・33 章（●5）、09・14・15 章（●4）、25 章（B、●4）。25 章は手元の Python だけで確かめる玩具の master が作れるので第 2 波の P9 に入れる。10 章は●が 2 つだが、主軸の入口で Python 版が作りやすく、「グラフは未掲載」が明示されているので第 1 波に入れる。11 章（A）は図に外部ツールが要るので波を送る（5 節）。

## 4. 章の型（テンプレート）

厚くした後の 1 章の標準。置き場は `doc/plan/book-chapter-template.md`（骨格の P0 が作る。`book/chapters/` に `.md` を置くと `build_slides.py` が章として扱うので置かない）。

### 見出し（H2）と分量

| # | H2 の見出し（先頭の語） | 分量の目安 | 中身 |
| --- | --- | --- | --- |
| 1 | 学習目標・前提・時間 | 150〜250 字 | 目標 2〜3 個（測れる動詞）。前提の章へのリンク（`[05](05-numerics.md)`）。時間（分）。次の章へのリンク 1 つ |
| 2 | 原理 | 400〜700 字（長ければ 2 つの H2 に分ける） | 概念を 4〜6 文で。変数表（記号・意味・単位）。式はコードの書き方（`C*der(T)=…`）か平文。LaTeX は使えない（スライドに数式の描画が無い） |
| 3 | 式の導出と単位の確認 | 300〜600 字 | 保存則から式までを番号つきの手順で。各項の単位が同じ次元（例 W）になる確認 |
| 4 | 数値例 | 300〜600 字 | 与える値 → 手計算 → 結果 → 妥当性の確認。**同じ値をスクリプトが出す**（5 節の CLAIMS） |
| 5 | 構成図 | mermaid 1 つ以上と説明 100〜200 字 | 章固有の図。20〜25 章のような汎用図、定型の説明文は使わない |
| 6 | 実行 | コマンド 1〜3 本 | リポジトリ直下から動くもの。`tests/test_book_commands.py` が実在を見る |
| 7 | 期待結果と図の読み方 | 図 1〜2 と 200〜400 字 | `![説明](../../data/<topic>/<name>.svg)`。軸・単位・合格の目安。数値は出力か CI の run ID つき。「実行した / 合成 fixture / loopback / 未実行」のどれかを書く |
| 8 | よくある誤りと切り分け | 200〜400 字 | 症状 → 原因 → 確かめるコマンドを 3 件前後 |
| 9 | 演習 | 100〜200 字 | 演習ファイルへのリンクと、問の題名の一覧 |
| 10 | まとめと次の章 | 100〜200 字 | 3 点のまとめと前後の章へのリンク |
| 11 | 制約と出典 | 可変 | 確認日、版、【未確認】の一覧、`[n] URL 確認日` の Sources |

- **H2 は 11〜14 個**。今の平均 10.7（36 章で 384 枚）から、厚くする章で 2〜4 枚増える。1 枚の本文は 100〜900 字に収める（長い枚はスクロールになる）。
- 追加の説明は `###` ではなく `##` にする。`###` は直前の H2 の枚に入るので、今の「版と出典」の枚のように 1 枚が長くなる。
- 章の最後を Sources にしない。「制約と出典」を最後の H2 にする。
- `book/chapters/` の `.md` は章だけ。ファイル名は `NN-<slug>.md` のまま変えない。
- 字数の目標（本文。2 節の「字」と同じ数え方）: 重み A は 3,500〜5,000 字、B は 2,500〜4,000 字、C は 2,000〜3,500 字。いまの 36 章の合計 48,662 字が、全体で 1.8〜2.5 倍（約 9〜12 万字）になる見込み【推測。上限は 8 節の所有者の判断】。

- **章ごとの成果物（S053 から）**: 章を組み直したら、`src/marimo/chNN_<slug>.py`（marimo ノートブック 1 本。スライド・解説へのリンク・図・対話・`.mo` の実行。型と約束は [src/marimo/README.md](../../src/marimo/README.md)）と、図解 HTML 1 枚 `book/figures/explainers/chNN-<slug>.html`（本文と既存の図・数値に合わせ、新しい数値を作らない。作り方は `.claude/skills/visual-explainer/`）を足し、章の「演習」の節に両方への相対リンクを 1 行置く。`tests/test_marimo_notebooks.py` が、マーカーのある章に両方があることを見る。

### 最低の数

| 項目 | A | B | C |
| --- | --- | --- | --- |
| 数値例（手計算＋スクリプトで一致） | 2 | 1〜2 | 1 |
| 結果の図（コードが `data/` に生成。本文に埋め込み） | 2 | 1 | 実行できるコードがあれば 1。無ければ 0 とし、理由を本文に書く |
| mermaid（章固有） | 1 | 1 | 1 |
| 演習の問 | 5 以上 | 4 以上 | 3 以上 |
| 外部 URL（一次情報、確認日つき） | 新しい事実ごとに 1 | 同左 | 同左 |
| 用語集への新語（統合役への引き継ぎ） | 2〜5 | 2〜5 | 2〜5 |

演習の 1 問は、題名・問題・ヒント・解答と評価基準。種類を混ぜる（計算・実行・読解・誤り探し・発展）。定型のヒントは使わない。数値の答えは図と同じスクリプトが出した値にする。

### 守るべき制約（壊すと落ちるもの）

| 制約 | 根拠 |
| --- | --- |
| 1 章あたり H2 が 8 以上 | `scripts/validate_repository.py` の `fewer than 8 slides` |
| 章ごとに mermaid が 1 つ以上。描画できて、画面と印刷で幅と高さが 0 でない | `tests/browser_ui.py:106` の `test_all_chapter_mermaid_syntax`（CI の browser ジョブ）。ラベルに HTML タグを書かない（`<br/>` は 26 章で使用）。`securityLevel: 'strict'` |
| 生の HTML を書かない | `scripts/build_slides.py` は `MarkdownIt('commonmark', {'html': False})`。表は使える |
| 数式の描画が無い | `slides/assets/` に KaTeX などが無い。式はコード書式か平文 |
| 章内リンクの `#見出し` | `scripts/validate_repository.py` が `slug()` で突き合わせる。**見出しを改名すると、同じ章の中のリンクが切れる**。他ファイルから章の見出しへ張ったリンクは今 0 件（`git grep -n "chapters/[0-9][0-9]-[a-z-]*\.md#"`） |
| 画像のリンク | `build_slides.py` が相対パスを付け替える（`tests/test_slides.py:10-21`）。`validate_repository.py` が実在を見る。`slides/assets/slides.css` に `img` の規則が無いので、幅の広い SVG は枠をはみ出す（P0 が直す） |
| 本文のコマンド | `tests/test_book_commands.py`: `import x` が標準ライブラリか、リポジトリ直下か `cd` した先にあること。`python3 <path>.py`・`-p test_x.py`・`unittest tests.x` が実在すること |
| 章の数と名前 | `validate_repository.py` が `book/chapters/[0-9][0-9]-*.md` と `slides/chapters/*.html` の 36 対 36 を見る |
| ノートブックと図解 | マーカー（`chapter-type: v2`）のある章に `src/marimo/chNN_*.py` と `book/figures/explainers/chNN-*.html` が要り、章の本文がそれぞれへ張る。`tests/test_marimo_notebooks.py`（S053）。CI の `marimo` ジョブ（`marimo check` とスクリプト実行） |
| 新しい試験 | `tests/validation_groups.json` に登録する（`tests/test_repro_capstone.py:29` が、未登録の試験を落とす）。登録は P0 が 2 本まとめて行い、他のパッケージは試験ファイルを増やさない |
| 件数の記載 | 「384 枚」は `README.md:7`・`:28`・`:129`・`:145` と `doc/reports/STATUS.md:49`・`:54` にある。試験は件数を固定していない。波の統合役が数え直す |

### スライドの枚数の見積もり

| 時点 | 章 | 1 章あたりの増加 | 合計 |
| --- | --- | --- | --- |
| 今 | 36 | — | 384 枚 |
| 第 1 波の後 | 11 章（01・05・08・09・10・14・15・28・32・33・36） | 平均 +2（36 章は 18 枚のまま整理） | 約 400 枚 |
| 第 2 波の後 | 17 章（02・03・04・06・07・11〜13・16・17・20〜22・25・29〜31） | 平均 +2 | 約 435 枚 |
| 第 3 波の後 | 8 章（18・19・23・24・26・27・34・35） | 平均 +2 | 約 450 枚（430〜480） |

【推測】型の H2 の数（11〜14）と、今の 9〜12 の差から出した。実際は波ごとに `python3 scripts/build_slides.py` の出力（`built 36 chapters / N slides`）を数える。

## 5. 決まり（品質の約束）

[CLAUDE.md](../../CLAUDE.md) の 3・4 節を、本編を厚くする作業の言葉にしたもの。

1. **数値は、コードの出力か CI の記録で確かめた値だけ。** 本文に書く計算値は、`src/Python/figures/fig_<topic>.py` が出力する値と同じ文字列で書く。モジュールに `CLAIMS`（本文に現れるべき文字列）を持たせ、試験 `tests/test_book_figures.py` が、その文字列が対象の章・演習に含まれることを確かめる。コードの数字を変えると、本文が古くなったことを試験が知らせる。
2. **CI の値は転記と明示する。** `RECORDED = [(文字列, 記録の path, 出典の run ID)]` に書く。試験が、記録の path に文字列があることを確かめる（例: `doc/reports/STATUS.md:27` の `127`）。本文には run の ID か S 番号を添える。
3. **外部ツールが要る結果**（OpenModelica・OpenFOAM・FMPy・Rumoca）は、CI の記録か既存の検証報告からだけ引く。手元で `omc` を実行して新しい数値を載せるのは、8 節の判断 1 が出てから（2026-12-09 に「採る」と判断。P15、S112）。それまでは Python の独立した実装（「Python による同じ式の別実装」と明記）で図を作り、CI の数値とどれだけ違うかを書く。一致を前提にしない。
4. **新しい事実**（規格・ライブラリ・版・物性値・URL）は、一次情報の本文を取得して確かめ、`[n] URL（確認日 YYYY-MM-DD UTC）` を `book/references.md` か `doc/research/sources-book.json`（統合役が作る）に載せる。検索の抜粋だけで書かない。取れなければ **【未確認】** と書き、断定しない。章の新しい文では「未確認」ではなく【未確認】の形にする。
5. **図はコードから生成する。** 手で書いた座標や数値を SVG に入れない。置き場は `src/Python/figures/fig_<topic>.py`、出力は `data/<topic>/`（CSV と SVG を一緒に）。SVG の決まり: `viewBox` つき、`<title>` と `<desc>` つき、`<script>` なし、1 本 40 KB 以下、同じ入力で同じバイト列。SVG の文字は英数字と単位（既存の `data/basics/basics.svg` と同じ。日本語のフォントが無い環境で崩れない）で、日本語の説明は本文の下に書く。色だけで区別せず、線の種類も変える。本文には `![説明](…)` の説明文と、「何を見る図か」の文を書く。
6. **既存の `data/` と `src/` は読むだけ**（`data/basics`・`data/hvac`・`data/fmi`・`data/thermal-native`、`src/Python/examples`・`controls`）。変える必要が出たら統合役に頼む（既存の試験が決定性を見ている: `tests/test_repro_capstone.py`、`tests/test_thermal_native_fmi.py`）。
7. **結果の区分を書く。** 結果を述べる段落ごとに「実行した（手元 / CI の run ID）」「合成 fixture」「loopback」「未実行」のどれかを書く。Python の別実装の成功を、OpenModelica・FMU・CFD の成功と書かない。
8. **実設備に接続する手順を書かない。** 通信はループバックとモックだけ。
9. **日本語は yomiyasu の規則で書く**（`~/.agents/skills/yomiyasu`、3.4.1。補助動詞と形式名詞はひらがな、主述を合わせる、比喩を避ける）。書いた章に `python3 ~/.agents/skills/yomiyasu/scripts/yomiyasu_lint.py <file>` をかけ、候補を見直す。敬体 / 常体は、その章がいまの文体を保つ。
10. **Markdown**: 見出し・リスト・表・コードブロックの前後を空行にする。見出しの改名は自分の章の中だけ。他の章へのリンクは**ファイル名だけ**（`05-numerics.md`）で張り、他の章の見出しの `#` を使わない。
11. **統合役への引き継ぎ**（6 節）を、パッケージごとに 1 ファイルで残す。共有ファイル（用語集・references.md・book/index.md・slides/・索引・計画・manifest・`tests/validation_groups.json`）に触らない。

## 6. 作業パッケージ

1 パッケージ＝ Sonnet / high のワーカー 1 体が 1 回で終える大きさ。**持ち分のファイルはパッケージ間で重ならない。** 見積もり: 小＝章 2 つ以下で図なし、中＝章 2〜3 とモジュール 1〜2、大＝章 4 以上か調査を伴う。

### 一覧

| ID | 波 | 持ち分の章と演習 | 新しく作るファイル | やること | 図（生成 → 出力） | 完了の条件 | 見積 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P0 骨格 | 1a | なし（共有ファイルを触る唯一のパッケージ） | `src/Python/figures/svgplot.py`、`scripts/build_figures.py`、`tests/test_book_figures.py`、`tests/test_book_shape.py`、`doc/plan/book-chapter-template.md`、`doc/plan/book-handoff/_TEMPLATE.md`。編集: `tests/validation_groups.json`（core に 2 本）、`slides/assets/slides.css`（`img` の規則） | 図と数値の共通のしくみと、章の型の検査を作る | なし | 7 節の P0 | 中 |
| P1 建物熱 | 1b | 10 章、演習 10 | `fig_room_control.py` | 一室モデルの導出、時定数、定常点、ヒステリシスの周期、RoomControl の Python 版 | `data/room-control/` | 7 節の P1 | 中 |
| P2 流体 | 1b | 09 章、演習 09 | `fig_pipe_flow.py` | 圧損、レイノルズ数、流量と圧力差の関係、CI の 14.6 kg/s との比較 | `data/pipe-flow/` | 7 節の P2 | 中 |
| P3 冷凍空調・蒸気 | 1b | 14・15 章、演習 14・15 | `fig_heat_pump_cop.py`、`fig_rankine_balance.py` | COP の定義、カルノー COP、実機との比、固定 COP=3 の位置づけ、蒸気サイクルの収支 | `data/heat-pump-cop/`、`data/rankine-balance/` | 7 節の P3 | 中 |
| P4 制御 | 1b | 28 章、演習 28 | `fig_controls_step.py` | PID の離散形、飽和とアンチワインドアップ、オンオフの切替回数、1 ステップ MPC を同一プラントで比較 | `data/controls-step/` | 7 節の P4 | 中 |
| P5 検証・推定 | 1b | 33 章、演習 33 | `fig_identification.py` | 利得の推定の誤差伝播、1R1C のパラメータ同定、感度、不確かさ、保存則の残差 | `data/identification/` | 7 節の P5 | 中 |
| P6 基礎の数値 | 1b | 01・05・08 章、演習 01・05・08 | `fig_numerics.py` | 既存の `basics.svg` の埋め込み、Euler の誤差と刻み、陽解法の安定の限界、ばねと熱の図と収支 | `data/numerics/` | 7 節の P6 | 中 |
| P7 総合 | 1b | 32・36 章、演習 32・36 | `fig_capstone_sweep.py` | 既存の 3 つの図の埋め込み、章の並べ替え、離散収支の導出、熱抵抗の掃引と快適性・電力量のトレードオフ | `data/capstone-sweep/` | 7 節の P7 | 中 |
| P8 通信 | 2 | 29・30・31 章、演習 29・30・31 | `fig_register_encoding.py` | レジスタの符号化の表、float32 のバイト順、DPT 9.001 の量子化誤差、優先度配列の表。一次情報の差し替え | `data/register-encoding/` | 共通の完了条件＋表の数字がコードの出力と一致 | 中 |
| P9 FMU・連成 | 2 | 20・21・22・25 章、演習 20・21・22・25 | `fig_thermal_plant_euler.py`、`fig_cosim_step.py` | ThermalPlant の陽的オイラーと解析解（0.96 K と 0.0924 K の再現）、玩具の双方向 master で刻みと誤差、代数ループ。20 章の汎用図の差し替え | `data/thermal-plant-euler/`、`data/cosim-step/` | 共通＋CI の数値（`21-fmu-export.md:10`）と Python の値の差を本文に書く | 大 |
| P10 建築設備ライブラリ | 2 | 11・12・13 章、演習 11・12・13 | `fig_pipe_heat_transport.py` | 熱輸送 Q = m_dot cp ΔT と輸送遅れの数値例、依存の読み方（`uses`）の手順、Buildings の SimpleHouse の CI 値の整理（図は作らない） | `data/pipe-heat-transport/` | 共通＋演習 13 の「二つ」の食い違い（S042）の扱いを所有者の判断に従って直す | 中 |
| P11 比較・分野地図 | 2 | 16・17 章、演習 16・17 | `fig_catalog_matrix.py` | `catalog/libraries.json` から比較表を生成して本文に載せる。選定の手順を数値例にする（N_runs × t_run） | `data/catalog-matrix/`（CSV と表の Markdown） | 共通＋表が `build_catalog.py` の出力と一致 | 中 |
| P12 言語入門 | 2 | 02・03・04・06・07 章、演習 02・03・04・06・07 | なし（図は新規に作らない。計算は P6 のモジュールに依存しない） | 式の導出、方程式数の数え方、継承と置換の例の整理、MSL の部品の地図。スニペットの実行は、判断 1 の結果に従う | なし | 共通。スニペットの検査は 8 節の判断 1 | 大 |
| P13 連成・CFD・SSP・Rust・Rumoca | 3 | 23・24・26・27 章、演習 23・24・26・27 | `fig_recorded_convergence.py` | CI の記録（run ID つき）を図にする、ZIP 構造のツリー、Rust の所有権の順序の図、Rumoca の解析解比較 | `data/recorded-convergence/` | 共通＋`RECORDED` が記録と一致 | 大 |
| P14 調査系 | 3 | 18・19・34・35 章、演習 18・19・34・35 | `fig_sha256_example.py` | 一次情報の取得と【未確認】の整理、SHA-256 の実例、年表。事実の追加は一次 URL つき | `data/sha256-example/`（FMU が要る部分は取得済みのときだけ） | 共通＋追加した事実の全部に URL と確認日 | 大 |
| P15 Modelica 側の結果図（条件つき） | 3 | 03・08・09・10 章に節を足す（P12・P6・P2・P1 の後に回す） | `fig_modelica_results.py` | 手元の `omc` の実行結果から図を作り、CI の数値と照合 | `data/modelica-results/` | 判断 1 が「採る」の場合だけ。CI の数値と一致しなければ載せない **【完了（S112、2026-12-09）。手元の omc 1.27.2・MSL 4.1.0 の CSV を `data/modelica-results/` に置き、図 4 枚を 03・08・09・10 章の「期待結果と図の読み方」に足した。CI と照合した 16 項目は全部一致（一致しない値は build が止まる）。節は足さず（03・08 章は H2 が 14）、章の字数は 03 が 3999（±0）、08 が 6523（±0）、09 が 4999（+93）、10 が 3476（+287）で、03・08 は図と読み方を表の中に置いた。】** | 中 |

「共通の完了条件」: (1) `python3 -m unittest tests.test_book_figures tests.test_book_shape tests.test_book_commands -v` が通る、(2) `python3 scripts/build_figures.py --check` が差分 0、(3) `.venv/bin/python scripts/validate_repository.py` が 0 errors、(4) `.venv/bin/python scripts/build_slides.py --source book/chapters --output <一時のフォルダ>` が通り、自分の章の H2 が 11〜14、(5) 型の最低の数（4 節）を満たす、(6) 引き継ぎのファイルを書く、(7) 本文の新しい文に `yomiyasu_lint.py` をかけた。

### 統合役への引き継ぎ（`doc/plan/book-handoff/P<N>.md`）

パッケージごとに、自分のファイル 1 本を新しく作る（共有ファイルは触らない）。見出しは次の 7 つ。

1. 用語の追加: `用語 | 定義（1〜2 文） | 初出の章` → 統合役が `book/glossary.md` に足す
2. 出典の追加: `番号案 | URL | 確認日 | 取得状態 | 裏づける事実 | 本文の位置（path:line）` → `book/references.md` と `doc/research/sources-book.json`
3. スライド: 章ごとの H2 の数（前 → 後）
4. 追加・変更したコマンド、`data/` のファイル、モジュール
5. 【未確認】の一覧と、書き手に確かめたい点
6. 他の章・他のパッケージへの依頼（例: 「09 章に 14.6 kg/s の記述が残る。P2 の節に合わせる」）
7. 見つけた食い違い（本文と本文、本文とコード）

### 作業の進め方（全パッケージ共通）

- 全員が同じ worktree（波ごとに `feature/sNNN-book-waveN`）で、**持ち分のファイルだけ**を編集する。コミットはしない。差分を残し、統合役がパッケージごとに `git add <持ち分>` でコミットする（S030 のやり方）。
- 重い検査（`mise run check`、`mise run lang:test`）は回さない。`uptime` の load average が 10 を超えるときは `python3 -m unittest` も 1 本ずつ。
- `slides/` は触らない。章の枚数は一時のフォルダへ `build_slides.py` を出して数える。
- 共有ファイルが要ると分かったら、引き継ぎの 6 に書いて、自分では触らない。
- 章ごとに `src/marimo/chNN_<slug>.py` と図解 HTML 1 枚を作る（4 節。S053）。手本は `src/marimo/ch09_pipe_flow.py`・`ch10_room_control.py`。ノートブックは、章の図のモジュール（`fig_<topic>.py`）を import して呼び、数値や図を作り直さない。`.mo` の実行は `common.run_modelica` を使い、ボタンを押したときだけ動かす。`tests/test_marimo_notebooks.py` は触らず、CI の `marimo` ジョブ（`scripts/marimo_check.sh`）で確かめる。手元では、CPU 使用率が 60% 以下のときに、自分の 1 本だけをスクリプトとして 1 回実行する。

## 7. 順序（波）

| 波 | 同時に動かす体数 | パッケージ | 章 | 波の終わりの統合と検査 |
| --- | --- | --- | --- | --- |
| 1a | 1 | P0 | なし | 親が P0 の差分を確かめて feature ブランチにコミット。`python3 -m unittest tests.test_book_figures tests.test_book_shape -v`、`validate_repository.py`。P1〜P7 の worktree はこの後に切る |
| 1b | 7 | P1〜P7 | 01・05・08・09・10・14・15・28・32・33・36 | 統合役が用語・出典・スライドの枚数を集め、`glossary.md`・`references.md`・`sources-book.json` に足す。`python3 scripts/build_slides.py`、`build_catalog.py build`、`validate_repository.py`、`mise run check`、`check_docs.py`、README・STATUS の枚数、`scripts/handoff.py build/verify`。CI の `browser`（mermaid と画像）まで確かめて main に入れる |
| 2 | 5 | P8〜P12 | 02・03・04・06・07・11〜13・16・17・20〜22・25・29〜31 | 同上。P12 の判断 1 の結果を反映 |
| 3 | 2〜3 | P13・P14（判断 1 が出れば P15） | 18・19・23・24・26・27・34・35（と 03・08・09・10 の追加節） | 同上。事実の追加が多いので、レビュー（Opus / medium）を先に回す |
| 4 | 1 | 統合の最後 | 全章 | 全体の読み直し（`ponytail-review`）、用語集の重複と太字、README の枚数、`book/index.md` の説明、章の型の検査を全章に広げる（マーカーの無い章がないか）、`rebuild.md` の進捗の表 |

各波の前に `uptime` を見る。波の途中で CI の run を回す必要はない（main に入れるとき 1 回）。

### 第 1b 波は S050〜S064 で済んだ（章とセッションの対応）

2 節の棚卸しの表は当時の記録で、直さない。組み直した 11 章は次のとおり。統合（S067）の結果は [wave1b-open-points.md](book-handoff/wave1b-open-points.md)（【未確認】と判断待ち）と、各 `P<N>.md`（用語・出典・食い違い）。

| パッケージ | 章 | セッション | 図のモジュール | 本文の H2（前 → 後） |
| --- | --- | --- | --- | --- |
| P1 | 10 | S050 | `fig_room_control.py` | 9 → 11 |
| P2 | 09 | S051 | `fig_pipe_flow.py` | 9 → 12 |
| P3 | 14 | S055 | `fig_rankine_balance.py` | 11 → 13 |
| P3 | 15 | S056 | `fig_heat_pump_cop.py` | 11 → 14 |
| P4 | 28 | S057 | `fig_controls_step.py` | 11 → 14 |
| P5 | 33 | S058 | `fig_identification.py` | 11 → 14 |
| P6 | 05 | S059 | `fig_numerics.py` | 9 → 13 |
| P7 | 36 | S061 | `fig_capstone_sweep.py` | 18 → 18 |
| P6 | 08 | S062 | `fig_numerics.py`（05 章と共用） | 9 → 14 |
| P6 | 01 | S063 | なし（`data/basics/basics.svg` を埋め込み） | 9 → 13 |
| P7 | 32 | S064 | `fig_integration_clock.py` | 12 → 14 |

統合（S067）は、出典を [38]〜[63] に整理し（`book/references.md`、`doc/research/sources-book.json`）、用語集に 50 件を足した。スライドは 36 章 415 枚。

### 第 2 波は S065〜S083 で済んだ（章とセッションの対応）

組み直した 17 章は次のとおり（章の数は、依頼の「16 章」でなく 17 章）。統合（S086）の結果は [wave2-open-points.md](book-handoff/wave2-open-points.md)（【未確認】42 件と判断待ちの群 a〜m）と、各 `P<N>.md`・`P9-ch20.md`・`P9-ch22.md`・`P9-ch25.md`（用語・出典・食い違い）。

| パッケージ | 章 | セッション | 図のモジュール・数を守るもの | 本文の H2（前 → 後） |
| --- | --- | --- | --- | --- |
| P8 | 29 | S065 | `fig_register_encoding.py` | 11 → 14 |
| P10 | 11 | S066 | `fig_pipe_heat_transport.py` | 11 → 14 |
| P8 | 30 | S068 | `fig_register_encoding.py`（29 章と共用） | 12 → 14 |
| P10 | 12 | S069 | なし（11 章のモジュールの値を引く） | 11 → 13 |
| P8 | 31 | S071 | `fig_register_encoding.py`（29・30 章と共用） | 12 → 13 |
| P10 | 13 | S072 | なし（同上） | 11 → 14 |
| P11 | 16 | S073 | `fig_catalog_matrix.py` | 11 → 14 |
| P9 | 21 | S074 | `fig_thermal_plant_euler.py` | 11 → 14 |
| P9 | 25 | S075 | `fig_cosim_step.py` | 10 → 12 |
| P11 | 17 | S076 | `fig_catalog_matrix.py`（16 章と共用） | 11 → 13 |
| P9 | 22 | S077 | `fig_fmu_io.py`（計画に無い） | 11 → 13 |
| P9 | 20 | S078 | `fig_fmu_anatomy.py`（計画に無い） | 10 → 14 |
| P12 | 03 | S079 | `src/Modelica/model_counts.py` と試験（計画に無い） | 9 → 14 |
| P12 | 04 | S080 | `tests/test_ch04_connection_equations.py`（計画に無い） | 9 → 13 |
| P12 | 06 | S081 | `tests/test_ch06_package_structure.py`（計画に無い） | 9 → 14 |
| P12 | 07 | S082 | `src/Modelica/msl_usage.py` と試験（計画に無い） | 9 → 12 |
| P12 | 02 | S083 | `src/Python/examples/env_inventory.py` と試験（計画に無い） | 9 → 14 |

統合（S086）は、出典を番号を振り直さずに登録し（[70]〜[77]、[90]〜[95]、[100]〜[104]、[110]〜[118]、[120]〜[123]、[130]〜[134]、[140]〜[142]、[150]〜[154]、[160]〜[162]・[164]、[170]〜[177]、[180]〜[183]、[190]〜[194]、[200]〜[203]、[210]〜[219]、[220]〜[223]。17 章が引く旧番号 [23]〜[27] も `references.md` に載せた）、用語集に 69 件を足し、01 章の章の地図を 27 章にした。スライドは 36 章 467 枚。第 3 波（P13・P14）は次の節。

### 第 3 波は S084〜S092 で済んだ（章とセッションの対応）

組み直した 8 章は次のとおり。**これで 36 章すべてが章の型に組み直された**。統合（S093）の結果は [wave3-open-points.md](book-handoff/wave3-open-points.md)（【未確認】36 件と判断待ちの群 a〜m）と、3 つの波の入口 [open-points-index.md](book-handoff/open-points-index.md)、各 `P13*.md`・`P14*.md`（用語・出典・食い違い）。

| パッケージ | 章 | セッション | 図のモジュール・数を守るもの | 本文の H2（前 → 後） |
| --- | --- | --- | --- | --- |
| P13 | 26 | S084 | `fig_recorded_convergence.py` | 11 → 14 |
| P13 | 23 | S085 | `fig_rust_fmi_order.py`（計画に無い） | 10 → 13 |
| P13 | 24 | S087 | `fig_ssp_tree.py`（計画に無い） | 10 → 14 |
| P13 | 27 | S088 | `fig_recorded_convergence.py`（26 章と共用） | 11 → 13 |
| P14 | 35 | S089 | `fig_sha256_example.py` | 11 → 14 |
| P14 | 19 | S090 | `fig_timeline.py`（計画に無い） | 12 → 14 |
| P14 | 18 | S091 | `fig_fossee_map.py` と `tests/test_ch18_fossee.py`（計画に無い） | 12 → 12 |
| P14 | 34 | S092 | `fig_ip_inventory.py`（計画に無い） | 11 → 13 |

統合（S093）は、出典を番号を振り直さずに登録し（[230]〜[235]、[240]〜[242]、[250]〜[253]、[260]、[270]〜[275]、[280]〜[287]、[300]〜[306]。18・19・34 章が引く旧番号 [30]〜[37] も `references.md` に載せ、これで本文の `[n]` が `references.md` に無い番号は 0）、用語集に 29 件を足し、01 章の章の地図を 35 章（4 つの表）にし、`test_book_shape.py` を 36 章すべてのマーカーと `book/index.md` の行（章のファイルが 1 回ずつ、今の H1 と合う題）の検査にした。スライドは 36 章 486 枚。第 4 波の「章の型の検査を全章に広げる」はここで済んだ。

### 第 1a 波: P0 骨格（先に 1 人、単独）

**対象ファイル**（すべて P0 の持ち分）: `src/Python/figures/svgplot.py`、`scripts/build_figures.py`、`tests/test_book_figures.py`、`tests/test_book_shape.py`、`doc/plan/book-chapter-template.md`、`doc/plan/book-handoff/_TEMPLATE.md`。共有ファイルの編集は P0 だけに許す: `tests/validation_groups.json`（core に上の 2 本を足す）、`slides/assets/slides.css`（`.slide img{max-width:100%;height:auto;background:#fff}` 程度）。

**やること**

1. `svgplot.py`（標準ライブラリのみ）: 折れ線・階段・棒・散布の図を 1 つの関数群で。軸の目盛を切りのよい値に、単位つきの軸名、凡例、`<title>`・`<desc>`、`role="img"`、`viewBox`、固定の小数桁、長い系列は間引き、SVG 1 本 40 KB 以下。色は固定の 4 色と線種（実線・破線・点線・一点鎖線）。文字は英数字。
2. 図のモジュールの規約（`fig_<topic>.py`）: `TOPIC`（`data/` の下のフォルダ名）、`CHAPTERS`（本文と演習の path のリスト）、`build(out_dir) -> dict`（ファイルを書き、本文に載せる値を返す）、`CLAIMS(values) -> list[str]`（本文に現れるべき文字列）、省略可の `RECORDED`（5 節の 2）。`python3 src/Python/figures/fig_x.py [--output DIR]` で単独実行できる（`svgplot` に `main()` の補助を入れる）。
3. `scripts/build_figures.py`: `fig_*.py` を見つけて全部実行する。`--check` は一時のフォルダに作って `data/` の同名ファイルとバイト比較し、違えば 1 を返す。
4. `tests/test_book_figures.py`: (i) 標準ライブラリの一時フォルダに偽のモジュールを置いて、svgplot の出力が XML として読めて `viewBox`・`<title>`・`<desc>` があり `<script>` が無いこと、2 回作って同じバイト列であること。(ii) 実際の `fig_*.py` をすべて見つけ、`CLAIMS` の文字列が `CHAPTERS` のどれかにあること、`RECORDED` の文字列が記録の path にあること、`data/<TOPIC>/` のファイルが作り直した結果と一致すること、SVG が 40 KB 以下であること。`fig_*.py` が 0 本でも通る。
5. `tests/test_book_shape.py`: 章の末尾に `[//]: # (chapter-type: v2)` の行（Markdown のリンク参照定義。表示されない）があるものだけを検査する。検査は、H2 が 11 以上、mermaid が 1 以上、`学習目標`・`数値例`・`実行`・`期待結果`・`演習`・`制約と出典` で始まる H2 が揃うこと、最後の H2 が「制約と出典」、`![` の参照先が実在すること、定型文（5 節の一覧: 「矢印は情報・エネルギーまたは作業の関係を示す」「期待結果は境界条件と版を記した」「入力と出力の対応を保つため」「根拠と単位を説明できたかを評価する」「ヒント：上の境界と式に戻り」）が無いこと。対応する演習ファイルの問が 4 以上。**マーカーが `build_slides.py`・`validate_repository.py` の出力を変えないこと**を実際に確かめる（変えるならマーカーの方式を `book/` の外の一覧に変える）。
6. `doc/plan/book-chapter-template.md`（4 節の表を写し、見出しと分量の見本つき）と、引き継ぎの雛形（6 節の 7 見出し）。
7. 検査: 上の 2 本の試験、`validate_repository.py`、`validation_groups.json` の登録の確認（`tests/test_repro_capstone.py`）。`slides/` の再生成は不要（CSS だけの変更）。

**完了の条件**: 2 本の試験が通り、偽のモジュールで失敗する場合（CLAIMS 不一致、SVG に `<script>`）に落ちることを試験自身が確かめている。`mise run check` の core が通る（件数は出力で数え、作業記録に書く）。**見積: 中**（`svgplot.py` が最大）。

### 第 1b 波: P1〜P7（7 体並列）

**共通のブリーフ**（親が全ワーカーに渡す）: 対象 worktree の絶対パス（波ごとに親が切る）。`git stash`・`pkill`・force push・履歴の書き換え・push・コミットをしない。持ち分以外を編集しない（5 節の 6・11、6 節の「作業の進め方」）。`doc/plan/book-chapter-template.md` と 4・5 節に従う。書き終えたら 6 節の完了の条件を実行して、結果（件数）を報告に書く。引き継ぎの 7 見出しを `doc/plan/book-handoff/P<N>.md` に残す。章の末尾に `[//]: # (chapter-type: v2)` を置く（書き直した章だけ）。報告は 1 回。`path:line` は書く前に実物で確かめる。

#### P1 建物熱（10 章、演習 10）

- **対象ファイル**: `book/chapters/10-building-thermal.md`、`book/exercises/10.md`、新規 `src/Python/figures/fig_room_control.py`、`data/room-control/`、`doc/plan/book-handoff/P1.md`
- **読むだけ**: `src/Modelica/ModelicaLearningJP/package.mo:36-50`（RoomControl: C=1e6、G=100、TOut=278.15、QMax=3000、setpoint=293.15、T の初期 290.15）、`src/Modelica/verify_results.py`（CI の判定）、`doc/reports/STATUS.md:27`（RoomControl の帯 292.650〜293.650 K と切替 127 回）
- **やること**: (1) 熱収支から `C*der(T)=G*(Tout-T)+Q` までの導出（流入を正、各項が W）。(2) 無暖房の時定数 C/G と、加熱時の定常点 T∞=Tout+Q/G。(3) ヒステリシスの 1 周期の加熱時間・停止時間を、指数関数の式で出す（手計算の値と、コードの出力を 4 節の型の「数値例」に）。(4) RoomControl と同じ式を、イベントで区切った指数解で解く Python 版を作り、86400 s の温度と加熱の状態を CSV と SVG にする。(5) 切替回数、帯、周期を CI の記録（127 回、帯）と比べ、**一致しなければその差と理由を書く**。(6) QMax か G を変えたとき、周期と加熱の割合がどう変わるかの表。(7) 気象・内部負荷を足した式は既存の追加節（`:42`）をテンプレートの節に組み直す。(8) 「グラフは未掲載」を図に置き換える。
- **足す図**: `room_control.svg`（温度、設定値と帯、加熱の区間）、必要なら拡大図
- **完了の条件**: 共通の完了条件。Python 版の帯が 292.65〜293.65 K に入ること。CI との比較の文が `RECORDED` で守られている。演習 10 が 5 問（時定数、定常点、周期、QMax を半分にしたとき、単位の誤り探し）
- **見積**: 中

#### P2 流体（09 章、演習 09）

- **対象ファイル**: `book/chapters/09-fluid-media.md`、`book/exercises/09.md`、新規 `src/Python/figures/fig_pipe_flow.py`、`data/pipe-flow/`、`doc/plan/book-handoff/P2.md`
- **読むだけ**: `src/Modelica/ModelicaLearningJP/package.mo:52-63`（FluidCircuit: 200000 Pa と 100000 Pa、長さ 10 m、直径 0.05 m、ConstantPropertyLiquidWater、StaticPipe）、`doc/reports/STATUS.md:27`（約 14.6 kg/s）
- **やること**: (1) 圧力損失の考え方（ダルシー・ワイスバッハの式、レイノルズ数、摩擦係数）を、変数表と単位の確認つきで導く。式と定数は MSL 4.0.0 の `Modelica.Fluid` と `ConstantPropertyLiquidWater` の**一次情報（ソースか文書の URL）を取得して**確かめ、確認日を付ける。(2) 流量と圧力差の曲線（層流と乱流）を Python で作り、CSV と SVG にする。(3) 圧力差 100000 Pa のときの流量を Python で求め、CI の 14.6 kg/s と比べる。**違うなら、その差と考えられる原因を書き、14.6 kg/s は CI の値として載せる**。一致を前提にしない。(4) 絶対圧とゲージ圧の例、流向反転の例（符号の確認）。(5) 既存の追加節 `:38-40` の組み直し。
- **足す図**: `pressure_flow.svg`（横軸 流量、縦軸 圧力差。CI の点を別の記号で重ねる）
- **完了の条件**: 共通。使った物性値と式の出典が `P2.md` の出典の表にある。14.6 kg/s は `RECORDED`。演習 09 が 5 問
- **見積**: 中

#### P3 冷凍空調・蒸気（14・15 章、演習 14・15）

- **対象ファイル**: `book/chapters/14-clara.md`、`book/chapters/15-vclib.md`、`book/exercises/14-clara.md`、`book/exercises/15-vclib.md`、新規 `src/Python/figures/fig_heat_pump_cop.py`、`src/Python/figures/fig_rankine_balance.py`、`data/heat-pump-cop/`、`data/rankine-balance/`、`doc/plan/book-handoff/P3.md`
- **読むだけ**: `src/Python/examples/hvac_capstone.py:12-18`（固定 COP=3、最大 6 kW）、`catalog/libraries.json`（VCLib・VCLibPy・ClaRa）
- **やること**: 15 章: (1) 暖房 COP と冷房 COP の定義と関係（`COP_h = COP_c + 1`、同じ W、補機を含めない定義を明示）。(2) カルノー COP `T_h/(T_h-T_c)` と、温度差に対する変化。外気 5 °C→室内 21 °C のとき固定 COP=3 は何 % か。(3) 実機は冷媒の物性が要り、本教材は物性ライブラリを入れていないこと（8 節）。冷媒の物性値は**載せない**。(4) 定常の収支 `Q_hot = Q_cold + W_comp`。VCLib（動的、Modelica）と VCLibPy（定常、Python）の使い分けを、既存の出典 [5][22] に沿って整理する。14 章: (5) ランキンサイクルのエネルギー収支（タービン仕事、ポンプ仕事、ボイラ熱、復水器熱）を**与えた比エンタルピーで**手計算し、効率の定義を書く。値が物性表の値ではなく与えた値であることを明記する。(6) 理想タービン 200 kW が建物への供給熱ではないこと（既存 `:42`、追加節の文）を数値で示す。
- **足す図**: `cop_vs_lift.svg`（COP と温度差。固定 COP=3 の線を重ねる）、`energy_balance.svg`（サイクルの収支を棒で）
- **完了の条件**: 共通。物性の表の値を使っていない（与えた値のみ）。演習 14・15 が各 5 問。定義に出典が要るものは URL つきか【未確認】
- **見積**: 中

#### P4 制御（28 章、演習 28）

- **対象ファイル**: `book/chapters/28-controls.md`、`book/exercises/28-controls.md`、新規 `src/Python/figures/fig_controls_step.py`、`data/controls-step/`、`doc/plan/book-handoff/P4.md`
- **読むだけ**: `src/Python/controls/extended.py`（`PID`・`Thermostat`・`mpc`）、`tests/test_controls_extended.py`
- **やること**: (1) PID の位置形と離散形、ゲインの単位（出力 0〜1 のとき Kp [1/K]）。(2) 一次遅れのプラント（C・G）に P 制御をかけたときの定常偏差の閉形式 `e = r・(1/(1+Kp・…))` を導き、コードと照合する。(3) ステップ応答（行き過ぎ、立ち上がり、整定）を `extended.PID` で出す。(4) 出力の上限があるとき、積分を止める PID（`extended.PID`）と止めない PID（図のモジュール内に教材用に書く）の行き過ぎの差。(5) サーモスタットの幅と切替回数の表。(6) 1 ステップ MPC が候補 0/1 から選ぶ様子。(7) 同一プラント・同一初期値・同一目標で比較する表（追従誤差、ON 回数、電力量）。(8) 一次資料を、制御理論の文献（取得して確かめたもの）か【未確認】に置き換える（今は Modelica 言語仕様）。
- **足す図**: `step_response.svg`（3 方式）、`windup.svg`（積分を止める / 止めない）
- **完了の条件**: 共通。`extended.py` を変えていない。演習 28 が 5 問（計算・実行・誤り探し・発展）。本文の「5件成功」（`28-controls.md:27`）は `tests/test_controls_extended.py` の件数と今も一致
- **見積**: 中

#### P5 検証・推定（33 章、演習 33）

- **対象ファイル**: `book/chapters/33-validation.md`、`book/exercises/33-validation.md`、新規 `src/Python/figures/fig_identification.py`、`data/identification/`、`doc/plan/book-handoff/P5.md`
- **読むだけ**: `src/Python/controls/learning.py:6-10`（`estimate_gain`）、`tests/test_controls_learning.py`、`tests/test_cfd_coupling.py`
- **やること**: (1) 利得の推定 `g=(T1-T0)/(PΔt)` の誤差伝播（相対誤差の和）を導き、演習 33 の ±0.2 K→0.9〜1.1 の値と一致させる。(2) 1R1C のステップ応答に、種を固定した乱数（`random.Random(固定値)`）で雑音を足し、G と C（または時定数と定常値）を最小二乗で同定する。真値と推定の差、残差の図。(3) 有限差分の感度と解析的な感度の一致。(4) 不確かさの伝播（種を固定した 1,000 回程度の反復）。(5) 保存則の残差（蓄熱変化 − 境界熱量 − 発熱量）の定義と実例。(6) 一次情報（不確かさの指針）の URL を、一覧ページから個別の文書に取り替え、本文を取得して確かめる（取れなければ【未確認】）。
- **足す図**: `fit.svg`（データと当てはめ、残差）、`sensitivity.svg`
- **完了の条件**: 共通。乱数の種が本文とコードにある。同定の結果が決定的（同じ入力で同じバイト列）。演習 33 が 5 問
- **見積**: 中

#### P6 基礎の数値（01・05・08 章、演習 01・05・08）

- **対象ファイル**: `book/chapters/01-learning-path.md`、`book/chapters/05-numerics.md`、`book/chapters/08-basic-models.md`、`book/exercises/01.md`、`book/exercises/05.md`、`book/exercises/08.md`、新規 `src/Python/figures/fig_numerics.py`、`data/numerics/`、`doc/plan/book-handoff/P6.md`
- **読むだけ**: `src/Python/examples/basics.py`（`simulate`・`compare_spring_and_heat`・`energy_balance_errors`）、`data/basics/basics.svg`（本文に初めて埋め込む）、`tests/test_basics.py`
- **やること**: (1) 01 章の `basics.svg` を埋め込み、図の読み方（青が Euler、赤が解析解）を書く。(2) 05 章: Euler の誤差と刻み（dt=0.02 で約 0.00371 V、0.01 で約 0.00185 V。S034 の値と一致するか確認）の表と図、1 次の収束の説明。(3) `der(x)=-1000*x` の陽 Euler が 0<dt<0.002 s で安定になることを、コードで確かめた表に。(4) 05 章 `:29` のインデックスと剛性を、追加節の例と組み合わせて 1 つの節にする。(5) 08 章: ばねと熱容量の応答を図に、エネルギー収支の残差が dt でどう減るか（0.0464 J → 0.00876 J の値を再確認）。
- **足す図**: `euler_error_vs_dt.svg`、`stiff_stability.svg`、`spring_heat.svg`
- **完了の条件**: 共通。本文の古い数値（0.00371 V、251 行、0.0464 J、0.00876 J）がコードの出力と一致するか確かめ、違えば直す。`basics.py` を変えていない
- **見積**: 中

#### P7 総合（32・36 章、演習 32・36）

- **対象ファイル**: `book/chapters/32-integration.md`、`book/chapters/36-integrated-hvac.md`、`book/exercises/32-integration.md`、`book/exercises/36-integrated-hvac.md`、新規 `src/Python/figures/fig_capstone_sweep.py`、`data/capstone-sweep/`、`doc/plan/book-handoff/P7.md`
- **読むだけ**: `src/Python/examples/hvac_capstone.py`（`simulate(controller, resistance)`）、`data/hvac/`、`data/thermal-native/`（どちらも書き換えない）、`tests/test_repro_capstone.py`、`tests/test_thermal_native_fmi.py`
- **やること**: (1) 36 章の節を型の順に並べ直す（`:83` の Sources の後ろの `:90` の節を前に出し、最後を「制約と出典」にする）。(2) `data/hvac/hvac_temperature.svg` と `data/thermal-native/thermal_closed_loop.svg` を埋め込み、図の読み方を書く（32 章・36 章）。(3) `C dT/dt=(Tout-T)/R+Qinternal+Qheat` の離散化と、保存残差の定義の導出。(4) 熱抵抗 R を掃引して、3 方式の電力量と温度逸脱のトレードオフを CSV と SVG に（既存の `parameter_sweep.py` の 48.0・47.855・38.212 kWh との関係を書く）。(5) 目的関数 J（`:25`）に既存の数値を入れた例。(6) 32 章: シミュレーション時刻と壁時計の違いを、既存の閉ループ（3600 s、10 s 刻み）の数字で示す。
- **足す図**: `tradeoff.svg`
- **完了の条件**: 共通。36 章の既存の数値（PID 46.57 kWh、68.30 K h、最大残差約 5.3e-15）が `data/hvac/hvac_summary.csv` と一致するか確認。36 章は H2 が 18 以下に収まる（今と同じ）
- **見積**: 中

## 8. やらないこと

### 範囲を広げない

- 新しい章の追加（36 章のまま）。章の順序の入れ替え、ファイル名の変更
- 新しい外部ツールの導入（CoolProp・REFPROP・EnergyPlus・BOPTEST・Spawn・MuJoCo など）。冷媒や蒸気の**物性表から計算した数値**は載せない（物性のライブラリが無いため）
- 実機・実設備・HIL。通信はループバックとモックのまま
- `slides/` の手編集。生成物は統合役が `build_slides.py` で作る
- 既存の `data/` と `src/` の変更（5 節の 6）。`extended.PID` の仕様変更、`basics.py` の出力の変更
- CI の `ci.yml` の変更。新しい CI ジョブ（図の生成は `tests/test_book_figures.py` が core で守る）
- 英語版、動画、ノートブック

### 所有者の判断が要るもの

| # | 判断 | 既定（判断が出るまで） | 影響するパッケージ |
| --- | --- | --- | --- |
| 1 | 手元の `omc`（1.27.2、MSL 4.0.0+maint.om）の実行結果を、CSV にして `data/` に置き、図と数値の根拠にしてよいか。CI は同じ 1.27.2 だが、MSL が `+maint.om` で、Buildings は 12.1.2 と CI の v12.1.0 と違う。採るなら「手元で実行した」と版を書き、CI の数値と一致するものだけを載せる **【2026-12-09 に所有者が「採る」と判断。MSL は S104 で 4.1.0 に統一済み。P15 を S112 で実行（結果は下の P15 の行）】** | 採らない。P12 のスニペットは「未実行」のまま、P15 は動かさない（判断は「採る」に決まったので、この既定は使わない） | P12・P15（と P1・P2 の比較の強さ） |
| 2 | 演習 13 の問い（「二つ」と解答の 3 項目）、13 章の「モデルの所有境界」（S042 の積み残し） | P10 が演習 13 を「三つ」に直して解答に合わせる案を出し、親が確認 | P10 |
| 3 | 「契約」という語（06・26・28〜33 章）を残すか | 残す。型の定型文「矢印は契約上…」は無くす | P4・P7・P13 |
| 4 | 文体: 01〜10 章は敬体、11〜36 章は常体。章をまたいで揃えるか | 揃えない。書き直す章がいまの文体を保つ | 全員 |
| 5 | 字数の上限（4 節で全体 9〜12 万字を見込む）と、スライドが約 450 枚に増えてよいか | 見込みどおり進める | 全員 |
| 6 | 34 章の事例（特定の企業・特許）の追加。第三者の名前を足すことは、一次情報があっても所有者が見たい | P14 は既存の事例の確認と【未確認】の整理にとどめる | P14 |
| 7 | 新しい依存（CoolProp など、`requirements-*.txt` への追加）を冷凍空調の章のために採るか | 採らない | P3 |

## 9. リスクと歯止め

| リスク | 起こりうること | 歯止め |
| --- | --- | --- |
| 未確認の事実の混入 | 厚くするために、物性値・規格の記述・ライブラリの仕様を推測で足す | 5 節の 4。新しい事実は一次情報の URL と確認日つきで引き継ぎに書く。取れなければ【未確認】。波ごとにレビュー（Opus / medium）で出典の表と本文を突き合わせる |
| 数値の食い違い | 本文の数値と、コードの出力、CI の記録、他の章が食い違う | `CLAIMS` と `RECORDED` の試験（5 節の 1・2）。波の統合役が「本文の数値の確認」（S042 と同じ表）を全パッケージに広げる |
| Python の別実装を外部ツールの成功と書く | P1・P2 の Python 版を「OpenModelica で確かめた」と書いてしまう | 5 節の 3・7。「Python による同じ式の別実装」「CI の値」を別の文で書く。CI の数値との差を載せる |
| スライドの枚数の変化 | H2 が増えて 384 枚が約 450 枚に。1 枚が長くなる。README・STATUS の枚数が古くなる | 4 節の「H2 は 11〜14、1 枚 100〜900 字」。`###` を使わず `##` にする。統合役が枚数を数え直す。試験は件数を固定していない |
| mermaid と画像の描画 | 新しい図がブラウザの試験で落ちる。広い SVG が枠をはみ出す | P0 が CSS の `img` の規則を足す。波の終わりに CI の `browser` ジョブを通してから main に入れる。mermaid は章に 1 つ以上を残す |
| 試験の件数と実行時間 | `tests/test_book_figures.py` が `fig_*.py` を全部実行して重くなる | 図は標準ライブラリのみ、1 本あたり 1 秒以内を目標。core の件数は波ごとに `mise run check` の出力で数える。重い検査は同時に 1 つ |
| 型の検査が既存の章を落とす | `tests/test_book_shape.py` が未移行の章で失敗する | マーカー（`chapter-type: v2`）のある章だけを検査する。マーカーの方式が `build_slides.py` を変えないかを P0 が確かめる |
| 並列の衝突 | 同じファイルを複数のワーカーが編集する | 持ち分は重ならない（6 節の表）。共有ファイルは P0 と統合役だけ。他の章へのリンクはファイル名だけ。引き継ぎは自分のファイルに |
| 見出しの改名でリンクが切れる | 章内の `#` リンクや将来のリンク | 見出しは自分の章の中だけ変える。`validate_repository.py` が切れを見つける |
| 手元の機械の負荷 | load average が 10 を超えたまま試験を並べる | `uptime` を見る。波の統合で `mise run check` を 1 回だけ回す |
| 文章が薄いまま字数だけ増える | 定型文を足して字数を稼ぐ | 型の検査で定型文を禁止。波ごとのレビューで「同一テンプレートを埋めただけ」でないかを見る（REQUIREMENTS の禁止事項） |
