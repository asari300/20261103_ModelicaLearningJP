# L1-4 annotation の読み方（式を変えない注記と、道具に頼む注記）

- 段: L1（もう少し詳しく）
- 前提: [03 文法と方程式](../../chapters/03-language.md)の `annotation`（`03-language.md:53`。`experiment` と `uses` だけを書いている）、[L1-5](l1-5-read-diagnostics.md)の診断の読み方
- 読む時間: 約 30 分
- ここで分かること:
  - 注記が式を変えないこと（式と変数の数・結果が、注記の有無で変わらない）と、変えるように見える注記が何を変えるか
  - `experiment` の値が `simulate` の既定に使われること、引数を渡すとそちらが勝つこと
  - `HideResult`・`Evaluate`・`__OpenModelica_simulationFlags`・`uses` が手元の omc で何を起こしたか、ベンダー固有の注記の決まり

## 題材: 同じ式の部屋に、注記だけを替えて付ける

熱容量 200000 J/K、外気へのコンダクタンス 50 W/K、外気 0 度、ヒーター 500 W の部屋です（L1-5 の `Grow1` と同じ室）。熱損失 `Qloss = G (T - Tout)` を変数にして、式 2 本・変数 2 個で書きます。室温は `10 (1 - exp(-t / 4000))` で閉じた式の解があり、結果を厳密に比べられます。この室に、`AnnotRich`（`Documentation`・`Icon`・`Placement`・`Dialog`・`choices`）、`AnnotHide`（`HideResult`）、`AnnotEval`（`Evaluate`）、`AnnotFlags`（`__OpenModelica_simulationFlags`）、`AnnotVendor`（存在しない道具の注記）を付けた版を用意しました。式は全部同じです。

## 注記は 3 通りに分かれる

仕様は注記を式の外の情報の欄として置き、中身の形は class modification と同じだと決めます [1212]。働きは 3 通りです。

| 種類 | 注記 | 起こすこと |
| --- | --- | --- |
| 式にも結果にも触れない | `Documentation`・`Icon`・`Placement`・`Dialog`・`choices` | 文書・絵・入力欄の置き方。仕様は、`Documentation` の扱いは道具が決めると書く [1212] |
| 式は変えず、結果や実行の扱いに触れる | `HideResult`・`Evaluate` | 仕様は「提案」と書く。結果から外す、翻訳時に値を使う [1212] |
| 道具のふるまいを決める | `experiment`・`uses`・`__OpenModelica_simulationFlags`・`__OpenModelica_commandLineOptions` | 実行の既定、使うライブラリの版、道具の旗 |

`Documentation` の中身の書き方は [L3-4](l3-4-documentation.md) に回し、ここでは「付いている」ことだけを使います。

## 式を変えない注記は、結果も変えない

`AnnotPlain`（`experiment` と `uses` だけ）、`AnnotRich`、`AnnotHide`、`AnnotEval` は、どれも式 2 本・変数 2 個で、室温の最大誤差（全部の行）は 4.8e-9 でした。`AnnotPlain` との最大差は手元では全部の行で 0 でした。式と変数の数と結果は、これらの注記の有無で変わりません。変わったのは、`HideResult = true` を付けた `Qloss` の列が結果の csv から消えたことだけです。`-ignoreHideResult` を付けて動かすと列は戻りました（この旗は手引きの 1.27 にあります [1216]）。注記が決めたのは、結果に何を出すかでした。CI の omc 1.27.2 でも、式 2 本・変数 2 個、列の消え方と旗で戻ることは同じで、`Qloss` の列は `AnnotHide` だけ無く、`T` は厳密解との照合が通りました。

## experiment は simulate の既定になり、引数が勝つ

`simulate` に引数を渡さずに動かすと、omc は `experiment` の値を使いました（終了時刻 20000 s、区間数 100、許容誤差 1e-10）。`stopTime = 10000` だけを渡すと、終了時刻だけが 10000 s になり、区間数 100 と許容誤差はそのままでした。`tolerance = 1e-6` だけを渡したときも、そこだけが変わりました。`experiment` の無いモデルは、omc 自身の既定（1 s、500 区間、許容誤差 1e-6）で動きました。仕様は `experiment` を、そのモデルで行う実験の既定値と位置づけます [1212]。1.27.2 も同じ値でした。このページの実行は、版の既定に任せないため、値を毎回明示しています。

## Evaluate = true の値は、実行時に替えられない

`Q` に `Evaluate = true` を付けた `AnnotEval` に `-override=Q=1000` を渡すと、omc は「`Q` は上書きできない」という警告を出し、最後の室温は `Q = 500` の 9.933 度のままでした。注記のない `AnnotPlain` では 19.865 度で、厳密解と合いました。仕様も、`Evaluate = true` では翻訳したあとにパラメータの値を変えられないと書きます [1212]。1.27.2 も同じ警告を出して無視しました。起きたことは、この 1 組の実行だけです。

## 旗と uses

