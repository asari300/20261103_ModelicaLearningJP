# 再現性・総合演習の実行記録

2026-11-05 22:54–22:57 UTC、Linux x86_64、Python 3.12.3。並行編集の途中時点の記録であり、最終保存時は親が再検証する。

## Capstone / 掃引

- **RED** `python3 -m unittest tests.test_repro_capstone -v`：capstone不存在で1 error、core選択試験は成功。
- **GREEN** 同テスト2件成功。`python3 examples/python/hvac_capstone.py .scratch-terra/capstone` は時系列288行とsummary CSV/SVGを生成。再実行でCSVバイト一致（テスト）。合成入力・モデル式・パラメータ・単位は[36章](../docs/chapters/36-integrated-hvac.md)に記載。
- PID / hysteresis / 1-step MPC：電力量 46.6288 / 48.0000 / 47.8552 kWh、絶対温度逸脱積分 67.9816 / 61.5573 / 62.1417 K h、最大残差 5.33e-15 kWh以下。比較は当該合成ケースのみ。
- 掃引テストはスクリプト不存在でRED、実装後GREEN。`python3 examples/python/parameter_sweep.py .scratch-terra/sweep.csv` はR=1/2/3 K/kWで3成功、R=-1でエラー理由を記録。失敗値を成功として扱わない。

## セットアップと core

- `VENV_DIR="$PWD/.scratch-terra/setup-venv" sh scripts/setup.sh` はOS側ensurepip不在により失敗し、管理者にvenvパッケージを依頼する旨を表示。システム変更なし。
- 代替：`UV_NO_CACHE=1 uv venv --seed --python /usr/bin/python3 .scratch-terra/uv-venv` で新規環境を作成し、`VENV_DIR="$PWD/.scratch-terra/uv-venv" PIP_NO_CACHE_DIR=1 sh scripts/setup.sh` で固定 slide 依存 markdown-it-py 3.0.0 と mdurl 0.1.2 をネットワークから新規導入し成功。pip/uv cacheを使わない。作業後scratchはmanifest対象外の `.venv-terra-scratch` に移動したため再現には上の作成手順を新規実行する。
- 当初stdlibのみの不完全venvではslide依存不足によりcore 4失敗。依存導入後、並行実装中のadapter不在で4失敗、次にSSP単位負例で1失敗。テストを削除せず、他担当の修正後に再実行した。
- **成功** `env -u REFERENCE_FMU PYTHONDONTWRITEBYTECODE=1 HOME="$PWD/.venv-terra-scratch/home" XDG_CACHE_HOME="$PWD/.venv-terra-scratch/cache" PYTHON="$PWD/.venv-terra-scratch/uv-venv/bin/python" sh scripts/validate_all.sh`：42 tests、FAIL=0、SKIP=0、EXPECTED_FAIL=0。FMI/SSP reference/browserはNOT RUN。core内のSSPはオフライン不正fixtureの構造検査であり、fixtureを実FMUと呼ばない。
- `python3 scripts/environment.py .venv-terra-scratch/environment-final.json` 成功：omc、OpenFOAMはnull。OMPython例はomc依存で未実行。外部FMU、実設備、BOPTEST、EnergyPlus、HILもこの記録では実行していない。

## 引継ぎスクリプト

- `python3 -m unittest tests.test_handoff -v` 成功：一時Git作業領域でbuild、復元と変更検出を試験。
- 現在の共有 `python3 scripts/handoff.py verify` は編集継続中のため多数 mismatch で失敗。共同編集の最終停止後に親がbuild/verifyし直す必要がある。untrackedファイルはpatchに含まれず別途移送が必要。
