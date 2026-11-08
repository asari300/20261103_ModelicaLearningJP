# Rumoca：Rustによる Modelica フロントエンド

## 学習目標・前提・時間

目標：IR生成とシミュレーションを別段階として扱う。 前提：Modelica の基本式と単位。目安：45分。

## 対象と位置づけ

CogniPilot の Rumoca は Rust 製の Modelica コンパイラで、parse、resolve、instantiate、flatten、DAE を含むパイプラインとシミュレーション・各種出力を掲げる。開発中で不具合に注意と明記する。[8] 公式READMEはコンパイル時の `--emit solve-json` と `sim` の別コマンドを示すが、これだけで全言語機能や外部ライブラリをサポートするとは言えない。[8]

## 構成と境界

```mermaid
flowchart LR
  Modelica --> parse --> flatten --> DAE
  DAE --> IR
  DAE --> 数値シミュレーション
```

矢印は情報・エネルギーまたは作業の関係を示す。接続変数の符号と実装依存は別途確認する。

## 原理と単位

同梱 [Decay.mo](../../src/Modelica/rumoca/Decay.mo) は dx/dt=−kx、k=0.1 [1/s]、x(0)=1 のため解析解 x=exp(−0.1t)。

## 手順と期待結果

リリース v0.10.4 の配布バイナリ（Linux x86_64、SHA-256 を固定）を取得し、`rumoca compile Decay.mo --model Decay --emit solve-json` で IR を、`rumoca sim Decay.mo --model Decay --t-end 10 --dt 0.1 -o Decay.csv` で結果を得る。ソースからのビルドは試していない。[8] 入力と実行環境は [例](../../src/Modelica/rumoca/README.md) にある。

期待結果は境界条件と版を記した再現可能な記録であり、この章の説明だけでは実行成功の証拠にならない。

## エラーと切り分け

`rumoca` 不在は依存未導入。コンパイルが成功しても積分結果の一致は別に確かめる。`Decay.mo` は下の節のとおり解析解と一致した（他のモデルは未検証）。使う版のヘルプとサポート表を確認。

## 演習とヒント

t=10 s の解析値は？ IR成功だけで検証十分か。

ヒント：上の境界と式に戻り、何が既知でどの単位かを書き出す。演習一覧は [こちら](../exercises/27-rumoca.md)。

## 解答・評価基準

exp(−1) ≈ 0.368。IR生成だけでは不十分で、積分結果と初期条件を比較する。

## 制約と確認日

Rumoca v0.10.4 の CLI は 2026-11-08 に CI で `Decay.mo` を実行した。Rust でのソースビルドは未実施。READMEの現状は変わり得るため版を固定し、完全な他コンパイラ代替とは扱わない。 情報確認日：2026-11-05 UTC（実行は 2026-11-08）。

## IR と解析解を照合する順序

`Decay.mo` の状態 x は無次元、k は 0.1 s⁻¹。読み込み成功→モデル解決→flatten→DAE生成→数値積分は別々の検証点である。[8] 生成した IR に状態・初期条件・微分方程式が存在するか確認し、次に t=0 と 10 s の結果を解析解 1 と約 0.368 に照らす。未対応構文や外部関数の失敗はエラーと版を残し、構文全体の互換性を推定しない。CI（run 42466555449、Rumoca v0.10.4）の結果は、solve IR が状態 1・パラメータ 1 を持ち、t=10 s で x = 0.3678796（解析解 0.3678794）、101 点すべてで解析解との最大差 1.9e-7（既定の許容差、基準は 1e-4）だった。

## Sources

[8] https://raw.githubusercontent.com/CogniPilot/rumoca/main/README.md — Rumoca
