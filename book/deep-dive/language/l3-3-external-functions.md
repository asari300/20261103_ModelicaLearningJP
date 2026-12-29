# L3-3 外部関数（C の関数の呼び方と ExternalObject）

- 段: L3（実装・仕様・ツール別）
- 前提: [L2-2 関数の規則](l2-2-functions.md)（関数・`derivative`・`FnHoldExt`）、[L1-5 エラーと警告の読み方](l1-5-read-diagnostics.md)（検査と `simulate` の段）、[L1-7](l1-7-result-files.md)の室。[ソルバー L3-9](../solvers/l3-9-borrowing-solvers.md)は `external` でソルバーを借りる側
- 読む時間: 約 40 分
- ここで分かること:
  - `external "C"` で C の関数を呼ぶ書き方（`Include` に本体を書く形、ヘッダを読む形）と、引数・配列・戻り値が C の型へどう対応するか
  - `ExternalObject` の constructor・destructor が、C の側で確保と解放をする仕組みと、呼ばれた回数の数え方
  - 同じ計算を Modelica の関数で書いた形と、全部の行で比べた結果。壊した 3 つが、どの段のどの文で止まるか

## 題材: 室の計算を C に出す

L1-7 と同じ室（熱容量 200000 J/K、壁 50 W/K、外気 0 度、ヒーター 500 W）で、熱損失 `G (T - Tout)` を C の関数で計算します。同じ式を Modelica の関数で書いた状態 `Tmo` を同じモデルに置き、`T` と全部の行で比べます。時定数は 4000 s で、厳密解は L1-7 と同じ `T = 10 (1 - exp(-t / 4000))` です。

## 書き方 1: Include に本体を書く

```modelica
function lossC
  input Real G; input Real Ti; input Real To;
  output Real q;
external "C" q = ext_loss(G, Ti, To)
  annotation(Include = "static double ext_loss(double G, double Ti, double To) { return G * (Ti - To); }");
end lossC;
```

仕様は `Include` を、外部関数の呼び出しに要るファイルを生成コードへ取り込む注釈とし、中身は C89 の記述とします [1300]。`Include` があるとき、プロトタイプは自動で作られず、`Include` に在るものと見なされます [1300]。この形は別のファイルが要らず、`ExtLoss` はそれだけで動きました（式 4・変数 4）。`T` の厳密解との最大誤差は 4.8e-9、`T` と `Tmo` の最大差は全部の行（22 行）で 0 でした。0 は手元の 1 回の結果で、CI の 1.27.2 も同じ式 4・変数 4・22 行・差 0 でしたが、最大誤差は 4.7e-9 で、手元と 3 桁目から違いました。末尾の桁は変わりうるので、CI では 1e-7（許容誤差の 1000 倍）以下を必須にします。

## 引数の対応

既定の対応は入力が `Real`→`double`、`Integer`・`Boolean`・列挙型→`int`、`String`→`const char *` で、出力は同じ型へのポインタです [1300]。外部呼び出しを式（`q = ext_loss(...)`）で書くと、左辺の出力が C の戻り値になり、ほかの出力はポインタです。列挙型は 1 から数えた整数です [1300]。`String` を返せるのは、文字列リテラル・入力の文字列・`ModelicaAllocateString` で確保した文字列のポインタです [1300]。呼び出しの引数は成分の参照・定数・`size(配列, 次元)` だけが書けます [1300]。

配列は明示の呼び出しでは大きさも自分で渡します。呼び出しを書かないと、配列のあとに大きさが `size_t` で続きます [1300]。`ExtInterp` は表（L2-11 の 6 行）の線形補間を C で行い、`external "C" v = ext_interp(x, y, size(x, 1), u)` と書きます。C は `double ext_interp(const double *x, const double *y, size_t n, double u)` で、`size(…)` の引数は `size_t` です [1300]。配列は行優先で渡り、入力は `const` のポインタです [1300]（手元の omc で 2 × 3 を確認）。C の関数が入力を書き換えてはいけません [1300]。`ExtInterp` の `T` の最大誤差は 1.3e-8 で、`Modelica` で書いた `ToutMo`・`QMo`・`Tmo` との差は全部の行（182 行）で 0 でした。CI の 1.27.2 も同じ（182 行・9 列、1.3e-8、差 0）です。`Include` のプロトタイプが `int` なのに Modelica が `Real` を渡す例は、止まらず切り捨てた値が C に渡りました（手元の 1 例）。

## ExternalObject: 確保と解放

C が呼び出しの間に持つ記憶は、`ExternalObject` から継ぐクラスにします。constructor と destructor の 2 つだけを持ち、constructor は最初の使用の前に 1 回、destructor は最後の使用の後に 1 回呼ばれます [1300]。C の側では `void *` です [1300]。

`ExtObject` は、constructor が表を `malloc` で確保して写し、destructor が `free` します。評価の関数が回数を数え、`ModelicaFormatMessage` で出します。実行の記録では constructor の `ext_tab_new: 6 points` が 2 回（外気温の表とヒーターの表）、destructor の `ext_tab_free: 966 evaluations` が実行の終わりに 2 回出ました（CI の 1.27.2 も同じ）。呼ばれた回数 966 は、ソルバーの刻みで決まる数で、教材の主張にはしません。`T` の最大誤差は 1.3e-8、`Tmo` との差は 0 でした。

## ヘッダから読む形（観察）

