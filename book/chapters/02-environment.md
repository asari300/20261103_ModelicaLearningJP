# 実行環境を整える

## 目標と前提
30分。Linuxの端末で現在地と利用可能なツールを確認し、PythonとModelicaの検証範囲を分けます。第01章の実行例を前提とします。

## 環境の構成
Pythonは数値比較、OpenModelicaはModelicaの翻訳・実行に使います。Rustや特定ライブラリは後続章の任意依存です。

```mermaid
sequenceDiagram
  participant U as 学習者
  participant P as Python
  participant O as OpenModelica
  U->>P: 解析解とEuler法を比較
  U->>O: モデルを翻訳・実行
  O-->>U: 結果または診断
```

Pythonの成功はModelicaコンパイルの成功を意味しません。

## 実行前の確認
リポジトリ直下で `python3 --version`、`command -v omc` を実行します。後者が何も表示しなければ、このシェルでは見つかっていません。サーバー提供環境でもOS権限や導入状態を推測しません。

## Pythonの最小例
`python3 src/Python/examples/basics.py` でCSVとSVGを作ります。詳細な実装は[basics.py](../../src/Python/examples/basics.py)を参照してください。Python本体は標準ライブラリだけを使います。

## Modelicaツール
OpenModelicaがある環境ではOMEditで[package.mo](../../src/Modelica/ModelicaLearningJP/package.mo)を開き、目的のモデルを選びます。OMEditの操作は公式ガイド[3]を参照してください。

## スライドの再生成
`mise run setup`（または `sh scripts/setup.sh`。`.venv` に固定依存を入れる）を実行したあと、`.venv/bin/python scripts/build_slides.py` を実行します。`python3 -m http.server 8000` で `http://localhost:8000/slides/` を開きます。file://ではブラウザのClipboard制約が異なるため、失敗時は選択してコピーします。

## よくあるエラー
`No module named markdown_it` はHTML生成依存の不足です。`mise run setup` で `.venv` に固定依存を導入します。`omc: command not found` の場合、Modelicaは未実行として扱います。

## 演習と解答
[演習02](../exercises/02.md)。`command -v omc` が空のとき、Python成功だけで何を結論できるか考えます。答えはPython例だけの成功です。

## 制約と出典
確認日 2026-11-05 UTC。検証環境のPythonは3.12.3、OpenModelicaは未導入でした。2026-11-08 からはCI（GitHub Actions、Python 3.12、OpenModelica 1.27.2）でも実行しています。別環境の動作を保証しません。一次資料: [3] [OMEdit User’s Guide](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/omedit.html)。

### 検証の順序と診断
直下で `python3 -m unittest tests.test_basics -v` を実行し、`OK` を確認します。テストは一時ディレクトリに出力し、標準ライブラリだけを使います。次に `command -v omc` がパスを表示する環境だけで `omc src/Modelica/ModelicaLearningJP/check.mos` を使います。スクリプトはカレントディレクトリに生成物を作るため、重要な同名ファイルを置かないでください。各 `checkModel` の診断、`simulate` の結果ファイル名と `getErrorString()` を個別に読みます。終了コードだけでは各モデルの成功を保証しません。[実行スクリプト](../../src/Modelica/ModelicaLearningJP/check.mos)と同じ8モデルを、CIが `src/Modelica/verify.mos` でOpenModelica 1.27.2・MSL 4.0.0 を読み込んで検査・実行しています（S012）。手元の環境では使う版を確かめてください。OMC API一次資料: [OpenModelica Scripting API](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/scripting_api.html)（ページ取得 2026-11-05 UTC、版固定なし）。
