# 23 RustとFMUライフサイクル：所有権で、作った順の逆に片付ける

## 学習目標・前提・時間

- Rust の FMI 呼び出しで、作る順と壊す順を、ソースの行つきで説明できる。
- FFI で呼ぶ FMI の関数と `unsafe` の数を、ソースから数えられる。
- 失敗して戻っても `fmi2FreeInstance`、`dlclose` の順で片付く理由を、`Drop` で説明できる。

前提は [22 PythonによるFMU実行](22-python-fmu.md) の 5 段と [20 FMIとFMUの境界](20-fmi.md)。時間は 60 分。次は [24 SSPの構造](24-ssp.md)。信頼できない FMU は読み込まず、実設備には接続しない。

## 原理

FMU は C の関数を並べた共有ライブラリで、呼ぶ順と解放は呼び出し側が守る。Rust なら片付けを `Drop` に任せられる [231]。C を呼ぶには `extern "C"` で関数を宣言し、呼び出しを `unsafe` に入れる [232]。`unsafe` は、コンパイラが確かめない約束を人が守る印である。

この例の C との境界は 3 つ。共有ライブラリの `dlopen`・`dlsym`・`dlclose`、メモリの `calloc`・`free`、可変引数のロガー `fmi_logger`（C の 7 行）。FMU の 9 個の関数は `dlsym` で探し、`transmute` で関数ポインタにする。型が C の署名と違っても通るので、一致は人が守る。

## 作る順と壊す順

1. 作る: `dlopen` で開き（`fmi2-feedthrough.rs:24`）、すぐ `Library` に包む（`fmi2-feedthrough.rs:26`）。`fmi2Instantiate` の結果を `Instance` に包む（`fmi2-feedthrough.rs:43`）。包む前の失敗には、閉じる物が無い。
2. 使う: 初期化、`fmi2SetReal`、`fmi2DoStep`[62]、`fmi2GetReal`、`fmi2Terminate`。
3. 壊す: `Library` と `Instance` に `Drop` がある（`fmi2-feedthrough.rs:10`、`fmi2-feedthrough.rs:19`）。所有者がスコープを出ると値は破棄され [230]、ローカル変数は宣言の逆順に破棄される [231][233]。`lib` を先に宣言したので、`fmi2FreeInstance`、次に `dlclose` の順になる。FMU の関数は共有ライブラリの中にあるので、先に `dlclose` すると free を呼べない [235]。成功の経路は `drop(instance); drop(lib);` と明示し（`fmi2-feedthrough.rs:53`）、戻る経路も同じ規則で同じ順になる。
4. 型が守らないこと: `Instance` は `Library` を借用しない。順序は宣言の並びと明示の `drop` が守り、入れ替えても通る。実行時の順序の試験は無い（並びは図が見る）。
5. `terminate` は status が成功のときだけ（`:51`、出力不一致は `:50`）。FMI は `fmi2Error`・`fmi2Fatal` の後の `fmi2Terminate`、`fmi2Fatal` の後の `fmi2FreeInstance` を認めない [234][62]。`status()` が 0・1 以外を `Err` にして `?` で戻し、4 なら `Drop` が free を飛ばす（`:20`）。

## 数値例 1: 実 FMU の記録 t=1 output=2

公式 Feedthrough FMU に入力 2.0 を設定し、`doStep(0.0, 1.0)` で t = 1 に進めて読むと 2.0 になる。許容は 1e-12（`fmi2-feedthrough.rs:50`）。

22 章の u(t) = t は 1 刻み遅れたが、ここは入力が一定で、y(t + h) = u(t) = 2 になる。`rust` ジョブは run 46887221268 で合格した。`t=1 output=2` は S009 の手元の記録で、ログに無い。

## 数値例 2: ソースから数える

`fmi2-feedthrough.rs` は 55 行で、図のモジュールが正規表現で数えた（ソースを読んだだけ）。

- `dlsym` で探す FMI の関数は 9 個で、試験のモック FMU の 9 個と同じ。
- `extern` の関数は 7 個。`unsafe` ブロックは 8（`Drop` の中 2、`dlopen` と `dlerror` 2、記号の探索 2、`fmi2Instantiate` 1、実験 1）。
- `Instance` を作った後に戻る場所は 8 か所（`?` が 7、`return Err` が 1）。

## 22 章との対応

| 段 | Python（`fmu_bridge.py`） | Rust（`fmi2-feedthrough.rs`） |
| --- | --- | --- |
| 読む | `read_model_description`（10） | 読まず、GUID（41）と値の参照（47・49）は直書き |
| 作る | `instantiate`（19〜22） | `dlopen`（24）、`dlsym`（34〜36）、`fmi2Instantiate`（41） |
| 初期化 | 23〜25 | 45 |
| 刻み | 27〜29 | 47〜49 |
| 終了 | `terminate`（30）、`finally` の `freeInstance`（34〜37） | `terminate`（51）、`Drop`（53） |

