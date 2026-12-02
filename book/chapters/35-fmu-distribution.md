# 35 FMUの流通と再現可能性：SHA-256 が保証することと、しないこと

## 学習目標・前提・時間

- SHA-256 の一致が言えること（内容が同じ）と言えないこと（誰が作ったか、安全か）を分けられる。
- 1 バイトの変更と ZIP の作り直しで、ハッシュがどう変わるかを説明できる。
- このリポジトリの固定（ハッシュ・指紋・版）を、何を何で確かめるかで言える。

前提は [20](20-fmi.md)・[24](24-ssp.md)、道具は [02](02-environment.md)。時間は 45 分。実設備には接続せず、手元で FMU を取得しない。

## 原理

SHA-256 は任意の長さのバイト列から 256 ビット（16 進で 64 文字）のダイジェストを作る。NIST の FIPS 180-4 はダイジェストを、作った後にメッセージが変わったかの検出に使うと定める [270]。一致して言えるのは、バイト列がダイジェストを作ったときと同じことだけである。

言えないことは 3 つ。誰が作ったか、安全か、期待値が正しいか。期待値も差し替えられるなら、一致に意味は無い【筆者の整理】。作者の確認は署名と、期待値を受け取る経路の信頼の話で、この章は扱わない。

## FMU に入るものと、配るときの注意

FMU は ZIP で、`modelDescription.xml`、`binaries/<プラットフォーム>/` の共有ライブラリ、任意の `sources/`・`resources/`・`documentation/` を持つ（[20](20-fmi.md)、[21](21-fmu-export.md)）。FMI 2.0.5 は次を定める [271]。

- 実装はソースかバイナリの少なくとも 1 つ。バイナリは `win64`・`linux64` などの名前の下に置く。
- 外部の資源に依存するなら `documentation/externalDependencies.{txt|html}` に書く。ライセンスの文は `documentation/licenses/` に置ける。
- 実行時ライブラリを許諾で同梱できないときは、受け取る側が置く。

配る側はどの OS と CPU のバイナリを入れるか、ソースを入れるか、第三者のライブラリと許諾の文をどこに書くかを決める。可否は許諾の原文を読む。

## このリポジトリの配り方

参照 FMU は入れず、取得して SHA-256 を照合する。`scripts/fetch_reference_fmu.py` は、Reference FMUs v0.0.42 の ZIP（b6b4a195…）、SSP 2.0 の ZIP、その中の `2.0/Feedthrough.fmu`（97efc93d…）の期待値を持ち（`fetch_reference_fmu.py:17`）、違えば `ValueError` にする（`fetch_reference_fmu.py:23`）。

`THIRD_PARTY_NOTICES.md` は、取得した FMU と、SSP に格納した FMU を、元の条件を確認せずに再配布しないとする。`LICENSE`（Apache-2.0）は所有者が書いたものだけに当たる（ADR-0005）。

GitHub の API が v0.0.42 の資産に返す digest は、ZIP の期待値と一致した（2026-12-03、メタデータのみ。資産は取得していない）[272]。ただし同じ配布元の値で、署名ではない。期待値を最初に得た経路は記録から読めなかった【未確認】。

## 数値例 1: 1 バイトを変える

`Feedthrough.fmu`（文字列、15 バイト）の SHA-256 は 70ea46e5…。最後の `u` を `t` にする（0x75 と 0x74、1 ビットの差）と d172b6fe… で、256 ビットのうち 139 が変わる。1 ビットずつ反転した 120 通りでも、変わるのは 108〜148、平均 127.5 で、半分に近い。入力が近くても、ハッシュは近くならない。`printf 'Feedthrough.fmu' | sha256sum` も同じ値で、`echo` は改行を足すので変わる。

## 数値例 2: 中身が同じでも、入れ物が違えば別のハッシュ

1 つのファイル（`modelDescription.xml`、非圧縮）だけの ZIP を、更新時刻 00:00:00 と 00:00:02 の 2 通りで作る。178 バイトのうち違うのは 2 か所（時刻の欄）。中身の SHA-256（4aa03ad9…）は同じで、ZIP の SHA-256 は 96d6a784… と 6be6fe07… になる。ZIP は各エントリに更新時刻を持つ [273]。

`build_ssp.py` は `ZipFile.write` で元ファイルの更新時刻を ZIP に入れる（`build_ssp.py:98`）。小さなファイルで試すと、時刻が同じならバイトも同じで、変えれば変わった（手元で実行）。照合するのは ZIP 全体か、中の各ファイルかを決める。

## 構成図