`__OpenModelica_simulationFlags(lv = "LOG_STATS", s = "euler")` を付けた `AnnotFlags` は、実行に旗が渡って統計の出力が付き、最大誤差が 0.094 度になりました（ほかの注記付きは 4.8e-9。1.27.2 も同じ 0.094 度）。注記は、実行の旗に化けて数値を動かします。`ignoreSimulationFlagsAnnotation` という旗はこの注記を無視させ、最大誤差は 4.8e-9 に戻り、統計の出力も消えました [1215]。`uses(Modelica(version = "3.2.3"))` に替えた結果は読み込みの順で変わりました。MSL 4.1.0 を先に読み込むと、変換スクリプトが要るという警告が出ます（存在しない 9.9.9 は、4.1.0 が読み込み済みだという警告）。何も読み込まずに動かすと警告は無く、3.2.3 を自動で読み込みました（通知）。9.9.9 は読み込みを飛ばした通知だけでした。3.2.3 を先に読み込み `uses` が 4.1.0 なら、4.1.0 のほうが新しいという警告でした。どれも検査は通り、結果は同じです（MSL の部品を使わないため）。1.27.2 は、4.1.0 を先に読み込む順で警告の文が同じでした。ほかの順は手元だけです。

## ベンダー固有の注記

名前が二重の下線で始まる注記はベンダー固有です。仕様は、他の道具に解釈させない前提を置き、道具がファイルを保存するときは、全部の注記をそのまま残すことだけを求めます [1212]。`AnnotVendor` の `__Acme_tool` と `__Acme_plot` を、手元の omc は診断も出さずに無視し、結果は `AnnotPlain` と同じでした（1.27.2 の写しにも警告は無く、`T` は厳密解と合いました）。`saveModel` で保存した文字列にも 2 つとも元の形のまま残りました。`__OpenModelica_` で始まる注記は、OpenModelica 以外の道具では何も起こさなくてよい注記です。

## よくある誤り

- 「注記は式の一部だから、消すと結果が変わる」: 変わりません。`Documentation`・`Icon`・`Dialog` は、式も変数の数も結果も変えませんでした。
- 「`Evaluate = true` は速くするだけの飾りだ」: 実行時の `-override` が効かなくなります。値を変えたいパラメータには付けません。
- 「`HideResult` を付けると、式から消える」: 式は残り、結果の csv の列だけが消えます。後から読みたい量には付けません。
- 「`experiment` の値が、どこでも使われる」: 実行を頼む側が引数を渡せば、そちらが勝ちます。
- 構文の誤り（`StopTime = ,` のように値が無い）は、`BrokenAnnot` で、`No viable alternative near token` と言って、読み込みで止まります。注記の誤りも構文は検査されます。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/annot/`](../../../src/Modelica/language-experiments/annot/AnnotPlain.mo)、記録は [`data/language-annot/`](../../../data/language-annot/counts.csv)（手元の omc 1.28.0-dev.beta.2）です。CI の omc 1.27.2 でも、式と変数の数、`T` の厳密解との差、注記だけが違うモデルどうしの最大差、構文の誤りが結果を出さないことの照合が通りました（出典の節）。旗・ベンダー固有の注記・`uses` を付けた室の `T` の誤差と `Qloss` の列も、手元と合いました。これらの `T` と `Qloss` の厳密解との照合は、必須に上げたあとの CI の run でも通りました。列が消えるか・`-override` が効くか・`experiment` の既定・旗と `uses` の警告は、起きたことを記録するだけで、落としません（版で変わりうるため）。ノートは `src/marimo/dd_language_units.py` です。

```bash
python3 src/Modelica/language-experiments/annot/refresh_language_annot.py
.venv/bin/python -m unittest tests.test_language_annot
```

1 本目は手元の omc で記録を書き直し、2 本目は記録と本文の数字を照合します（omc は動かしません）。

## もっと深く

- 単位・`displayUnit`・`quantity`: [L2-5](l2-5-units-displayunit.md)
- `Documentation` の中身の書き方: [L3-4](l3-4-documentation.md)
- 刻みと許容誤差の選び方: [ソルバー L1-6](../solvers/l1-6-step-control.md)
- 診断の読み方: [L1-5](l1-5-read-diagnostics.md)
- 確かめる問い: [exercises/annot.md](exercises/annot.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元。`uses` の読み込みの順・`saveModel`・旗は `data/language-annot-audit-2026-12/omc_probes.json`）。必須の照合が 1.27.2 で通ったことは、CI の run 52521479302（main 7fc973f）の `openmodelica` ジョブで見た。omc 1.27.2 は CI の run 52495073518（main 8fe8538）の `openmodelica` ジョブのログを読み、行を `data/language-ci-1272/diag_run52495073518.csv` に写した（列・警告・既定の値はこの写し）。
- [1212] [Modelica Language Specification 3.6 の第 18 章 Annotations](https://specification.modelica.org/maint/3.6/annotations.html)（確認日 2026-12-29。冒頭、18.1 のベンダー固有の注記、18.2 の Documentation、18.3 の Evaluate、18.4 の experiment と HideResult、18.8.2 の uses を読んだ）。
- [1215] [OpenModelica 利用者の手引き 1.27: OpenModelica Compiler Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/omchelptext.html)（確認日 2026-12-29。`--ignoreSimulationFlagsAnnotation`・`--ignoreCommandLineOptionsAnnotation`・`--unitChecking` の説明を読んだ）。
- [1216] [OpenModelica 利用者の手引き 1.27: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-29。`-override`・`-ignoreHideResult`・`-s`・`-lv` の説明を読んだ）。
- 【未確認】`AnnotPlain` との最大差が 1.27.2 でちょうど 0 か（CI は許容内の照合で、値は写していない）。`__OpenModelica_commandLineOptions` が効く段階（L2-5 で 1 例だけ見た）。手引きの 1.27 にある旗が 1.28.0-dev で変わっていないこと。
