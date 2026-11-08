# Rumoca 最小入力

`Decay.mo` は外部ライブラリを要しない。公式ソースツリーと Rust ツールチェーンが別途ある場合、そのツリーから `cargo run -p rumoca -- compile /絶対パス/src/Modelica/rumoca/Decay.mo --model Decay --emit solve-json`。ここでは Rumoca 未導入につき未実行。出力が IR であることと、積分器での時系列一致は別の検証。
