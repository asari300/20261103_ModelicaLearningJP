# 13〜24 章の演習 79 問の監査 2026-12-23（S187）

監査: Sonnet 5.5 のワーカー / 日付 2026-12-23 / 対象 `book/exercises/13-aixlib.md` から `24-ssp.md` の 12 本（問題 67 問と発展 12 問、計 79 問）。`main` c998c4a から切った `feature/s187-chapter-exercises-audit-b` で、直せるものは直した。章の本文は直していない。

進め方は、解答を見る前に 79 問を 1 問ずつ自分で解くことから始めた。手計算は式から、数字は `src/Python/figures/` のモジュールと `data/`・`catalog/`・FMU の `modelDescription.xml`・Rust と Python のソースから取り直した。そのあとで解答と突き合わせ、理由の説明には反例を探した。FMI 2.0.5 と SSP 2.0 の仕様の事実は、章が引く一次情報の本文を取得して読み直した（4 ファイル、1 URL につき 1 回。`curl -sL`）。読んだだけの論証は、再計算か試験で再現してから「確認済み」にした。

## 先頭に: 解答の数字は全部合っていた

数字の誤りは 0 件だった。誤りは、数字の外にあった。(1) 古くなった「取得と実行は手元でしていない」の文（16・17 章）。(2) 解答が、問題の文にない条件を使っていた（18 章の和集合）。(3) 解答の理由が図と食い違っていた（23 章の `dlopen` の位置）。(4) 行番号の指定が 1 か所ずれていた（24 章の `:62`）。

## 指摘（演習）

| # | 重さ | 場所 | 内容と再現 | 扱い |
| --- | --- | --- | --- | --- |
| 1 | 中 | `23-rust.md` 答 問 1 | 「`dlclose` 以外はどれも `Library` の寿命の内側」。`fmi2-feedthrough.rs` では `dlopen`（24 行）が `let lib=Library(raw)`（26 行）より前で、章の図の `Library` の帯も「ハンドルを包んだ所から」始まる。ヒントにも「`dlopen` が一番外」とあり、解答だけが逆。`rust_line` で 24 < 26 < 41 を再現 | 確認済み。直した（間の 5 つが内側、`dlopen` は前、`dlclose` は `Drop` の中）。FACT `23-1` |
| 2 | 中 | `16-library-comparison.md`・`17-other-domains.md` の冒頭 | 「ライブラリの取得と実行は手元でしていない」。IBPSA・AixLib・Chemical・PowerSystems・OMChemSim・VirtualFCS・ClaRa は手元か CI で実行済み（`src/Modelica/external/README.md`、13 章・17 章の表、run 48416949005）。16 章の解答 1 自身が CI で実行済みと書く | 確認済み。直した（「この演習の計算は Python だけで、ライブラリは動かさない」。実行の区分は 13・17 章の本文）。`test_audit_fixes_s187` |
| 3 | 低 | `16-library-comparison.md` 答 問 5 | 「ClaRa と VCLib はライセンスと MSL の欄も空」。カタログでは VCLibPy の `msl_version` も空（`fig_catalog_matrix.records()`）。問いは空欄の一覧を答えさせる | 確認済み。直した（VCLibPy は MSL の欄が空と足した）。FACT `16-5` |
| 4 | 低 | `15-vclib.md` 答 問 5 | 「確かめていない点」に、(b) の根拠にいちばん関わる点が抜けている。章の表は VCLib の物性を「README に記載なし」と書く。VCLibPy の物性の行（CoolProp と REFPROP）が根拠で、VCLib は冷媒を替えられないとは言えない | 確認済み。直した（1 文を足した） |
| 5 | 低 | `18-fossee.md` 問 3 | 解答の和集合 27 は、「thermodynamics を含む冊が、ほかの 2 語の冊と重ならない」ことに依る。問いは heat transfer と fluid の重なり 1 だけを与える。`fig_fossee_map.BOOKS` で、重なりは Sl No 10 の 1 冊だけ（他の組は空）と再現 | 確認済み。直した（問いに条件を足した）。FACT `18-3` |
| 6 | 低 | `20-fmi.md` 問 4 | 「呼び出し数」の数え方が問いにない。7 と 3 は、疑似コードのループ 1 周にある `fmi2…` を、入力の設定と出力の取得も含めて 1 回ずつ数えた値（FMI 2.0.5 の疑似コードの本文で、ME は 7、CS は FMU 1 つあたり 3。`GetReal`・`SetReal`・`DoStep`）。数えない流儀もある | 確認済み。直した（数え方を 1 文足した）。`fig_fmu_anatomy.ME_STEP`・`CS_STEP` で 7 と 3 |
| 7 | 低 | `21-fmu-export.md` 答 問 3 | 「次数は 1 に近く」が、刻み 10 s と 2 s の 2 点の比だけに見える。`euler_error_vs_dt.csv` の隣の刻みとの観測次数は 1.03、1.014、1.006、1.003 と 1 に近づく | 確認済み。直した（5 点の観測次数を足した。`csv_value` で照合） |
| 8 | 低 | `24-ssp.md` 問 2 | 「その部品の行は何行か」は、始まる行か、行の数かが決まらない。答は 5 と 9 | 確認済み。直した（「開始の行と ParameterBinding の行は何行目か」） |
| 9 | 低 | `24-ssp.md` 発展 | 「`build_ssp.py:62` は start を output、end を input に固定している」。固定する 2 つ組のリストは 58 行で、62 行はその外れを拒否する `raise`。`ssp_line` で再現 | 確認済み。直した（`:58`）。試験が行番号を原文から引く |
| 10 | 低 | `19-ide-history.md` 答 問 3(d) | 「FMI 3 の FMU を作って動かす」は「未実行」。OpenModelica に FMI 3 の書き出しを頼んで、版を受け付けず失敗した記録がある（`data/optimization-extra-b/omc_fmi3_export.csv`、`Only version 1.0 & 2.0 are supported`）。「未実行」は誤りでないが、記録の存在を伏せる形になる | 確認済み。直した（括弧で失敗の記録を足した。FMU は作れていないので「未実行」は残した） |
| 11 | 未再現 | `16-library-comparison.md` 答 問 5 | 「同じモデルは使えない」は強い言い方（粒度や境界を揃えれば使える場合がある）。論証だけで、反例は作れなかった | 未再現。直さず |
| 12 | 確認（誤りなし） | `22-python-fmu.md` 答 問 4 | 呼び出しの順（`setupExperiment` の前後など）は `thermal_closed_loop.py` の記述順と合う | 誤りなし。FACT `22-4` で記録 |