`ExtLossH` は同じ C を `ext_loss.h` に置き、`Include = "#include \"ext_loss.h\""` と `IncludeDirectory = "modelica://ExtLossH/Resources/Include"` で読みます [1300]。手元の omc は `.mo` の隣の `Resources/Include` を探し、同じ結果（誤差 4.8e-9、差 0）を出しました。この解決の規則は 1 つの配置の観察で、別の読み込み方は【未確認】です。CI の 1.27.2 でも同じ結果（誤差 4.7e-9、差 0）が出ましたが、観察にとどめ、必須にしません。`Library`（コンパイル済みのライブラリ）は読んだだけで、動かしていません。

## 壊した 3 つ

| モデル | 誤り | 止まった段 | 文（手元と CI の 1.27.2） |
| --- | --- | --- | --- |
| `BrokenExtType` | C が `const double *`、Modelica が `Real` を渡す | C のコンパイル | `passing 'double' to parameter of incompatible type 'const double *'` |
| `BrokenExtName` | 宣言だけで定義の無い `ext_missing` | リンク | `undefined reference to 'ext_missing'` |
| `BrokenExtC` | `Include` の C の括弧が足りない | C のコンパイル | `expected ')'` |

3 つとも `checkModel` は通り（式 4・変数 4）、結果は出ません。誤りは `simulate` の中の C のコンパイル（手元は `clang`）とリンクで初めて出ました。文は C のコンパイラの言葉なので、鍵の語（`incompatible type`・`undefined reference`・`expected`）だけを見ます。CI の 1.27.2 は、`clang` を apt で入れ、omc が `clang -Os` で呼んでいました（手元の 1.28.0-dev は `-O2`。出典の節）。止まった段と鍵の語は 2 つの版で同じで、位置は違います。`BrokenExtType` の位置は手元が `run_functions.c:27:31`、CI が `21:29`。`BrokenExtName` の未定義の参照の番地は、手元の記録が `.text+0x71`、CI が `0x1` と `0x16`（`omc_` と `boxptr_` の 2 つの関数）でした。`BrokenExtC` は同じ文・同じ位置です。

## よくある誤り

- 「外部関数の誤りは `checkModel` で見つかる」: 3 つとも通ります。C の誤りは `simulate` のビルドで止まります。
- 「`Include` に `static` で書けば、どの関数にも足りる」: 注釈の無い外部関数には、omc が `extern` の宣言を作ります。後から `Include` の `static` の定義が来ると、`static declaration of 'ext_tab_free' follows non-static declaration` で止まりました（手元で 1 度。直したので記録だけ）。関数ごとに `Include` を付けます。
- 「結果が出れば C の関数は正しい」: [L2-2](l2-2-functions.md) の `FnHoldExt` は、微分される位置の `external` で、古い版が止めずに誤った値を出しました。結果が出ても `T` を厳密解と比べます。

## 数値例（この教材で実行したもの）

モデルと C は [`src/Modelica/language-experiments/data/ext/`](../../../src/Modelica/language-experiments/data/ext/ExtLoss.mo)、記録は [`data/language-data/ext/`](../../../data/language-data/ext/runs.csv)（手元の omc 1.28.0-dev.beta.2、method は `dassl`、許容 1e-10）です。実行は 9 回でした（調べに 2 回、記録に 7 回）。CI の 1.27.2 は run 52575472434（main の dea3cea）で 7 つとも動かし、写しは [`data/language-ci-1272/diag_run52575472434.csv`](../../../data/language-ci-1272/diag_run52575472434.csv) です。ノート `src/marimo/dd_language_data.py` が、CI で `T` の厳密解との差と `T` と `Tmo` の差だけを必須にします。

## もっと深く

- 関数と `derivative`: [L2-2](l2-2-functions.md)。外部のソルバーを借りる側: [ソルバー L3-9](../solvers/l3-9-borrowing-solvers.md)
- 確かめる問い: [exercises/data.md](exercises/data.md)

## 出典

- 確認日: 2026-12-30。omc 1.28.0-dev.beta.2 で実行（手元）。CI の omc 1.27.2 は run 52575472434（main の dea3cea、15 ジョブすべて success）の `openmodelica` ジョブのログで 7 モデルが動いた（写しは `data/language-ci-1272/diag_run52575472434.csv`）。手元との行ごとの比較は `data/language-ci-1272/provenance.md`。C のコンパイラの根拠は、前の run 52555870175 の `clang` の行の写し（`data/language-ci-1272/clang_run52555870175.txt`）にも残る。
- [1300] [Modelica 言語仕様 3.6 第 12 章 Functions](https://specification.modelica.org/maint/3.6/functions.html)（確認日 2026-12-30。12.9 の全体を読んだ。引数と戻り値の対応、配列と `size_t`、`Include`・`IncludeDirectory`・`Library` の注釈、`ExternalObject` の規則。12.9.5 の例 3 つと 12.9.6 の文字列確保は S290 で読んだ。`ModelicaMessage` 系は一覧だけ。FORTRAN 77 は読んでいない）。
- 【未確認】`Library`・`LibraryDirectory` で作った共有ライブラリの呼び出し。C89 モードでのコンパイル（omc の既定の旗で、`-std` は指定していない）。FORTRAN 77。Windows・macOS。`IncludeDirectory` の解決は 1 つの配置だけ（1.27.2 も同じ配置）。
