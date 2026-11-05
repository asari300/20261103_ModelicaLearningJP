# 基礎教材・スライドの検証記録

- 記録: 2026-11-05 09:22 UTC、Linux、Python 3.12.3、markdown-it-py 3.0.0。実行モデル `gpt-6.1-terra`、effort は実値未確認。
- 公式一次資料は `reports/sources-core.json`。3ページをHTTP 200で本文取得。仕様の索引に加え、class-predefined-types-and-declarations、connectors-and-connections、equations、inheritance-modification-and-redeclaration、stream-connectors の各HTMLもHTTP 200で取得し関連語を確認した。引用ヘルパーはSSH側に存在せず、担当専用台帳は手動作成した。
- 先行サンプル: 01・02のみの段階で `python3 scripts/build_slides.py` → 2章18枚。`python3 -m unittest discover -s tests -p 'test_slides.py' -v` → 1件成功。これは自動検証であってブラウザ目視ではない。その後全章へ展開した。
- TDD: 未実装状態の `test_basics.py` と `test_slides.py` はファイル不在でRED、実装後GREEN。さらに非番号付きMarkdown発見テストと導入文保持テストはいずれも期待通り失敗後に修正してGREEN。ばね・熱比較のテストは未実装ImportError、最初の刻み0.01秒では誤差0.03856で失敗、0.002秒でGREEN。すべての関数・ブラウザ挙動を網羅したテストではない。
- `python3 scripts/build_slides.py` → 36章350枚。01〜10は各9枚。ほかの担当による章を含むため、他担当の最終編集後に再生成が必要。
- `python3 -m unittest discover -s tests -v` → 11件、成功10件、FMU参照ファイル未指定でskip 1件。実行時点の共有worktreeに存在したテストのみ。
- `python3 examples/python/basics.py` → 251行、RC最大誤差0.00370976 V、`data/basics/basics.csv` と `basics.svg`。同じ方程式の独立実装の比較でありModelica実行ではない。
- `python3 -c 'from examples.python.basics import compare_spring_and_heat; print(compare_spring_and_heat())'` → ばね最大変位誤差0.007423386349430738 m、熱の最大温度誤差3.6788252884889516e-05 K。陽Euler刻み0.002 s、ばね20 s、熱600 s。
- HTMLの `href` / `src` ローカルパス存在チェック: 37 HTML、欠落0件。fragmentの正しさやJSの動作は対象外。
- `command -v omc` は空。Modelicaの5モデルはソースを静的に記述しただけで、構文検査・翻訳・実行は未実施。MSL 4.0.0や処理系との互換性も未確認。
- ブラウザ自動/目視: 未実施。localhostはブラウザツールのprivate-address制限、file URLはデスクトップ環境とChromium不足で起動不可。Mermaidの4種、コピー通知/代替、keyboard、hash、印刷/mobile/focusは実装のみで実ブラウザ未検証。
- `slides/assets/mermaid.min.js`: Mermaid 10.9.3、jsDelivrから固定取得、同梱 `MERMAID-LICENSE.txt`。描画はローカル資産、表示検証未実施。Markdown依存は `scripts/requirements-slides.txt` に固定。オフラインで生成するには事前に依存を導入する必要がある。
- 次: 全担当章の編集完了後に再生成、ブラウザでdesktop/mobile・4種類の図・deep link・copy失敗・印刷を確認、OpenModelica/MSLの隔離環境で5モデルの検査とシミュレーションを実施する。