```mermaid
flowchart LR
  Maker["配る側: FMU の ZIP"] -->|"バイト列"| Recv["受け取る側"]
  Maker -->|"SHA-256 を別の経路で"| Exp["期待値"]
  Recv -->|"hashlib で計算"| Got["計算値"]
  Exp --> Cmp{"一致"}
  Got --> Cmp
  Cmp -->|"する"| Same["同じバイト列。作者と安全は言えない"]
  Cmp -->|"しない"| Stop["使わない"]
```

期待値が ZIP と同じ経路で届くなら、確かめられるのは転送の破損までである。

## このリポジトリの固定

| 対象 | 固定するもの | 確かめる手段 |
| --- | --- | --- |
| 参照 FMU・SSP の ZIP | SHA-256 3 つ | 取得のたびに `hashlib` |
| mise の道具 | 配布物の SHA-256 56 件（8 道具） | `mise install --locked` |
| CI の deb・Rumoca | SHA-256 | `sha256sum -c` |
| OpenModelica の apt 鍵 | 主鍵の指紋 2 本 | `gpg --show-keys` と比較 |
| GitHub Actions | 主版のタグ | GitHub が実行ごとに解決 |
| 転送 manifest | 追跡ファイルの SHA-256 | `handoff.py verify` |

mise の Rust は `stable` で、チェックサムが無い。指紋 5DE86CC0… と D229AF1C… は OpenModelica の告知と同じである [275]。Actions は完全なコミット SHA での固定が無く、GitHub の文書はその固定を勧める [274]。

manifest は、`build` が追跡ファイルの SHA-256 を `handoff/manifest.json` に書き、`verify` が今のファイルと照合して、違う path を出す。変更は分かるが作者は言えない。

## 実行

```bash
python3 src/Python/figures/fig_sha256_example.py
python3 -c "import hashlib; print(hashlib.sha256(b'Feedthrough.fmu').hexdigest())"
python3 scripts/handoff.py verify
```

1 本目は図と CSV を作る。参照 FMU の取得（`scripts/fetch_reference_fmu.py`）は手元で動かさない。

## 期待結果と図の読み方

![1 バイトを変えたときの SHA-256 の差と、同じ中身の 2 つの ZIP のハッシュ](../../data/sha256-example/sha256_example.svg)

左は 256 ビットの格子で、塗ったマスが変わったビット。右は、中身のハッシュが同じで ZIP のハッシュが違う 2 つ。

| 内容 | 区分 | 根拠 |
| --- | --- | --- |
| 数値例 1・2、図、固定の数 | 実行した（手元、標準ライブラリ） | 図のモジュール（S089） |
| 参照 FMU・SSP の取得と照合 | CI で実行（既存の記録） | run 46887221268 の `fmi` ジョブ |
| GitHub の digest との一致 | 読んだ（API のメタデータ） | 2026-12-03 |
| 署名の検証、発行元の確認 | 未実行 | このリポジトリは行っていない |

## よくある誤りと切り分け

- `SHA-256 mismatch`: 取得の途切れ、版の違い、上流の差し替え。取り直しても違えば使わない（壊れたキャッシュは取り直す。`tests/test_tooling.py`）。
- 同じ中身で `.ssp` のハッシュが違う: ZIP の更新時刻。確認: `python3 -m zipfile -l two.ssp`。
- ハッシュが合うのに実行できない: 同一性しか見ていない。`binaries/` の OS と CPU、依存ライブラリを確かめる（[20](20-fmi.md)）。

## 演習

[演習 35](../exercises/35-fmu-distribution.md) の 5 問と発展 1 問。

図解は [ch35-sha256-pins.html](../figures/explainers/ch35-sha256-pins.html)。ノートは `src/marimo/ch35_sha256_example.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- 一致は「同じバイト列」を言う。作者・安全・期待値の正しさは別。
- ZIP の作り直しでハッシュは変わる。何を照合するかを決める。
- このリポジトリの固定は、ハッシュ・指紋・タグで強さが違う。署名の検証は未実行。

次は [36 統合](36-integrated-hvac.md)。

## 制約と出典

- 確認日: 2026-12-03 UTC。【未確認】: FIPS 180-4 は要旨のみ。Reference FMUs の署名の有無。法的な可否は扱わない。
- [270] <https://csrc.nist.gov/pubs/fips/180-4/upd1/final>
- [271] <https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/2_3_fmu_distribution.adoc>
- [272] <https://api.github.com/repos/modelica/Reference-FMUs/releases/tags/v0.0.42>
- [273] <https://docs.python.org/3/library/zipfile.html>
- [274] <https://docs.github.com/en/actions/reference/security/secure-use>
- [275] <https://openmodelica.org/news/january-27-2026-new-gpg-key/>

[//]: # (chapter-type: v2)
