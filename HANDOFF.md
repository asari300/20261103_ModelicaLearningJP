# ModelicaLearningJP 引き継ぎ

## 1. 目的と現在地
建築設備・熱流体・冷凍空調を軸にModelica/FMI/制御を日本語で学ぶ新規教材。36章、384枚HTML、演習、実装例、15件カタログ、検証・移行スクリプトを保存。過去成果物復元ではなく、旧識別子 `6d6492d` は未確認・未使用。**要求全体は未完了**で、実設備対応を保証しない。最新状態は [STATUS](doc/reports/STATUS.md)、実行結果は [validation](doc/reports/validation.md)。

## 2. 採用構成・版
章別Markdown→markdown-it-py3.0.0/mdurl0.1.2→共通CSS/JSのHTML。Mermaid10.9.3をローカル同梱しオフライン閲覧可能。コアはPython標準ライブラリ＋固定生成依存、任意FMIはFMPy0.3.26、Rust1.99.1/Cargo1.99.1。Python3.12.3/Linux x86_64。Playwright1.56.0/Chromium141.0.7390.37で自動検証。
実装担当はユーザー許可のgpt-6.1-terra/openai-codex。Effort実値は未確認。OpenModelica/OpenFOAM/Rumocaは未導入。

## 3. ディレクトリ・ブランチ・コミット

- 基準: `/opt/data/monorepo/Chaos/ModelicaLearningJP`
- 実装worktree: `/opt/data/monorepo/Chaos/ModelicaLearningJP/.git-worktree/rebuild-terra`
- branch: `rebuild/terra`
- origin: `git@github.com:asari300/20261103_ModelicaLearningJP.git`
- 初期保存: `20e46c5efc009afc73c170e91b1f4cbc459ef5ff`
- この文書更新前にpush・remote SHAを照合した実在checkpoint: `ab3564927f4ba63d4552d24037725692d137ce7d`
- 2026-11-08: ユーザー指示で同じ成果を `origin/main` へも送信（既存remote mainなし、force不使用）。以後の正本は `main`、`rebuild/terra` は作業履歴。
- 最新保存コミットは `git rev-parse HEAD`、移行の正確なGit基準は `handoff/manifest.json` の `git_base`。文書自身に自身の最終SHAを埋め込む循環を避ける。

親のmonorepoはGit管理外、新パスに既存成果物なし、AGENTS.mdなしを確認して作成した。旧パスは使わない。主worktreeには実装worktreeへの案内文書があり、未コミットの案内変更が残る場合は保全する。実装branchをmainへ強制統合しない。ユーザーはGitHubでの進捗監視を希望し、段階commit/pushとremote SHA照合を行っている。

## 4. コード・dirty・データ
コード/本文/HTML/小さな合成CSV/SVGはこのworktreeのGit対象。最終保存後は `git status --short` で新たな変更の有無を確認する。manifest/patch以外の未追跡成果物を残さず保存する方針。`data/cache`、`.venv*`、Rust target、調査取得キャッシュ、使い捨て編集scriptは追跡しない。公式FMU/SSP schemaは `scripts/fetch_reference_fmu.py` で固定hash再取得可能。秘密情報や実測個人データなし。ZIPは不要。

## 5. Hostinger VMでの再開

[README](README.md) / [FILES](FILES.md) / [VM移行詳細](doc/setup/hostinger.md)。非公開repoの読取権限が必要。VMユーザー名は仮定しない。既存ディレクトリがあればcloneを重ねず状態確認する。

```sh
ssh -T git@github.com
git clone --branch main git@github.com:asari300/20261103_ModelicaLearningJP.git /opt/data/monorepo/Chaos/ModelicaLearningJP
cd /opt/data/monorepo/Chaos/ModelicaLearningJP
sh scripts/setup.sh
PYTHON=.venv/bin/python sh scripts/validate_all.sh
.venv/bin/python scripts/build_slides.py
.venv/bin/python scripts/build_catalog.py build
python3 -m http.server 8000 --bind 127.0.0.1
```

