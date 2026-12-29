# L2-5 単位と displayUnit（K と度 C の取り違えは、単位の検査に掛からない）

- 段: L2（規則と、壊れ方・直し方）
- 前提: [03 文法と方程式](../../chapters/03-language.md)の式の導出と単位の確認（`03-language.md:34`。`unit="V"` の属性と SI の型）、[L1-2](l1-2-record-enum.md)の型の別名（`type`）、[L1-4](l1-4-annotations.md)
- 読む時間: 約 35 分
- ここで分かること:
  - `unit`・`displayUnit`・`quantity` が何を決め、`displayUnit` を替えても式と結果の csv が変わらないこと
  - 単位の文字列の書き方（`W/(m2.K)` のような文法）と、omc の単位の検査が手元の版で見つけたもの・見つけなかったもの
  - 設定温度に 22（度 C のつもり）を書くと、室温が約 34 K に向かうこと。単位の検査はこれを見つけない

## 単位は属性で、式に使われるのは unit だけ

`Real` の属性として、`unit` は「式の中で使う単位」、`displayUnit` は「既定の表示単位」、`quantity` は量の名前を書く文字列の属性です [1214]。型の別名に付ければ、その型で宣言した変数すべてに届きます（`type Temperature = Real(unit = "K", displayUnit = "degC", quantity = "ThermodynamicTemperature", min = 0)`）。`min` を付けても値は弾かれません（L1-2）。

## displayUnit を替えても、式は変わらない

題材は比例制御のヒーターを持つ部屋です。熱容量 200000 J/K、壁 50 W/K、外気 273.15 K、利得 `Kp` = 1000 W/K で `Q = Kp (Tset - T)`、`C dT/dt = Q + G (Tout - T)` と書きます。室温は `T = Tinf + (T0 - Tinf) exp(-t / τ)` で、`Tinf = (Kp Tset + G Tout) / (Kp + G)`、`τ = C / (Kp + G)`（約 190 s）です。設定温度を 22 度 C（295.15 K）にすると、`Tinf` は 294.10 K です。

`UnitRoomPlain`（`unit = "K"` だけ）、`UnitRoomDegC`（`displayUnit = "degC"`・`quantity`・`min = 0` を付けた型）、`UnitRoomDegF`（`displayUnit = "degF"`）は、どれも式 2 本・変数 2 個で、2000 s 後の室温は 294.1018 K でした（厳密解との最大誤差 1.4e-7 K、全部の行）。3 つの結果の最大差は全部の行で 0 で、csv の室温は `displayUnit` が度 C でも度 F でも K のままでした。仕様が `unit` を「式で使う単位」と定めるとおりです [1214]。`displayUnit` が働くのは、表示する道具の側だけです。

## 単位の文字列には文法がある

仕様は、単位の文字列に空白も注釈も許さず、掛け算は `.`、割り算は `/` で書くと決めます [1213]。`N.m` は書けますが、`Nm` は書けません。`/` の右に並べられるのは 1 つの因子か、括弧で包んだ式で、`J/(kg.K)` か `J.kg-1.K-1` と書きます。指数は単位の記号のすぐ後に付け（`m2`）、無次元は `"1"`、摂氏は `degC` です。熱貫流率は `W/(m2.K)` です。`W/(m2K)` は `m2` と `K` の間に `.` が無く、この文法に合いません。手元の omc は、単位の検査を付けても、`W/(m2.K)` と `W/(m2K)` の両方を黙って通しました（`UnitCheckDot`・`UnitCheckString`、どちらも警告なし）。文字列の綴りの誤りを、この版は見つけません。

## 単位の検査: 見つけたもの、見つけないもの

手引きの 1.27 は旗 `--unitChecking` を「単位の検査を有効にする」、既定は偽と書きます [1215]。モデルに `__OpenModelica_commandLineOptions = "--unitChecking"` を付けると、この旗が効きます（L1-4）。`UnitCheckBad` は `Q = Kp (Tset - T) + Tset`（W に K を足す形）で、手元の omc は、式の位置と「`Kp*(Tset - T)` の単位は W、`Tset` は K」を並べた警告を 1 組出しました。CI の omc 1.27.2 も同じ警告を出しましたが、同じ組が 3 回並び、式は `Kp * (Tset - T)` と空白が入りました（`BrokenDoc` の写しも、1 回目の読み出しの 3 行が 2 回目に 6 行で戻り、手元は 2 回目が空でした。原因は【未確認】）。どちらも結果は出ました（式 2 本・変数 2 個）。**単位の警告は、実行を止めません。**

旗を付けない `UnitBadOff` でも、手元の版も 1.27.2 も、検査（checkModel）で同じ警告を出しました。違いは、注記を付けた `UnitCheckBad` が、実行（simulate）の段でも警告を出したことです。手元の 1.28.0-dev では、検査の命令（`--checkModel`、内部の旗）が単位の検査を自分で入れるためでした。`--checkModel=true` だけで `instantiateModel` も警告し、`--unitChecking=false` でも `checkModel` は警告しました。注記の `--unitChecking` が足すのは実行の段の警告で、`--ignoreCommandLineOptionsAnnotation` で消えました。1.27 の手引きは `--checkModel` を載せないので、1.27.2 の原因は【未確認】です。

## 度 C の罠: 単位の検査は、数の取り違えを見つけない

