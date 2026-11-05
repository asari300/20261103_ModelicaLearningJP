# ModelicaLearningJP

建築設備・熱流体・冷凍空調を主軸に、ModelicaからFMI/SSP、Python/Rust、連成計算と制御まで学ぶ日本語教材。**新規再作成であり、過去のファイル・コミットを復元したものではない。** 論理名はModelicaLearningJP、GitHub名は `20261103_ModelicaLearningJP`。

> 作成・検証中。36章の初版とスライドは存在するが、未実装・未検証テーマが残る。合否と残作業は [STATUS](reports/STATUS.md) を参照。Modelica/CFDの実行結果をPythonやモックの成功で代用しない。

## 直接読む

- [日本語36章の目次](docs/index.md)
- [HTMLスライド入口](slides/index.html)
- [ライブラリ比較表](catalog/libraries.md) / [機械可読カタログ](catalog/libraries.json) / [互換性の注意](catalog/compatibility.md)
- [用語集](docs/glossary.md) / [一次情報](docs/references.md)
- [引き継ぎ](HANDOFF.md) / [Hostinger VM移行](docs/setup/hostinger.md) / [貢献方法](CONTRIBUTING.md)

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
python3 examples/python/basics.py
python3 -m http.server 8000 --bind 127.0.0.1
```

`http://127.0.0.1:8000/slides/index.html` を開く。遠隔VMにはSSHトンネルで接続する。[移行手順](docs/setup/hostinger.md)を参照。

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

Linuxディストリビューションによってはvenv/ensurepipが別パッケージ。導入権限がない場合は [実行記録](reports/integration-validation.md) の代替手順と、VM管理者が用意するPython環境を検討する。システムPythonへ無条件にpip導入しない。

## 検証の入口

```sh
python3 -m unittest discover -s tests -v
cargo test --manifest-path examples/rust/Cargo.toml
```

任意FMUがない場合は実FMUテストがskipになる。開発中は未完成テストが失敗する場合もあり、skipや失敗を合格に含めない。FMPy環境は [requirements-fmi.txt](requirements-fmi.txt)、基礎・UI・連成の実行履歴は [基礎記録](reports/core-validation.md) と [連成記録](reports/integration-validation.md) を参照。

## 安全・配布条件

実設備への書込みは禁止。通信例はモック/ループバックが対象で、安全認証された制御器ではない。FMUはネイティブコードを実行し得るため、出所・ハッシュ・OS/ABIを確認し隔離した環境で扱う。公開資料や特許公報を読めることは実施許諾ではない。リポジトリ全体の配布ライセンスは所有者未決定であり、勝手にLICENSEを設定していない。
