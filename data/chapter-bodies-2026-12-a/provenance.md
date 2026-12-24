# 01〜12 章の本文の監査（S197）が使った記録の出どころ

## principles.mo / principles.mos / principles.txt

- 目的: 03・04・06 章の「条件」の文（初期条件の不足と過剰、`stream` 変数、`redeclare` と `replaceable`）が、実行体でどうふるまうかを確かめる。章の数値の根拠にはしない。
- 実行日: 2026-12-23。実行体: OpenModelica `v1.28.0-dev.beta.2+cmake`（手元。章と CI が使う 1.27.2 ではない）。ふるまいの原則（警告つきで `start` が使われる、食い違うと初期化が失敗する、`replaceable` が無いとエラー、`stream` 変数は接続の式を足さない）だけを根拠にし、数値は章の根拠にしない。
- 実行の形: 空の作業ディレクトリに `principles.mo` と `principles.mos` を置き、`omc principles.mos` を 1 回回した。ネットワーク・外部ライブラリは使っていない。
- `principles.txt` は出力から、作業ディレクトリの絶対パスを `<work>` に置き換え、所要時間の行を除いたもの。
- 読み取れる結果:
  - `NoFixed`（`x` に `start = 1` だけ、`fixed` なし、`der(x) = -x`）: 警告「初期条件が十分に指定されていない」のうえで実行でき、`val(x, 0) = 1.0`（`start` が使われる）。
  - `OverConsistent`（`start` と `initial equation` が一致）: 警告「初期条件が過剰」のうえで実行でき、`val(x, 1) = 0.36788`。
  - `OverInconsistent`（`initial equation` が食い違う）: 実行が失敗し、「初期化問題が矛盾している」と報告する。
  - `RedeclareNotReplaceable`: `checkModel` が「`Heat` が replaceable であることが必要」というエラーで失敗する。
  - `NetWithoutStream` は 4 式・4 変数、`NetWithStream` は 6 式・6 変数。`stream` 変数には、接続の式（等号も和も）が足されない。
