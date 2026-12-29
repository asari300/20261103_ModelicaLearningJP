# ModelicaLearningJP 引き継ぎ

## 1. 目的と現在地

建築設備・熱流体・冷凍空調を軸にModelica/FMI/制御を日本語で学ぶ新規教材。36章、489枚HTML、演習、実装例（`src/<言語>/`）、15件カタログ、検証・移行スクリプトを保存。章の外に、掘り下げ資料4つ（ソルバー35ページ、最適化40ページ、熱流体・設備の物理39ページ。`book/deep-dive/`。3つ目の熱流体・設備の物理の演習16本（117問）、監査9回（確認済みの指摘191件）。その omc の結果は手元の1.28.0-dev.beta.2で、1.27.2では未実行）、4 つ目 `book/deep-dive/language/`（Modelica 言語と道具。[入口](book/deep-dive/language/index.md)の計画28ページ、書いたページ28。S248の骨格のあと、S249でL1-1、S255でL1-2とL2-1、S256でL1-5とL2-8、S257でL2-3とL2-4、S260でL1-3とL2-7、S263でL2-2、S266でL1-4とL2-5、S270でL2-9とL3-2、S272でL3-1、S273でL3-4、S275でL1-6とL2-10、S280でL1-7とL2-11、S282でL3-5とL3-7、S286でL3-8、S288でL2-6、S291でL2-13を書き、28ページがそろった）、入口 `book/start/browser.md`、付録 A（`book/appendix/notebooks/` 4ページ）、marimo のノート86本（`src/marimo/`）、Astro のサイト（`site/`、公開しない）がある。過去成果物復元ではなく、旧識別子 `6d6492d` は未確認・未使用。**要求全体は未完了**で、実設備対応を保証しない。

- 現状: [README](README.md)（構成、始め方、CI、検証済みの範囲）、[STATUS](doc/reports/STATUS.md)（2026-11-08 再構築後の節が先頭）、[ファイル案内](FILES.md)。
- 計画と進捗: [doc/plan/rebuild.md](doc/plan/rebuild.md)（S001〜S011 の成果と数字から、2026-12-26 の S246 までの進捗表）、設計判断は [doc/adr/](doc/adr/)（0001 構成、0002 外部ツール、0003 道具とCI、0004 preCICE と OpenFOAM、0005 ライセンス、0006 サブエージェントの既定、0007 MSL 4.1.0、0008 Astro のサイト、0009 ブラウザの入口、0010 Notebook の付録、0011 熱流体・設備の物理の掘り下げ資料、0012 CI の omc 1.27.2 の取得元）。
- 実行結果: [validation](doc/reports/validation.md)（日付つきの報告は当時の記録）。作業ごとの記録は `log/work/`、セッションごとの文書は [doc/sessions/](doc/sessions/README.md)。

## 2. 採用構成・版

道具の版は `mise.toml` と `mise.lock`（uv・Rust・Julia・Zig・Go・Erlang・Elixir・Gleam・Node）。コアのPythonは `scripts/setup.sh` が作る `.venv`（`scripts/requirements-slides.txt` の固定依存）、任意のFMIは `requirements-fmi.txt`（FMPy 0.3.26 など）、通信の例は Python 3.12 の `.venv-protocols`。ほかの任意の依存は `requirements-{browser,marimo,jupyter,optlibs}.txt`（用途は [README](README.md) の構成の表）。章別Markdown→markdown-it-py 3.0.0→共通CSS/JSのHTML。Mermaid 10.9.3 をローカル同梱しオフライン閲覧可能。

過去（2026-11-08 以前）の実装はユーザー許可の別モデル（gpt-6.1-terra）で、Effort実値は未確認。2026-11-08 の再構築（S001〜S011）は Claude Code のセッションで行った（各セッションの記録は `log/work/`）。

## 3. ブランチ・worktree・CI