設定温度を `Tset = 22` と書くと、型は K なので、22 K と読まれます（`UnitTrapWrong`）。`displayUnit = "degC"` は表示を替えるだけで、値の 22 に 273.15 は足されません。室温は `Tinf = 33.96 K`（約 -239 度 C）へ向かい、2000 s 後に 33.966 K でした。ヒーターの出力は `Kp (22 - 33.966)` = -11966 W と大きな負になります。`Tset = 22 + 273.15` と書いた `UnitTrapRight` は 294.10 K です（最後の室温の差は 260 K）。

単位の検査を付けた `UnitCheckTrap` は手元の版も 1.27.2 も警告なしでした。22 も 295.15 も、単位は K で整合しているからです。検査が見つけるのは、単位の組み合わせの誤りです。手元で足した形は次のとおりです（1.27.2 は未実行）。

| 形（`UFunBad` ほか） | 検査（旗なしでも） | 実行（旗あり） |
| --- | --- | --- |
| 関数の引数: W を K の引数へ | 見つけた | 見つけた |
| `der(T)` を K の変数へ、熱容量を J と宣言 | 見つけた | 見つけた |
| K の変数を W の式に足す | 見つけた | 見つけた |
| W を `unit = "1"` の変数へ | 見つけた | 見つけた |
| 数 5・単位の無いパラメータを W の式に足す | 見つけない | 見つけない |
| K の変数の `exp`、K を `degC` の変数へ | 見つけない | 見つけない |

どれの警告でも、結果は出ました。数や単位の無い量は、単位の誤りとして扱われませんでした。数の取り違えは `22 + 273.15` と書く、または K で書く型を使うことで防ぎます。

## unit = "1" と nominal

比のような無次元の量は `unit = "1"` と書きます [1213]。`nominal` は単位ではなく、スケーリングと許容誤差の基準になる値です。`unit`・`displayUnit` と取り違えないでください。使い方は [hvac L2-6](../hvac/l2-6-nominal-values.md) にあります。

## よくある誤り

- 「`displayUnit = "degC"` と書けば、値を度 C で書ける」: 値は `unit` で読まれます。22 と書けば 22 K です。
- 「単位の検査が静かなら、単位は正しい」: 手元の版も 1.27.2 も綴りの誤りも数の取り違えも見つけませんでした。
- 「単位が合わないと、実行が止まる」: `UnitCheckBad` は警告を出して、結果を出しました。
- 「`Nm` と書いてよい」: 仕様は `N.m` と書かせます。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/annot/`](../../../src/Modelica/language-experiments/annot/UnitRoomPlain.mo)、記録は [`data/language-annot/`](../../../data/language-annot/units.csv)（手元の omc 1.28.0-dev.beta.2、method は `dassl`）です。CI の omc 1.27.2 でも、式と変数の数、室温（K）の厳密解との最大誤差（許容 1e-5 K）、`displayUnit` を替えたモデルとの最大差、罠の値の照合が通りました（出典の節）。ヒーターの出力 `Q` の列も在りました。`Q` の厳密解との照合は、必須に上げたあとの CI の run でも通りました。単位の警告・文字列の通り方・`--unitChecking` の効く段は、起きたことを記録するだけで、落としません。ノートは `src/marimo/dd_language_units.py` です。

```bash
python3 src/Modelica/language-experiments/annot/refresh_language_annot.py
.venv/bin/python -m unittest tests.test_language_annot
```

## もっと深く

- 注記が決めること: [L1-4](l1-4-annotations.md)
- `SI` 型と単位の型の置き方（MSL の `Modelica.Units.SI`）: [03 章](../../chapters/03-language.md)
- 診断の読み方: [L1-5](l1-5-read-diagnostics.md)
- 確かめる問い: [exercises/annot.md](exercises/annot.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元。単位の形の表と原因は `data/language-annot-audit-2026-12/omc_probes.json`）。`Q` の照合が 1.27.2 で通ったことは、CI の run 52521479302（main 7fc973f）で見た。omc 1.27.2 は CI の run 52495073518（main 8fe8538）の `openmodelica` ジョブのログを読み、行を `data/language-ci-1272/diag_run52495073518.csv` に写した（警告の文面と回数はこの写し）。
- [1213] [Modelica Language Specification 3.6 の第 19 章 Unit Expressions](https://specification.modelica.org/maint/3.6/unit-expressions.html)（確認日 2026-12-29。冒頭と 19.1 の単位式の文法、`degC`、`"1"` を読んだ）。
- [1214] [Modelica Language Specification 3.6 の第 4 章 Classes, Predefined Types, and Declarations](https://specification.modelica.org/maint/3.6/class-predefined-types-and-declarations.html)（確認日 2026-12-29。4.8.1 の Real 型の属性（quantity・unit・displayUnit・min・max・nominal）を読んだ）。
- [1215] [OpenModelica 利用者の手引き 1.27: OpenModelica Compiler Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/omchelptext.html)（確認日 2026-12-29。`--unitChecking` の説明を読んだ）。
- 【未確認】旗を付けない検査が警告を出す 1.27.2 での原因（手元の 1.28.0-dev は `--checkModel`）。1.27.2 が同じ警告の組を 3 回出す理由。`quantity` を使う道具。仕様の 4 章の例（`unit = {"Nm", ...}`）は 19 章の `N.m` と合わない（ここは 19 章に従った）。
