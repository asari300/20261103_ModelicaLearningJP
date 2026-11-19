# 23 RustとFMUライフサイクル

## 学習目標・前提・時間
目的はRustとFMUライフサイクルの境界と検証範囲を説明できること。前提は基本的な微分方程式とPython、目安30分。安全上、実設備に接続しない。

## 原理と用語
RustではFMUインスタンスの所有者を一つに保ち、instantiate、初期化、step、terminate、freeの順序と失敗時の片付けを型またはRAIIで表す。

## 適用時の判断
熱流保存則の例に加え、Rust FFIで公式FMI 2 CS Feedthroughをロードする例がある。Linux x86_64の限定実行記録は[Rust README](../../src/Rust/fmi-feedthrough/README.md)と[検証記録](../../doc/reports/validation.md)を参照。正常系とsetup失敗時のfreeおよびNaN拒否を試験したが、任意FMU・全異常経路・他ABIの検証ではない。信頼できないFMUはネイティブコードであり隔離が必要。

## データの流れ

```mermaid
flowchart LR
  A[入力と単位の確認] --> B[モデル・変換]
  B --> C[出力と品質]
  C --> D[残差・範囲の確認]
```

入力と出力の対応を保つため、各境界で単位、時刻、失敗時の扱いを確認する。矢印は実ネットワークの存在を意味しない。

## コードと具体例
[実装](../../src/Rust/fmi-feedthrough/src/bin/fmi2-feedthrough.rs)ではインスタンスを所有する`Instance`の`Drop`でfreeし、共有ライブラリより先に解放する。FMI 2のloggerは可変引数なので[C側の実装](../../src/Rust/fmi-feedthrough/src/fmi_callbacks.c)で`va_list`を扱う。構造体は`repr(C)`、VRはu32、配列長はusize、ステータスとBooleanはC intである。ターゲットのABIと一致することが前提で、任意FMU対応ではない。

```sh
REFERENCE_FMU_DIR="$PWD/data/cache/fmi-ssp/feedthrough" cargo test --manifest-path src/Rust/fmi-feedthrough/Cargo.toml --locked -- --ignored --nocapture
```

実FMUの値2とsetup失敗時freeを検証する。詳細とライセンスは[Rust README](../../src/Rust/fmi-feedthrough/README.md)。

## 実行と期待値
上のコマンドの前に取得scriptを実行。環境変数なしでは実FMU試験は実行されない。

## エラーと対処
`missing symbol`はFMI版またはモデルの不一致。`dlopen`失敗はLinux版バイナリや依存ライブラリを確認する。

## 演習
初期化に失敗したインスタンスのfreeは？ ヒント: 対象の入力と符号を上の定義に戻す。

## 解答・評価
取得できた資源の所有権に応じ必ずfreeする。terminateが可能かは状態に依存する。 根拠と単位を説明できたかを評価する。

## 制約と一次出典
確認日2026-11-05 UTC、対象: rustc 1.99.1。一次情報: https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html 。取得状態は[出典台帳](../../doc/research/sources-integration.json)を参照。実行済み範囲と未実施は[検証記録](../../doc/reports/integration-validation.md)。
