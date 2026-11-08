# Rumoca 最小入力（v0.10.4 の CLI を CI で実行）

`Decay.mo`（`der(x) = -k*x`、k = 0.1 s⁻¹、x(0) = 1）は外部ライブラリを要しない。Rumoca は Rust 製の Modelica コンパイラで、リポジトリは [CogniPilot/rumoca](https://github.com/CogniPilot/rumoca)。

## 版・取得・ライセンス

| | |
| --- | --- |
| 版 | **v0.10.4**（2026-11-02。2026-11-08 時点の最新リリース） |
| 取得 | リリースの配布バイナリ `rumoca-linux-x86_64`（83 MB）。SHA-256 `1b99d867b62240955feb980af1ef0aa5cf35f8b0901e248b533f57f4879b216b`（リリース API の `digest` から取り、CI が `sha256sum -c` で確かめる）。GlobeMode（`~/monorepo/Chaos/20261018_GlobeMode`）の `cargo xtask fetch-rumoca` と同じ考え方（版を固定し、ハッシュを確かめる）。github.com の直リンクが 504 を返し続けることがあるので、`gh release download` で取る |
| ライセンス | Apache-2.0（[リポジトリ](https://github.com/CogniPilot/rumoca)。確認 2026-11-08）。バイナリはリポジトリに取り込まない。商標「Rumoca」は許諾されないので、この教材の製品名には使わない。GlobeMode の `doc/licenses.md` も同じ扱い（Apache-2.0、改変したら明記、商標は使わない） |
| 出典 | [リリース v0.10.4](https://github.com/CogniPilot/rumoca/releases/tag/v0.10.4)、[README](https://github.com/CogniPilot/rumoca/blob/main/README.md) |

## 実行（CI の `rumoca` ジョブ）

```sh
rumoca compile src/Modelica/rumoca/Decay.mo --model Decay --emit solve-json > /tmp/decay-solve.json
rumoca sim src/Modelica/rumoca/Decay.mo --model Decay --t-end 10 --dt 0.1 -o /tmp/Decay.csv
python3 src/Modelica/rumoca/verify_decay.py /tmp/Decay.csv /tmp/decay-solve.json
```

`sim` の出力は、拡張子が `.csv` なら時刻と変数の CSV（`time,x`）、指定しなければ `Decay_results.html`。[verify_decay.py](verify_decay.py) が、結果を見る前に決めた基準（解析解との差 < 1e-4、単調に減る、solve IR が状態 1・パラメータ 1）で確かめる。

## 結果（run 42466555449、2026-11-08）

- solve IR: 状態 1、パラメータ 1。
- シミュレーション: 101 点（t = 0〜10 s）、x(10) = 0.36787963（解析解 exp(−1) = 0.36787944）。解析解との最大差 **1.94e-7**（既定の許容差）。射影の失敗は 0 回。

## 制限

- `Decay.mo`（1 状態）だけ。Rumoca が MSL などの大きなライブラリをどこまで扱えるかは確かめていない（GlobeMode の記録では未対応のものが多い）。
- 他のコンパイラ（OpenModelica）の代わりとは扱わない。ソースからのビルドは試していない。
- 結果の HTML（`Decay_results.html`）は使っていない。