Python は `finally`、Rust は `Drop` で片付ける。

## 構成図

```mermaid
flowchart TB
  A["dlopen: Library"] --> B["dlsym 9 個"]
  B --> C["fmi2Instantiate: Instance"]
  C --> D["初期化 3 つ"]
  D --> E["SetReal, DoStep, GetReal"]
  E --> F["fmi2Terminate"]
  F --> G["drop Instance: fmi2FreeInstance"]
  G --> H["drop Library: dlclose"]
  D -.->|"失敗して戻る"| G
  E -.->|"失敗して戻る"| G
```

破線は失敗して戻る経路で、`terminate` を通らず、`Instance`、`Library` の順に破棄される。

## 実行

```bash
python3 src/Python/figures/fig_rust_fmi_order.py
cargo test --manifest-path src/Rust/fmi-feedthrough/Cargo.toml --locked
REFERENCE_FMU_DIR="$PWD/data/cache/fmi-ssp/feedthrough" cargo test --manifest-path src/Rust/fmi-feedthrough/Cargo.toml --locked -- --ignored --nocapture
```

1 本目は `data/rust-fmi-order/` に CSV と図を作り、cargo は呼ばない。2 本目はモック試験、3 本目は `python3 scripts/fetch_reference_fmu.py` で参照 FMU を取得してから動かす実 FMU の試験。2・3 本目は未実行。

## 期待結果と図の読み方

![fmi2-feedthrough.rs の 14 の出来事と、Library と Instance の寿命の棒](../../data/rust-fmi-order/ownership_order.svg)

縦はソースの順、右の 2 本の棒が `Library` と `Instance` の寿命である。内側の `Instance` が先（1）、`Library` が後（2）に閉じる。

| 内容 | 区分 | 根拠 |
| --- | --- | --- |
| 図と、行・数の読み取り | 実行した（手元、Python の標準ライブラリ） | 図のモジュール（S085） |
| モック FMU の試験 3 件 | CI で実行 | run 46887221268 の `rust` ジョブ |
| 後始末のモック試験 4 件（`fmi_shutdown.rs`） | 未実行（手元ではコンパイルもしていない） | CI の `rust` ジョブで確かめる |
| 公式 Feedthrough の実 FMU の試験 1 件 | CI で実行 | 同上。`t=1 output=2` は S009 の手元の記録で、ログには出ない |
| 手元の `cargo`、実行時の順序の試験、他 ABI、実機 | 未実行 | 動かしていない |

## よくある誤りと切り分け

- `missing symbol fmi2…`: FMU の版か名前が違う。確認: `dlsym` の 9 個の名前と `fmiVersion`。
- `dlopen` の失敗: `Feedthrough.so` が無い。確認: エラー文（`fmi2-feedthrough.rs:25`）。
- `fmi2Instantiate failed`: GUID（`fmi2-feedthrough.rs:41`）が別の FMU のもの。この例は公式 Feedthrough 専用である。

## 演習

[演習 23](../exercises/23-rust.md) の 5 問と発展 1 問（順序、読み替え、戻る経路、数える、区分、型）。

図解は [ch23-rust-ownership-order.html](../figures/explainers/ch23-rust-ownership-order.html)。ノートは `src/marimo/ch23_rust_fmi_order.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- 壊す順は作る順の逆で、Rust は宣言の逆順に `Drop` を呼ぶ。
- FMI の関数 9 個と `unsafe` ブロック 8 か所を数えた。順序は型でなく宣言の並びが守る。
- Rust の実行は CI の記録（手元は未実行）。

次は [24 SSPの構造](24-ssp.md)。組込みは [29 Modbus のレジスタ](29-modbus.md)。

## 制約と出典

- 確認日: 2026-12-02。Linux x86_64 だけ、公式 Feedthrough 専用（GUID と値の参照は直書き）、CS のみ。
- [62] <https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/4_2_co-simulation_api.adoc>（22 章で取得）。
- [230] <https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html>（確認日 2026-12-02 UTC）。
- [231] <https://doc.rust-lang.org/book/ch15-03-drop.html>（同上）。
- [232] <https://doc.rust-lang.org/book/ch20-01-unsafe-rust.html>（同上）。
- [233] <https://doc.rust-lang.org/reference/destructors.html>（同上）。
- [234] <https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/2_1_common_api.adoc>（同上）。
- [235] <https://man7.org/linux/man-pages/man3/dlclose.3.html>（同上、要旨のみ）。

[//]: # (chapter-type: v2)