- 正本は `main`。remote（`origin`、GitHub の `asari300/20261103_ModelicaLearningJP`、public）のブランチも `main` だけ（2026-11-08 の夜に、不要だった `origin/main` と `asari300/sailfish` のブランチをユーザーの判断で消した。`git ls-remote --heads origin` で確かめる）。
- 作業は worktree の `feature/sNNN-<topic>`（`.git-worktree/sNNN-<topic>`）で行い、`main` へは `--no-ff` でマージして push する。手順は [CLAUDE.md](CLAUDE.md) の 1 節、`/start-session`（[SKILL](.claude/skills/start-session/SKILL.md)）と `/finish-session`（[SKILL](.claude/skills/finish-session/SKILL.md)）。ここには重ねて書かない。
- `main` への push で GitHub Actions（[ci.yml](.github/workflows/ci.yml)、15ジョブ）が回る。結果の確かめ方は CLAUDE.md の 3 節。
- 過去: 2026-11-08 以前の開発は `rebuild/terra` ブランチ（worktree `.git-worktree/rebuild-terra`）で行い、同じ成果を 2026-11-08 に `main` へ送った。`rebuild/terra` は作業履歴で、新しい作業には使わない。
- 最新の保存コミットは `git rev-parse HEAD`、移行の正確なGit基準は `handoff/manifest.json` の `git_base`。文書自身に自身の最終SHAを埋め込む循環を避ける。

## 4. コード・dirty・データ

コード/本文/HTML/小さな合成CSV/SVGはGit対象。`data/cache`、`.venv*`、Rust `target`、調査取得キャッシュ、使い捨て編集scriptは追跡しない。公式FMU/SSP schemaは `scripts/fetch_reference_fmu.py` で版とSHA-256を固定して再取得できる。秘密情報や実測個人データなし。ZIPは不要。リポジトリは public なので、push する差分の漏洩検査を省かない（`/finish-session` の 5）。

## 5. 再開の手順

```sh
git clone --branch main https://github.com/asari300/20261103_ModelicaLearningJP.git   # 既存のディレクトリがあれば重ねず状態確認する
cd 20261103_ModelicaLearningJP
mise trust && mise install --locked
mise run setup
mise run check
```

通常の作業は clone の `main` を直接編集せず、worktree を切る（`/start-session`）。道具・タスクの一覧は [README](README.md) の「始め方」と `mise.toml`。OSのensurepip不足では `scripts/setup.sh` は明示的に失敗する。その場合は、管理者にvenv導入を依頼するか、既存のuvがあるなら `uv venv --seed --python python3 .venv` の後にsetupを実行する。無断のsystem package導入はしていない。FMI/SSP・Rust・protocols の任意群は README の「再生成と任意の検証」。過去のVM移行（Hostinger）の手順は [doc/setup/hostinger.md](doc/setup/hostinger.md)（当時の記録）。

## 6. 検証済みと失敗履歴

最新の検証済み範囲は [README](README.md) の「検証済みの範囲」（実行した / 合成fixture / loopback / 未実行、run ID つき）。2026-11-08 の main（a7f5f05）のマージ後に、親が core 48・FMI 9・SSP 5・protocols 8・Rust・lang を手元で確認した。以前の失敗（429で中断した独立レビュー、hidden Mermaid、hashchange測定競合、directory誤検出、optional試験混入）は保存・修正・再検証済みで、各時点の履歴は `doc/reports/` 配下。最新合否は validation と README を優先。

## 7. manifest・patchの作り方と復元

編集停止後、成果物をGitへ保存し、そのコミットを基準に実行する。

```sh
python3 scripts/handoff.py build --base "$(git rev-parse HEAD)"
python3 scripts/handoff.py verify
```

manifestは相対path/bytes/SHA256/UTC生成時刻/Git基準。handoff全体（self・patch）、配布archive、cache/venv/秘密名を除外し循環を避ける。patchは `git diff --binary <base> -- <対象tracked paths>` に相当するstaged+unstaged合成。基準をすべての成果物保存後に選ぶため、今回の最終patchは空にできる。手元で編集した場合は同じscriptで再生成し、空でないpatchを保全する。

