# ModelicaLearningJP 引き継ぎ

> 最新再開: 2026-11-05 22:53 UTC。HTTP429で中断した変更は保持されている。GitHubには `cf8fb15483c4c516fcb40af90c6142b6fd409aa4` で教材/コード初版までpush済み、remote SHA照合済み。現状は `reports/STATUS.md` 最上部と `reports/acceptance-review.md` を読む。FILES.mdは作成済み。未追跡の `--help` はenvironment.pyに--helpを渡してできた環境JSONの副産物で、成果物ではない。manifest/patchは後続編集で古くなっているので最終再生成必須。以下の記録には以前の到達点が含まれる。


## 1. 目的と到達点
建築設備・熱流体・冷凍空調を主軸にした日本語36章教材の新規再作成。過去コミットの復元ではなく、`6d6492d` は未確認・未使用。36章/演習とHTML初版、Modelica5モデル、Python数値比較、FMPy例、Rust数値例、制御モック、カタログ初版を作成した。**要求全体は未完了**。最新の合否と残作業は [STATUS](reports/STATUS.md)。

## 2. 構成・版と理由
Markdown本文を章ごとに保存し、markdown-it-py3.0.0/mdurl0.1.2と共通CSS/JSでHTML生成。Mermaid10.9.3をローカル同梱しオフライン描画。Python標準ライブラリの基礎例と、任意FMPy0.3.26/Rust実装を分離する。検出環境Linux x86_64、Python3.12.3、Cargo/Rust1.99.1。ブラウザ自動検証はPlaywright1.56.0とChromium141.0.7390.37。大規模Modelica/CFDツールは未導入。
実装サブエージェントはユーザー許可のgpt-6.1-terra、provider openai-codex。Effort実値は未確認でMedium保証はしていない。

## 3. 作業ディレクトリ・Git

- 唯一の基準: `/opt/data/monorepo/Chaos/ModelicaLearningJP`
- 実装worktree: `/opt/data/monorepo/Chaos/ModelicaLearningJP/.git-worktree/rebuild-terra`
- 実装branch: `rebuild/terra`
- 初期基準コミット: `20e46c5efc009afc73c170e91b1f4cbc459ef5ff`
- push確認済みチェックポイント: `f6e20ac6638003f4167d88f941a9d0be4c7e476f`（remote SHA照合済み）
- origin: `git@github.com:asari300/20261103_ModelicaLearningJP.git`
- remoteは初期確認時に空。SSH認証を再確認し、`rebuild/terra` をpush済み。
- ユーザーはGitHubで進捗監視を希望。完成を待たず区切りごとにSTATUSを更新してcommit/pushし、毎回remote SHAを照合する。未検証・実装中は明示する。

親にGit管理がないこととAGENTS.md不在を確認し、新パスで初期保存を行った。旧パスは使用しない。主worktreeのHANDOFF/STATUSには実装worktreeへの案内があり、そこにも未コミット変更があるのでリセットしない。

## 4. 未コミット変更・データ
本文/コード/HTML等の大半は実装worktreeの未追跡ファイル。`.gitignore`、HANDOFF、STATUSにも追跡済み変更がある。`git status --short` と `git diff` を必ず確認し保持する。`.venv-integration/`、`.venv-browser/`、`data/cache/`、Rust targetはGit対象外。FMIとブラウザの取得キャッシュは再取得可能にする。合成入力/結果CSVとSVGは小規模で成果物側に保持。

## 5. セットアップ・閲覧・検証

[README](README.md)、[学習目次](docs/index.md)、[Hostinger移行](docs/setup/hostinger.md)。このVMでは実装worktreeをcwdにする。別VMはpush後に専用branchをcloneし、そのclone直下で実行する。

```sh
python3 examples/python/basics.py
python3 -m unittest discover -s tests -v
cargo test --manifest-path examples/rust/Cargo.toml
python3 scripts/build_slides.py
python3 scripts/build_catalog.py build
python3 -m http.server 8000 --bind 127.0.0.1
```

スライドURL: `http://127.0.0.1:8000/slides/index.html`。HTMLはGitHubのソース閲覧とブラウザ描画が別。生成にはscripts/requirements-slides.txtを使う。venvのensurepip不足を確認しているので、初期実行時の代替はreports/integration-validation.md参照。システムへの無断pipや商用品導入は禁止。

## 6. 検証と中断

初回成果の後、追加実装3担当がHTTP429で中断。2026-11-05 10:23 UTCの親再検証はPython20件、失敗1（catalog拡充）、エラー1（SSP builder不存在）、skip1（参照FMU未指定）。その他の数値/制御モック/交換保存則のテストは合格。Rust旧数値2件は前回親が合格確認、追加FFIは未検収。
Playwright headlessの起動、単一Mermaid図は親が確認。mobile一覧が閉じにくい不具合と現在位置表示欠落を再現し、修正委任中。目視と全章図検証は未完。
OpenModelica、OpenFOAM、Rumocaと外部Modelicaライブラリは実行していない。Pythonモデルやmockを実シミュレータ/設備通信の証拠にしない。

## 7. 次の作業（優先順）

1. 現在のTerra3担当（RustFMI/SSP、研究カタログ、UI/全体検証/引継ぎscript）の結果を受け取り、親が独立再実行する。
2. 制御28〜33とOpenFOAM26の教材補完。部分code extended.py/coupling.pyは存在するが実CFD adapterや設備FMU統合ではない。
3. 章の薄い一般文を具体例へ、共通UIの全機能をブラウザで確認。全章HTMLを再生成。
4. FILES/validation、manifest/patch（自身とcache配布物を除外）を作り復元検証。
5. チェックポイントcommit、remote/SSH再確認して専用branchへpush、remoteSHAを照合。

## 8. 制約

共有チャット本文は取得不能だった。ネット取得や一次資料が不足する事項は未確認とし、架空のURL/版/採用実績を作らない。OpenModelica/OpenFOAM依存不足は明記する。実設備書込み、秘密情報保存、公開設定変更、force pushは禁止。第三者条件はTHIRD_PARTY_NOTICES、リポジトリ全体のLICENSEは所有者未決定。

## 9. 再開プロンプト

`HANDOFF.md`、`reports/STATUS.md`、`reports/REQUIREMENTS.md`を読み、`/opt/data/monorepo/Chaos/ModelicaLearningJP/.git-worktree/rebuild-terra` の変更を保全して続ける。実装はTerra、Effort未確認。中断した実装を調査し、失敗テストを実物で修正して再実行する。全章本文/HTML/例/演習/出典/検証/移行の要件を照合し、未実施を合格と書かない。GitHubは認証とremoteを再確認して専用branchのみpush、SHA照合する。
