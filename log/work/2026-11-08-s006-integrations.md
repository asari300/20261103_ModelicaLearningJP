# S006 `integrations`

| | |
| --- | --- |
| 日付 | 2026-11-08 |
| ブランチ | `feature/s006-integrations` |
| worktree | `.git-worktree/s006-integrations` |
| 段階 | 再構築 3（連携） |
| セッション文書 | `doc/sessions/S006-integrations/` |
| セッション記録 | コミットしていない（S003 と同じ。ユーザーの判断待ち） |

## 依頼

最初の依頼の「MuJoCo, OpenFOAM, preCICE, FlowDesigner, IsaacSim&Lab, ESP32 などとの連携も再考」。「このまま JST20:00 まで進めて」の中で、S004（移動）を待つ間に、移動と衝突しない調査として行った。

## 決めたこと

- 優先順位は ADR-0002。preCICE（熱 FMU + `fmiprecice`）、OpenFOAM の adapter 統合、ESP32 の読み取り専用スレーブを採る。FlowDesigner は保留、MuJoCo・Isaac は今は採らない。
- サブエージェントは 1 体の制約があり、その 1 体は S004 で使っているので、調査は親が行った（計画の「調査 1 本」から変更）。
- 手元で動く最小例は作らなかった。この機械に preCICE・OpenFOAM・GPU・シリアル機器が無く、動かせない例を「動く」とは書けない。S008 に分けた。

## やったこと

- 追加: `doc/research/integrations-2026-11-08.md`、`doc/adr/0002-external-integrations.md`、`doc/sessions/S006-integrations/`、この作業記録。
- 変更: `doc/plan/rebuild.md`（3 節の表、S006 の行、S008 の行、進捗）、`doc/sessions/README.md`。

## 検証

- 出典 14 件（重複を除いた URL）、【未確認】7 件。PyPI の版は JSON API で直接確かめた（pyprecice 3.4.0、fmiprecice 0.2.1、mujoco 4.0.0）。
- この機械: `foamRun`・`blockMesh`・`precice-cli`・`nvidia-smi`・`pkg-config` 無し、`/dev/ttyUSB*` 無し。
- `check_docs.py`: デッキ OK、相対リンク 73 件中の切れ 0 件。render: 問題 0 件（mobile の S03 を目視）。漏洩検査: 0 件

## 残したこと

- preCICE 本体と OpenFOAM の導入、ESP32 の基板と RS-485 の送受信器はユーザーの判断。
- FlowDesigner の出力ファイルの実物。
