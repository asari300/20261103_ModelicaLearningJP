# ModelicaLearningJP 引き継ぎ

## 目的と現在地
日本語でModelicaを基礎から建築設備・熱流体・FMI・実設備制御まで学ぶ36章教材を新規再作成する。過去成果物の復元ではない。現在は初期調査・書込み権限確認済み、実装開始段階。

## 作業場所と保存
唯一の作業基準: `/opt/data/monorepo/Chaos/ModelicaLearningJP`。
実装はこの配下 `.git-worktree/rebuild-terra/` を予定。旧パスは使用しない。
remote予定: `git@github.com:asari300/20261103_ModelicaLearningJP.git`。
2026-11-05 UTCに GitHub API / git ls-remote / SSH認証を実行。対象は非公開の空リポジトリ。既存コミットはなく、初期コミットはこれから作成する。過去識別子 `6d6492d` は未確認・未使用。
Git基準IDと最終IDは実装後に記録する。現段階は未コミットの初期記録のみ。

## 構成と実装条件
ユーザーはTerraサブエージェントを許可。事前確認実績: `gpt-6.1-terra`、provider `openai-codex`。Effortは未確認で、Medium確認済みとは扱わない。
コア閲覧・生成環境と任意シミュレータを分ける。全章Markdownと共通CSS/JSによるHTML、コード、演習、機械可読カタログ、再現スクリプト、検証報告を作成する。

## 実行済み
- 新パスおよび祖先に適用AGENTS.mdなし。親Git管理なし。新パスは未存在から作成。
- write_file による `reports/write-permission-check.txt` 保存が verified:true。
- Linux x86_64、Python 3.12.3、Cargo/Rust 1.99.1 を検出。
- SSHはGitHubアカウント認証成功。pushは未実施。

## 未実施・制約
OpenModelica / OpenFOAM は未導入。全教材、モデル検査、スライド表示、FMI/SSP、プロトコル通信、manifest/patchは未完了。実設備への書込みは禁止。
共有チャットURLは抽出バックエンド非対応で本文未取得。ブラウザ等で再調査が必要。
GitHub送信前にremoteとSSHを再確認し、専用ブランチのみpush、remote SHAを照合する。force push、既存削除、公開設定変更は禁止。

## 次の作業
1. 初期保存コミットとリポジトリ内worktree作成。
2. 共通UI見本と基礎例をテスト先行で作成。
3. 36章、8枚以上/章のHTML、演習、公式情報調査とカタログ、応用実装を完成。
4. 実行済み/失敗/静的のみ/依存不足を区別して検証、manifest/patchとVM移行手順を整える。

## 再開プロンプト
このHANDOFFとreports/STATUS.md、reports/REQUIREMENTS.mdを読み、既存変更を保持して作業を続ける。実装はTerra。唯一の作業基準は `/opt/data/monorepo/Chaos/ModelicaLearningJP`。計画だけで終了しない。実施していない検証を成功と書かない。
