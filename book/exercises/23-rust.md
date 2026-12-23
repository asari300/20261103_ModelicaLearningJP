# 演習23 RustとFMUライフサイクル：所有権で、作った順の逆に片付ける

特に断らない限り、対象は `src/Rust/fmi-feedthrough/src/bin/fmi2-feedthrough.rs`（55 行）で、行番号はこのファイルのもの。数は `src/Python/figures/fig_rust_fmi_order.py` が正規表現で数えた値に合わせてある。この演習では Rust を動かさず、ソースと CI の記録を読む。

## 問題1 作る順と壊す順

次の 7 つを、呼ばれる順に並べよ。そのうち、`Library` の寿命の内側にあるものはどれか。

`fmi2DoStep`、`dlclose`、`fmi2Instantiate`、`fmi2FreeInstance`、`dlopen`、`fmi2Terminate`、`fmi2SetupExperiment`

## 問題2 22 章との読み替え

(a) 22 章の `fmu_bridge.py` が `finally` で書いた `freeInstance` は、Rust ではどの仕組みが受け持つか。行を答えよ。
(b) Python の `read_model_description` に当たる処理は Rust に無い。GUID と値の参照はどこに書いてあるか。別の FMU に差し替えると何が起きるか。

## 問題3 戻る経路

次の 4 つの場合に、`fmi2Terminate`・`fmi2FreeInstance`・`dlclose` のどれが呼ばれるか答えよ。

(a) `dlopen` が失敗する（`fmi2-feedthrough.rs:25`）。
(b) `fmi2SetupExperiment` が status 3 を返す（モック FMU の試験）。
(c) 成功の status のまま、出力が NaN になる。
(d) すべて成功する。

## 問題4 数える

(a) `dlsym` で探す FMI の関数は何個か。そのうち実験の `unsafe` ブロック（44 行）の中で直接呼ぶのは何個か。残りはどこで呼ばれるか。
(b) `extern` で宣言した関数は何個か。libdl のものは何個か。
(c) `unsafe` ブロックは何か所か。`Drop` の中にあるものは何か所か。

## 問題5 結果の区分

次を「実行した（手元）」「CI で実行（既存の記録）」「未実行」に分けよ。

(a) 図のモジュールが `dlopen` を 24 行と読むこと。
(b) モック FMU の試験 `frees_instance_after_setup_error` が通ること。
(c) 手元で `cargo test` を回して通ること。
(d) 公式 Feedthrough の実 FMU が `t=1 output=2` になること。
(e) Windows で同じ FMU を読み込めること。

## 発展問題 型で縛る

`Instance` は `Library` を借用していないので、`drop(lib)` を `drop(instance)` より先に書いてもコンパイラは止めない。`Instance` に `Library` への参照を持たせると何が変わるか。変えても守れないことを 1 つ挙げよ。

### ヒント

1: 外側から作り、内側から壊す。`dlopen` が一番外。
2: (a) `Drop` の実装は 2 つある。(b) 41・47・49 行。
3: `?` で戻る前に、何を作り終えていたか。
4: 図の `unsafe_sites.csv` の `kind` 列を見る。
5: 手元で動かしたか、記録を引くか、まだ動かしていないか。
発展: 参照にはライフタイムが付く。`transmute` の署名は別の話。

### 解答と評価基準

1. `dlopen`、`fmi2Instantiate`、`fmi2SetupExperiment`、`fmi2DoStep`、`fmi2Terminate`、`fmi2FreeInstance`、`dlclose`。`Library` の寿命の内側にあるのは、間の 5 つ（`fmi2Instantiate` から `fmi2FreeInstance` まで）。`dlopen` は `Library` を作る前（24 行）、`dlclose` は `Library` を破棄する `Drop` の中で、`fmi2FreeInstance` は `Library` が閉じる前に呼ぶ。評価基準: FMU の関数は共有ライブラリの中にあるので、`dlclose` が最後だと述べている。
2. (a) `Instance` の `Drop`（19 行）。明示の `drop(instance)` は 53 行。(b) GUID は 41 行、値の参照は 47 行（入力 7）と 49 行（出力 8）に直書き。別の FMU では `fmi2Instantiate failed` で戻るか、読む変数が違う。評価基準: Python は XML から読み、Rust は読まないので汎用の読み込みではないと述べている。
3. (a) どれも呼ばれない。`Library` を作る前に戻る。(b) `fmi2Terminate` は呼ばれず、`fmi2FreeInstance`、`dlclose` の順に呼ばれる（試験は free の印のファイルで確かめ、メッセージは `setup: FMI status 3`）。(c) `fmi2Terminate`（50 行）、`fmi2FreeInstance`、`dlclose` の順（status は成功なので、戻る前に terminate を呼ぶ。試験は `fmi_shutdown.rs` で、CI（run 51244138043）と手元で成功）。(d) `fmi2Terminate`、`fmi2FreeInstance`、`dlclose` の順（`fmi2-feedthrough.rs:51` と 53 行）。評価基準: 8 か所の戻る場所で片付けが同じ順であることと、`terminate` は status が成功のときだけ（`fmi2Fatal` の後は free も飛ばす）であることを述べている。
4. (a) 9 個。実験のブロックの中は 7 個（`fmi2SetupExperiment`、`fmi2EnterInitializationMode`、`fmi2ExitInitializationMode`、`fmi2SetReal`、`fmi2DoStep`、`fmi2GetReal`、`fmi2Terminate`）。残る 2 個のうち `fmi2Instantiate` は 41 行の別のブロック、`fmi2FreeInstance` は `Drop` の中。(b) 7 個。libdl は 4 個（`dlopen`・`dlsym`・`dlclose`・`dlerror`）。(c) 8 か所。`Drop` の中は 2 か所。評価基準: 数を図のモジュールの出力と同じ値で答えている。
5. (a) 実行した（手元、Python の標準ライブラリ）。(b) CI で実行（run 46887221268 の `rust` ジョブ）。(c) 実行した（手元、2026-12-23。モック試験 7 件成功、実 FMU の 1 件は ignore で手元では未実行（CI では実行））。(d) CI で実行（実 FMU の試験の合格は run 46887221268。`t=1 output=2` は S009 の手元の記録で、ログには出ない）。(e) 未実行（Linux x86_64 だけが範囲）。評価基準: 手元と CI の値を混ぜず、run の ID を添えている。

発展の解答。`Instance<'a>` が `&'a Library` を持てば、`Library` を先に破棄する書き方はコンパイルできなくなり、順序を型が守る。変えても守れないのは、`transmute` で作った関数ポインタの署名が C の署名と合うことと、FMU が返した status の意味（`fmi2Fatal` の後の呼び出しなど）で、これらは人が確かめる。評価基準: 型が守る範囲（寿命の順序）と守れない範囲（C の署名）を分けている。この変更はこの教材のコードには入れておらず、コンパイルも試していない。
