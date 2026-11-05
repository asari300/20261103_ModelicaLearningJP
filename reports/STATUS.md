# STATUS — 再開・補完中

## 検証チェックポイント（2026-11-05 23:00 UTC）

36章379スライド生成、静的リンク/構造検査0 errors。親の実行でPython core44/FMI2/SSP2、Rust実FMU込み6テストが合格し、SSP2.0 XSDも合格。総合演習の288行CSV/SVGとパラメータ掃引を生成した。
ブラウザは全36章36図の画面/印刷寸法を通過したが、4種図の遷移テストに1回の寸法0競合があり、連続実行を含む修正・再検証中。新しい実FMU結合テストがcoreへ混入する分類も修正中で、新環境core合格はまだ最終確定しない。
OpenFOAM固有field接続、設備FMU閉ループ、KNX/BACnet通信などは未実装・未検証として残る。新規JSON adapter/codec/mock・公式Feedthrough結合の成功と区別する。詳細は [受入対応](acceptance-fixes.md)。


## 再開時点（2026-11-05 22:53 UTC）

API利用上限HTTP429で中断した部分変更を保全して再開。親が `python3 scripts/validate_all.py` を再実行し **CORE 33合格・1失敗・0skip**（総合演習hvac_capstone.py未実装）を確認。リンク検査8件は実在directoryリンクにindex.htmlを要求する検査器の問題で修正中。
Terra3担当でUI/検査器、総合演習/新環境再現、受入指摘のRust/SSP/adapterを補完している。独立受入レビューは [acceptance-review.md](acceptance-review.md) に保存済みだが、記載は前回スナップショットであり、FILES作成済み等の後続変更は別途再検証する。
保存済みGitHub基準は `cf8fb15483c4c516fcb40af90c6142b6fd409aa4`。現在の未コミット状態を完成とは扱わない。


## 最新チェックポイント（2026-11-05 10:34 UTC）

Rustの公式実FMU実行、FMPyの公式実FMU実行、SSP2.0 XSDと参照検査を親が再実行し合格。カタログ15件、全36章364スライドへ再生成し静的検査0 errors。通常Python24件は23合格+1skip（実FMU別途合格）、Rust4合格+1ignored（実FMU別途合格）。
ただし**ページ移動後のMermaidが16×16に潰れる不具合を親のスクリーンショット確認で発見**。既存ブラウザ4テスト合格だけでは完成ではない。詳細は[統合検証](validation.md)。
次のTerra3担当は制御/CFD、セットアップ/引継ぎscript、基礎本文補完。UI追加修正は次の優先作業。今回は教材/コード初版もGitHubへチェックポイント保存する。以下の表は前回再開時点の履歴であり、最新の検証はこの節とvalidationを優先。


更新: 2026-11-05 10:23 UTC以降。新規再作成。過去成果物の実績は継承しない。
実装worktree: `/opt/data/monorepo/Chaos/ModelicaLearningJP/.git-worktree/rebuild-terra`、branch `rebuild/terra`。
初期コミット: `20e46c5efc009afc73c170e91b1f4cbc459ef5ff`。
チェックポイント `f6e20ac6638003f4167d88f941a9d0be4c7e476f` を `origin/rebuild/terra` へpush済み。remote SHA一致を `git ls-remote` で確認した。
ユーザー要望により、完成まで待たず区切りごとにチェックポイントをcommit/pushする。未検証・失敗・実装中をこのファイルで明示する。未追跡の教材・コードはまだこのチェックポイントに含まれない。

## 再開理由と現在の検収

前回の補完3担当はHTTP 429で中断した。部分ファイルは保持されている。2026-11-05 10:23 UTCに親が再実行したテストは20件中、失敗1・エラー1・skip1。カタログ分野拡充のテストが失敗、SSP builder不存在がエラー、参照FMU環境変数未指定によるskip。成功だけを選んで完成とは扱わない。

Terra3担当に、(1)Rust FMI/SSP、(2)調査/カタログ/応用本文、(3)共通UI/全体検証/移行スクリプトを再委任中。実行モデルgpt-6.1-terra、Effort実値は未確認。

|対象|実装状況|確認済み・未確認|残作業|
|---|---|---|---|
|作業先|新パス統一・書込み成功|write_file verified:true、祖先AGENTSなし|旧パスを使わない|
|36章・演習|全章初版あり|一部が薄い定型文で品質未達|具体例と解答の補完・レビュー|
|HTML|共通UI、生成済36章|初回350枚。再編集後は再生成が必要|全章再生成/確認|
|UI|Playwright headless起動成功|mobile一覧がbuttonを覆い閉じられない、aria-current欠落を親が再現|回帰テスト付き修正を委任|
|Mermaid/印刷等|ローカルMermaid10.9.3|単一図描画成功のみ、全章未検収|全図/コピー/keyboard/print/mobile|
|Modelica|RC/ばね/熱/室温/Fluidの5モデル|静的記述。OM未導入で検査/シミュレーション未実施|MSL4.0.0対応確認|
|Python基礎|RC/ばね/熱の解析解比較|親のunittest再実行合格|Modelica実行とは区別|
|FMPy|公式Feedthrough実行例あり|子の実行記録あり。再開時は参照未指定skip|project cacheから親が再実行|
|Rust|数値例と中断中FFI追加|旧数値2テスト合格、FFI未検収|実FMU lifecycle/解放/失敗確認|
|SSP|先行テストのみ|builder不存在で失敗|SSD/SSV/SSM/zip/構造検証|
|制御|PID/1-step MPC/状態機械/安全モック|再開時の5テスト合格|章28〜33補完、統合/FMUs、通信mapping|
|CFD|2集中容量のファイル交換代用例|保存則・刻み依存テスト合格|OpenFOAMケース/adapter未実装。CFD成功ではない|
|カタログ|9件初版と検索/比較表|拡充分野テスト失敗|分野候補、国内外一次資料、互換性根拠|
|文書|README/docs目次/Hostinger/貢献/第三者条件あり|ファイル実保存|FILES/validation/manifest/patch|
|GitHub|remote/SSH再確認済み|初回チェックポイントpush・remoteSHA一致|教材/コードの次の区切りを順次push|

## 優先順位

1. 失敗テストの原因である未実装を完成させる（テストを消して成功にしない）。
2. UIと本文の品質を補完、制御/CFD章を仕上げる。
3. 全体再検証、出典/notice/ファイル索引/引継ぎ整合性を確認。
4. チェックポイントcommit、manifest/patch、SSH再確認とpush。

[要求](REQUIREMENTS.md) / [再開手順](../HANDOFF.md) / [学習目次](../docs/index.md)