通常cloneは直下が教材ルート。開発元だけ `.git-worktree/rebuild-terra` をcwdにする。閲覧は `http://127.0.0.1:8000/slides/index.html`、遠隔VMはSSH tunnel。`file://`で表示可能だがclipboard許可はブラウザ依存。
OSのensurepip不足ではsetupは明示的に失敗する。管理者にvenv導入を依頼するか、既存のuvがあるなら `uv venv --seed --python python3 .venv` の後にsetupを実行する。uvの新環境導入検証はdoc/reports/repro-capstone-validation.md。無断のsystem package導入はしていない。
FMI/SSP任意コマンドはREADME、Rustはsrc/Rust/fmi-feedthrough/README.md、Modelicaはcheck.mosを参照。

## 6. 検証済みと失敗履歴
親がコア42、FMI3、SSP5、Rust実FMU込み6、ブラウザ6テストの成功を確認。コアskip0、静的参照0errors。ブラウザは36図の画面/印刷寸法、4種図、移動/copy代替等。desktop/mobile画像の目視も実施。実プリンタ/OS clipboard/実モバイルは未確認。
以前の429中断、hidden Mermaid16×16、hashchange測定競合、directory誤検出、optional試験混入は保存・修正・再検証。各時点の履歴はdoc/reports配下、最新合否はvalidationを優先。

## 7. manifest・patchの作り方と復元

編集停止後、成果物をGitへ保存し、そのコミットを基準に実行する。

```sh
python3 scripts/handoff.py build --base "$(git rev-parse HEAD)"
python3 scripts/handoff.py verify
```

manifestは相対path/bytes/SHA256/UTC生成時刻/Git基準。handoff全体（self・patch）、配布archive、cache/venv/秘密名を除外し循環を避ける。patchは `git diff --binary <base> -- <対象tracked paths>` に相当するstaged+unstaged合成。基準をすべての成果物保存後に選ぶため、今回の最終patchは空にできる。手元で編集した場合は同じscriptで再生成し、空でないpatchを保全する。

復元先では基準コミットをcheckoutし、空でなければ `git apply --check handoff/worktree.patch` → `git apply handoff/worktree.patch`。untrackedはdiffに入らないので元の相対パスで実ファイルを別移送し、manifestで照合する。manifest署名はしておらず、hashは転送整合性であって発行者証明ではない。変更やファイル追加後はverifyが失敗するのが正常。

## 8. 優先残作業と制約

1. OpenModelica/MSLで8モデルの検査・解析解比較・Modelica由来の熱設備FMU生成。C製熱FMU＋PID閉ループは実装済み。
0. 429で未実施だった独立レビュー（C製FMU、field adapter、protocol guard）を最初に行う。
2. OpenFOAM実CFD単独/連成/刻み依存。ASCII field adapterとdriverは合成fixtureで検証済み。
3. BACnet WriteProperty wire検証・完全XKNX client相互運用。ReadProperty/tunnelling loopbackは実装済み。実設備書込みは明示許可まで禁止。
4. SSP実行器と次元換算/SSV単位、外部ライブラリ、Rumoca/BOPTEST/Spawn/HILを版固定で追試。
5. 特許官庁原公報/IDE詳細年表/個別互換性の調査。FOSSEE具体教材は再取得成功したが、個別コードは未実行。共有チャット本文は取得不能。

配布ライセンスは所有者未決定。OpenFOAM由来GPLとMermaid MIT等はTHIRD_PARTY_NOTICESに分離。認証情報、APIキー、SSH秘密鍵を保存しない。force push/公開設定変更/既存削除は禁止。

## 9. 次のエージェントへの再開プロンプト

HANDOFF、doc/reports/STATUS、doc/reports/validation、doc/reports/REQUIREMENTSを読み、`/opt/data/monorepo/Chaos/ModelicaLearningJP/.git-worktree/rebuild-terra` を基準に既存変更を保全する。実装はTerra、Effort未確認。manifest verifyとcoreから開始し、優先残作業を未実装/依存不足に分けて進める。実FMU/CFD/通信をmock成功と混同しない。区切りごとにSTATUS更新・commit/pushしてremote SHAを照合。更新後はHTMLとmanifest/patchを再生成する。
