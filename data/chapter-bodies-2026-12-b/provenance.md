# 13〜24 章の本文の監査（S198、記号 b）の記録の出どころ

日付: 2026-12-23。手元（WSL、cargo 1.99.1）で実行した。

## rust_order_mutation.csv

`src/Rust/fmi-feedthrough/` を作業用の一時フォルダへ写し、`src/bin/fmi2-feedthrough.rs` を 1 か所だけ書き換えて `cargo test --locked --offline -j 2 --no-fail-fast` を回した。リポジトリのソースは書き換えていない。

- base: 書き換えなし。7 件成功、1 件 ignore（実 FMU の試験は `REFERENCE_FMU_DIR` が要る）。
- M1: 成功の経路の `drop(instance); drop(lib);`（53 行）を `drop(lib); drop(instance);` に入れ替えた。`success_terminates_then_frees` が落ちた。`tests/fmi_shutdown.rs:39` の `r.out.status.success()` が偽で、メッセージ（FMU の stderr）は空だった。プロセスが成功で終わらなかったことまでは確かめたが、シグナルの種類は確かめていない。
- M2: `let mut slot: Option<Instance> = None;` を `let lib=Library(raw);` の前に置き、`Instance` をそこへ入れる形にして、戻る経路のローカル変数の破棄の順を `Library` が先になるようにした。戻る経路を通る 4 件が落ち、成功の経路の 1 件は通った。

この結果が示すのは、順序を入れ替えるとモックの試験が落ちることまで。順序そのものを記録して比べる試験ではない（`fmi2FreeInstance` と `dlclose` の時刻を記録していない）。

## 他の再計算

標準ライブラリの Python だけで、試験（`tests/test_chapter_bodies_b.py`）の中で行う。ここに記録する数字はない。
