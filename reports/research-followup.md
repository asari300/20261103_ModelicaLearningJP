# ライブラリ調査の追補・検証記録

実施：2026-11-05 UTC。ランタイム表示 `gpt-6.1-terra`、effort は未確認。対象はこの worktree の catalog、担当章 11–19・27・34–36、対応演習、外部例。以前の `research-validation.md` は中断時の記録で、カタログ件数とテスト結果についてはこの追補を優先する。

## 結果

- 公式 README 本文を検証し PowerSystems、VirtualFCS、AircraftDynamics、VDCWorkbench、ModelicaGym を追加。加えて CEA HTSE を追加し、既存9件と合わせ15件。ModelicaGym は Python の周辺ツールと明示、FMI は CS の README 記載だけで版や書出し可否は null。未確認の版・依存・互換性などは null。VDCWorkbench は CC BY-NC-ND とその制約を表示。比較表と互換表は `scripts/build_catalog.py build` により生成。
- 13章にそれぞれ固有の説明、モデル境界、事例・比較を追加し、13の演習ファイルに具体的な追加問題・ヒント・解答を追加。SimpleHouse の公式クラスを確認し `examples/modelica-external/buildings-simplehouse.mos` と実行説明を追加。
- 第34章に EXEDY 2016（論文 PDF 本文を確認、Modelica と FMIE）、Toyota IT Center 2016（論文集記載）、Hitachi ら 2016（論文集記載）、DLR 2025、公的 Spawn を追加。研究発表と量産採用を区別。CN113591280A は二次ミラー上の公開番号であり、官庁公報と権利状態は未確認。
- 第35章に実在する Reference FMUs 公式配布経路を追加。手書きの試験 FMU と Modelica 由来を区別。第19章には Modelon による JModelica の公開コンパイラ等の提供終了と、2020 年 7 月の Impact 公開を供給元資料に基づき追記。
- 既存引用 ID 1–22 を維持し、担当台帳 `reports/sources-research.json` に 23–34 を追加。公式本文・応答の保存は `reports/research-evidence/followup-*`、EXEDY は同ディレクトリの既存 PDF。台帳付属ツールはリモート実行環境に存在しないため、既存 JSON へ重複確認のうえ追記し、別途引用 ID/URL 照合を行った。

## 実行と限界

- 変更前 `python3 -m unittest discover -s tests -p test_catalog.py -v`：4件中1失敗（5 ID 不足）。変更後：4件成功。これは ID・必須キー・検索・生成結果の検査であり、実モデル互換性や引用内容の全自動検証ではない。
- `python3 scripts/build_catalog.py build --check` 成功。`search VDCWorkbench` の結果 ID を確認。章の番号と台帳 URL、相対リンクをスクリプトで照合。
- 追加演習の熱時定数、熱量、COP、混合濃度、指数解は Python で計算確認。
- `omc`、`rumoca` は PATH 上になく、外部ライブラリも未導入。SimpleHouse のロード・翻訳・積分、Rumoca、BOPTEST、EnergyPlus、FMU 配布物の今回の実行は未実施。モデル名を公式ソースで静的確認しただけである。商用ツールも未実行。
- FOSSEE flowsheet / textbook の公式個別サイトは再取得を試みたがタイムアウト。検索結果だけを本文確認済みと扱わず、教材の個別名称・ライセンスと公式 flowsheet 再現は残課題。IDE の完全な年表・各製品の現行互換性、国内特許原公報および国外原公報・法的状態も未確認。カタログは網羅一覧ではない。
- `reports/apply-*-followup.py` は今回使った一時的な適用記録であり、章・演習への適用は非冪等のため再実行しないこと。共有 README/HANDOFF/STATUS/FILES/UI とスライドは編集していない。本文追補後のスライド再生成・実ブラウザ検査は統合担当が必要に応じて実施する。