復元先では基準コミットをcheckoutし、空でなければ `git apply --check handoff/worktree.patch` → `git apply handoff/worktree.patch`。untrackedはdiffに入らないので元の相対パスで実ファイルを別移送し、manifestで照合する。manifest署名はしておらず、hashは転送整合性であって発行者証明ではない。変更やファイル追加後はverifyが失敗するのが正常。

## 8. 優先残作業と制約

0. 独立レビュー（C製FMU、field adapter、protocol guard）は 429 で未実施のまま。監査（[doc/audit/2026-11-08-ponytail-audit.md](doc/audit/2026-11-08-ponytail-audit.md)）は S005 までに主な指摘を直したが、第三者レビューではない。
1. OpenModelica 生成 FMU（S012・S014・S016 で CI 実行。既定は陽的オイラー、`--fmiFlags=s:cvode` で CVODE。PID 閉ループと preCICE 連成（S018）は実行済み）。残りは CVODE 版の閉ループの 0.0127 K の原因の確定。差は、入力を切り替えた刻みで一度だけ −0.042 K の差が入り、その後は植物の応答（1 刻みで 0.903 倍）で減る。切り替える前は 3e-4 K 以下（S017、run 42460846215）。入力の変化で積分器を初期化し直していないためと推定【未確認】。
2. OpenFOAM: `solid-slab` の実CFD（S011）、`field_adapter.py` と実CFDの連成、格子・刻みの収束（S015）はCIで実行済み。preCICE の OpenFOAM adapter（v1.4.0、ESI の OpenFOAM v2606）での連成は S020 で CI 実行済み（ADR-0004）。残りは複数面のパッチでの面の並び順、Foundation 12 をソースから入れての adapter のビルド（apt では止まる）、制御との結合。
3. BACnet WriteProperty wire検証・完全XKNX client相互運用。ReadProperty/tunnelling loopbackは実装済み。ESP32の実機確認はユーザーが基板を用意してから。実設備書込みは明示許可まで禁止。
4. SSP実行器と次元換算/SSV単位、Buildings 以外の外部ライブラリ、BOPTEST/Spawn/HILを版固定で追試（Buildings v12.1.0 の SimpleHouse と Rumoca v0.10.4 の Decay は S025 で CI 実行済み）。
5. 特許官庁原公報/IDE詳細年表/個別互換性の調査。FOSSEE具体教材は再取得成功したが、個別コードは未実行。共有チャット本文は取得不能。
6. 監査 9 の PID の統合は S028 で済み（`extended.PID` に `out_max` を足し、`hvac_capstone` の内蔵の PID を消した。PID の電力量 46.63 → 46.57 kWh）。熱FMUの変数番号は S016 で解決。監査の残りは SVG 凡例の固定座標（小さな指摘）。
7. 熱流体・設備の物理の資料（`book/deep-dive/hvac/`、39 ページ）の omc の記録 10 本（`data/hvac-*-omc/`）は、手元の 1.28.0-dev.beta.2 で作ったもので、教材と CI が固定する 1.27.2 では未実行。CI の omc のジョブには入れていない。CI の omc の版を上げるかは所有者の判断待ち（[ADR-0012](doc/adr/0012-omc-1-27-2-from-release-archive.md)）。

配布ライセンスは Apache-2.0（所有者の決定、2026-11-08、[LICENSE](LICENSE)・[ADR-0005](doc/adr/0005-license-apache-2.md)）。OpenFOAM由来GPLとMermaid MIT等の第三者のものは元のライセンスのままTHIRD_PARTY_NOTICESに分離。認証情報、APIキー、SSH秘密鍵を保存しない。force push/公開設定変更/既存削除は禁止。

## 9. 次のエージェントへの再開プロンプト

CLAUDE.md、HANDOFF、README の「検証済みの範囲」、doc/plan/rebuild.md の進捗表を読み、`/start-session` で worktree を切る。`mise run check` から始め、優先残作業を未実行/依存不足に分けて進める。実FMU/CFD/通信をmock成功と混同しない。区切りごとに `/finish-session`（検査、文書、漏洩検査、コミット、main へ `--no-ff`、push、CI の確認）。更新後はHTMLとmanifest/patchを再生成する。
