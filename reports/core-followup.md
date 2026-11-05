# 基礎教材フォローアップ

確認日時: 2026-11-05 10:36 UTC。作業範囲: 01〜10章、同演習、基礎Modelica/Python、基礎テスト。Git操作なし。

## 変更
- 01〜10章に章固有の実例、実行と結果の解釈、言語/接続/DAE/置換/標準部品/流体/建物の詳細を追加。既存の各9個の `##` 節を維持。図の説明、版・確認日・一次資料、演習リンクを保持。演習01〜10に追加問題、ヒント、解答と評価基準を追加。
- `examples/modelica/ModelicaLearningJP/package.mo` にMSL 4.0.0の電気・並進・熱部品を使う3例を追加。既存の式モデルと同条件の比較を意図。`package.order` と `check.mos` を追加し、8モデルのcheckModel/simulateと診断を列挙。これは自動合否判定スクリプトではない。
- `examples/python/basics.py` にばねと熱の積分エネルギー収支残差を追加。`tests/test_basics.py` に収束と収支のテストを追加。追加前にImportErrorによるREDを確認、実装後の最初の許容値0.02 Jはdt=0.01で0.0464 Jのため失敗し、比較する細かい刻みを0.002 sに変更してGREEN。熱の収支は同一離散式を使うため独立検証ではない。

## 実行・静的確認
- `python3 --version`: Python 3.12.3。`command -v omc`: 見つからず。
- `python3 -m unittest tests.test_basics -v`: 3件合格。
- `python3 examples/python/basics.py --output /tmp/modelicalearningjp-core-followup`: 251行、RC最大差0.00370976 V。出力先の同名ファイルを上書きする。
- Pythonのばね/熱の解析解差: 0.007423386 m / 0.0000367883 K。20秒間の収支残差 dt=0.002: 0.00876171 J / 2.55648e-9 J。
- 静的検査: 8モデルとpackage.orderの順序一致、各モデルのcheck/simulate列挙、01〜10章の各9節・ローカルMarkdownリンク、10演習のヒント/解答/評価基準を確認。これはModelica構文・物理検証ではない。
- 仕様3.6 Stream Connectors、クラス宣言、MSL 4.0.0 Translational Components/Fluid Guide、OpenModelica Scripting APIの一次ページはHTTP 200を確認。
- `python3 -m unittest discover -s tests -v`: 実行時35件、2 errors、1 skipped。他エージェントが作業中の `examples/controls/learning.py` がまだ存在せず `test_controls_learning` の2件がFileNotFoundError。FMI実FMUテストは環境変数未設定でskip。並行作業の途中結果であり統合担当による再実行が必要。

## 残り・注意
- **OpenModelica未導入につきModelicaの構文・checkModel・simulate・MSL版・3部品版と解析解の比較はいずれも未実施。** `omc examples/modelica/ModelicaLearningJP/check.mos` をリポジトリ直下で実行し、各診断・結果を個別に判定し、比較を実施すること。生成物が作業ディレクトリに出る。
- 章内に文法を示す独立コード片も未実行。Fluidの流向反転は予測のみ、実行結果ではない。
- 共通UI/生成器と生成済みスライドは担当外で未編集。親担当は章変更後に既存の生成手順でスライドを再生成し、8枚以上とブラウザ表示を検証すること。