重さ: 中 2、低 8、未再現 1、誤りなし 1（合計 12。確認済み 10、直した 10、残した 2）。数字の誤りは 0 件。

## 指摘（章の本文。直していない）

| # | 場所 | 内容と再現 | 字数の見積もり |
| --- | --- | --- | --- |
| C1 | `book/chapters/16-library-comparison.md:43` | `doc/reports/STATUS.md:14` を 12 s の記録として引くが、14 行は CI 12 ジョブの行で、Buildings の 12 s の行は 16 行 | 0 字（数字の `14` を `16`） |
| C2 | `book/chapters/16-library-comparison.md:43` と 145 行、`src/Python/figures/fig_catalog_matrix.py` の `T_RUN` | 「記録のある `t_run` は 12 s だけ」。`src/Modelica/external/README.md` は IBPSA の 1000 s を全体 2.9 秒、AixLib の 1 年を全体 10.2 秒と記録する。モデルが別で比べられないとしても、「だけ」は古い | 約 +60 字（記録の 2 件を足す）。`src/` の `T_RUN` は別に判断 |
| C3 | `book/chapters/20-fmi.md:52` | 「残る 9 個は既定の false」。FMI 2.0.5 の仕様では `maxOutputDerivativeOrder` は unsignedInt で既定 0。boolean の 8 個が false | 約 +20 字 |
| C4 | `book/chapters/23-rust.md:76` と 90 行 | 「手元の cargo は未実行」。手元に cargo 1.99.1 があり、`cargo test --locked --offline` は 7 件成功・1 件 ignore（実 FMU の試験は `REFERENCE_FMU_DIR` が要る）、3.7 秒（2026-12-23、S187）。当時は正しかった | 約 +40 字（章を次に直すとき） |
| C5 | `book/exercises/20-fmi.md` のヒント | 「原理の節」の FMI 2 と FMI 3 の表は、別の節「FMI 2 と FMI 3 の違い」にある | 0 字（見出しの名前を合わせる程度。演習側の文なので S187 では直していない） |

## 照合した範囲

- 解答の数字: 問題の文で与えられていない有効な数字 164 個を、再計算した値に 1 つずつ当てた（試験 `tests/test_chapter_exercises_b.py`）。逆向きに、再計算した値 198 個が解答に書かれていることも見ている。照合の外にしたのは 5 個（SHA-256 の 256、2020、FMI 3.0 の 3.0、OpenModelica 1.28 の 1.28、書き出しの許容誤差 1e-6）で、いずれも他の資料の値か版の名前。解答に数字のない問い（選ぶ・理由・手順）は、FACT 21 件で理由の根拠（カタログ・ソース・XML・仕様）を確かめた。
- 外の数字: 10 未満の整数のうち、問題の文に与えられたものと、文字だけの評価基準。
- 試験は 5 件で 0.06 秒、標準ライブラリだけ。直す前の演習で 2 件が失敗することを確認し（`23-1` の `24` が解答にない、16 章の冒頭の古い文）、直したあとの演習の数字を 1 つずつ崩す変異でも落ちる（14-4 の 6090 を 6080、22-3 の 248.458333 を 248.458433、18-2 の 39.7 を 39.8、24-4 の 43 を 44）。

## 実行の区分

| 項目 | 区分 |
| --- | --- |
| 演習の計算・カタログ・FOSSEE・年表・XML・CSV の再計算 | 実行した（手元、Python の標準ライブラリ） |
| `cargo test --manifest-path src/Rust/fmi-feedthrough/Cargo.toml --locked --offline -j 2` | 実行した（7 件成功、1 件 ignore、3.7 秒。モックの FMU の試験） |
| SSP の `build_ssp.validate` | 合成 fixture（`modelDescription.xml` だけの模造 FMU を入れた `.ssp` を一時フォルダに作り、(a)〜(d) の拒否を確かめた） |
| 実 FMU の Rust 試験（`REFERENCE_FMU_DIR`）、FMPy の実行（`fmu_run.py`）、preCICE | 未実行 |
| omc での実行 | なし（13〜24 章の演習の問いに omc を要するものはない） |
| 仕様の取得 | FMI 2.0.5 の ME・CS の疑似コードと CS の schema、SSP 2.0 の `ssm`・`ssd` の adoc の 4 ファイル（`curl -sL`、1 URL 1 回） |
