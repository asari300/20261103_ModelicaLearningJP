# ModelicaLearningJP

建築設備・熱流体・冷凍空調を主軸に、ModelicaからFMI/SSP、Python/Rust、連成計算と制御まで学ぶ日本語教材。**新規再作成であり、過去のファイル・コミットを復元したものではない。** 論理名はModelicaLearningJP、GitHub名は `20261103_ModelicaLearningJP`。

> 日本語36章・生成済みHTML・演習・実装例を直接閲覧できます。ローカルで検証した範囲と、依存不足・未実装の範囲は [STATUS](doc/reports/STATUS.md) / [検証報告](doc/reports/validation.md) に分けて記載しています。**実設備に接続できる完成システムではありません。** Modelica/CFDの実行結果をPythonやモックの成功で代用しません。

## 直接読む

- [日本語36章の目次](book/index.md)
- [HTMLスライド入口](slides/index.html)
- [ライブラリ比較表](catalog/libraries.md) / [機械可読カタログ](catalog/libraries.json) / [互換性の注意](catalog/compatibility.md)
- [用語集](book/glossary.md) / [一次情報](book/references.md)
- [引き継ぎ](HANDOFF.md) / [Hostinger VM移行](doc/setup/hostinger.md) / [貢献方法](CONTRIBUTING.md)

GitHubのファイル画面でMarkdownとコードを直接閲覧できる。HTMLはダウンロードしたファイルをブラウザで開くか、下記のローカルサーバで表示する。GitHubの通常のHTMLファイル画面はスライド実行環境ではない。ZIPは必須ではない。

## 現在の作業場所

```text
/opt/data/monorepo/Chaos/ModelicaLearningJP
└── .git-worktree/rebuild-terra/  # 開発ブランチ rebuild/terra の作業内容
```

この環境では以下のコマンドを実装worktreeで実行する。別VMに `rebuild/terra` を通常cloneした場合はclone先の直下を使う。特定のVMユーザー名や旧パスは仮定しない。

## 最小の実行と閲覧

```sh
cd /opt/data/monorepo/Chaos/ModelicaLearningJP/.git-worktree/rebuild-terra
python3 src/Python/examples/basics.py
python3 -m http.server 8000 --bind 127.0.0.1
```

`http://127.0.0.1:8000/slides/index.html` を開く。遠隔VMにはSSHトンネルで接続する。[移行手順](doc/setup/hostinger.md)を参照。

`basics.py` はPython標準ライブラリだけでRC回路のEuler解と解析解を比較し、`data/basics/basics.csv` と `basics.svg` を生成する。これはModelicaシミュレータの実行ではない。初期設定では最大電圧誤差約0.00371 Vとなる。

### HTMLの利用範囲

生成済みHTML、CSS、JS、Mermaidはローカルファイルを使用する。本文・ページ移動・図はネット接続を必要としない。`file://` のクリップボードAPIはブラウザの許可に依存するため、コピー不可時は表示される選択範囲をCtrl+C/⌘Cでコピーする。HTTP配信ではlocalhostなどのセキュアコンテキストを推奨する。印刷はブラウザの印刷機能で全ページを対象にする。

## 再生成

Pythonの仮想環境を使い、スライド依存は固定ファイルから導入する。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r scripts/requirements-slides.txt
python3 scripts/build_slides.py
python3 scripts/build_catalog.py build
```

Linuxディストリビューションによってはvenv/ensurepipが別パッケージ。導入権限がない場合は [実行記録](doc/reports/integration-validation.md) の代替手順と、VM管理者が用意するPython環境を検討する。システムPythonへ無条件にpip導入しない。

## 検証の入口

```sh
sh scripts/setup.sh
PYTHON=.venv/bin/python sh scripts/validate_all.sh
python3 scripts/validate_repository.py
cargo test --manifest-path src/Rust/fmi-feedthrough/Cargo.toml --locked
```

コアと任意FMI/SSP/browserを分離し、要求したテストがskipになった場合は成功と扱わない。素の `unittest discover` は任意テストも列挙するため、依存がないとskipを含む。以下はFMPy固定依存を導入した仮想環境で、信頼済み公式FMUを取得して実行する任意手順。

```sh
.venv/bin/python -m pip install -r requirements-fmi.txt
python3 scripts/fetch_reference_fmu.py
REFERENCE_FMU="$PWD/data/cache/fmi-ssp/Feedthrough.fmu" .venv/bin/python scripts/validate_all.py --fmi --ssp
.venv/bin/python src/Python/ssp/build_ssp.py data/cache/fmi-ssp/two-feedthrough.ssp
.venv/bin/python src/Python/ssp/build_ssp.py --validate --xsd data/cache/fmi-ssp/two-feedthrough.ssp
REFERENCE_FMU_DIR="$PWD/data/cache/fmi-ssp/feedthrough" cargo test --manifest-path src/Rust/fmi-feedthrough/Cargo.toml --locked -- --include-ignored
```

C製熱FMU（FMI group）は `cc` で生成し、BACnet/KNX loopbackは別venvで実行する。

```sh
.venv/bin/python src/C/thermal-fmu/build.py
.venv/bin/python src/Python/controls/thermal_closed_loop.py data/cache/thermal-native/ThermalNative.fmu data/thermal-native
uv venv .venv-protocols && uv pip install --python .venv-protocols/bin/python -r scripts/requirements-slides.txt -r src/Python/controls/requirements-protocols.txt
.venv-protocols/bin/python scripts/validate_all.py --protocols
```

SSPの成功は構造/XSD検証であり、対応実行器によるシステムシミュレーションではない。OpenModelicaでの設備FMU生成は未実行。[検証報告](doc/reports/validation.md)で実行コマンド・日時・版・制約を確認する。

## 総合演習・移行

```sh
python3 src/Python/examples/hvac_capstone.py data/hvac
python3 src/Python/examples/parameter_sweep.py data/hvac/sweep.csv
python3 scripts/handoff.py verify
```

総合例は合成外気・負荷と1R1C室、固定COPのヒートポンプ近似で制御を比較し、CSV/SVGを出す。[36章](book/chapters/36-integrated-hvac.md)に変数・単位・評価基準・限界を記載。実機性能マップや冷媒サイクルの計算ではない。

[全ファイル案内](FILES.md)からコード・XML・データ・移行ファイルへ直接たどれる。manifestは編集後に古くなるため、再生成・復元方法は [HANDOFF](HANDOFF.md) に従う。

## 安全・配布条件

実設備への書込みは禁止。通信例はモック/ループバックが対象で、安全認証された制御器ではない。FMUはネイティブコードを実行し得るため、出所・ハッシュ・OS/ABIを確認し隔離した環境で扱う。公開資料や特許公報を読めることは実施許諾ではない。リポジトリ全体の配布ライセンスは所有者未決定であり、勝手にLICENSEを設定していない。
