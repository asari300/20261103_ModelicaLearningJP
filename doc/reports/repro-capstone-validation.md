# 再現性・総合演習の実行記録

2026-11-05 22:54–22:57 UTC、Linux x86_64、Python 3.12.3。並行編集の途中時点の記録であり、最終保存時は親が再検証する。

## Capstone / 掃引

- **RED** `python3 -m unittest tests.test_repro_capstone -v`：capstone不存在で1 error、core選択試験は成功。
- **GREEN** 同テスト2件成功。`python3 examples/python/hvac_capstone.py .scratch-terra/capstone` は時系列288行とsummary CSV/SVGを生成。再実行でCSVバイト一致（テスト）。合成入力・モデル式・パラメータ・単位は[36章](../../book/chapters/36-integrated-hvac.md)に記載。
- PID / hysteresis / 1-step MPC：電力量 46.6288 / 48.0000 / 47.8552 kWh、絶対温度逸脱積分 67.9816 / 61.5573 / 62.1417 K h、最大残差 5.33e-15 kWh以下。比較は当該合成ケースのみ（当時の値。S028 でPIDを `extended.PID` に統合し、PIDは46.5742 kWh、68.3044 K hに変わった）。
- 掃引テストはスクリプト不存在でRED、実装後GREEN。`python3 examples/python/parameter_sweep.py .scratch-terra/sweep.csv` はR=1/2/3 K/kWで3成功、R=-1でエラー理由を記録。失敗値を成功として扱わない。

## セットアップと core

- `VENV_DIR="$PWD/.scratch-terra/setup-venv" sh scripts/setup.sh` はOS側ensurepip不在により失敗し、管理者にvenvパッケージを依頼する旨を表示。システム変更なし。
- 代替：`UV_NO_CACHE=1 uv venv --seed --python /usr/bin/python3 .scratch-terra/uv-venv` で新規環境を作成し、`VENV_DIR="$PWD/.scratch-terra/uv-venv" PIP_NO_CACHE_DIR=1 sh scripts/setup.sh` で固定 slide 依存 markdown-it-py 3.0.0 と mdurl 0.1.2 をネットワークから新規導入し成功。pip/uv cacheを使わない。作業後scratchはmanifest対象外の `.venv-terra-scratch` に移動したため再現には上の作成手順を新規実行する。
- 当初stdlibのみの不完全venvではslide依存不足によりcore 4失敗。依存導入後、並行実装中のadapter不在で4失敗、次にSSP単位負例で1失敗。テストを削除せず、他担当の修正後に再実行した。
- **現行分類で再検証**：`data/cache` 自体を除外したsource export `/tmp/modelica-offline-export.bIWX8d` で、固定slide依存以外の第三者ライブラリを含まないPythonを使用し、core 42件成功、失敗・skip・expected failure各0。HOME/XDG cacheも別にし、`REFERENCE_FMU` と `PYTHONPATH` を解除した。FMI/SSP reference/browserはNOT RUN。`test_ssp_offline.py` の壊れたXMLは標準ライブラリの合成負例fixtureであり、実FMU成功ではない。
- 実FMUあり `REFERENCE_FMU="$PWD/data/cache/fmi-ssp/Feedthrough.fmu" PYTHON="$PWD/.venv-integration/bin/python" sh scripts/validate_all.sh --fmi --ssp`：CORE 42、FMI 3、SSP 5成功、skipなし。FMPyは他型の未指定入力5件について警告。`--ssp` は参照・単位等の検査でありXSD検証は含まない。別途 `.venv-integration/bin/python examples/ssp/build_ssp.py --validate --xsd data/cache/fmi-ssp/test-two-feedthrough.ssp` で公式SSP 2.0 XSD合格。
- `python3 scripts/environment.py .venv-terra-scratch/environment-final.json` 成功：omc、OpenFOAMはnull。OMPython例、上記参照FMU以外の外部FMU、実設備、BOPTEST、EnergyPlus、HILは未実行。

### 分離と再実行手順

- `scripts/setup.sh` はslide用 `scripts/requirements-slides.txt` のみを導入し、FMUやschemaを取得しない。通常pipはネットワークを使うため、完全オフラインでのセットアップには予め準備した固定版wheelhouseを `PIP_NO_INDEX=1 PIP_FIND_LINKS=/path/to/wheels` で指定する（このwheelhouse経路自体は未検証）。検証時のvenvには `markdown-it-py==3.0.0`、`mdurl==0.1.2` とpipのみ。
- source exportを作り、cacheを削除せず最初から含めない例（カレントは作業ツリー、`CORE_PYTHON` は上記2依存だけを備えたPythonの絶対パス）：

```sh
export_dir=$(mktemp -d /tmp/modelica-offline-export.XXXXXX)
tar --exclude='./.git' --exclude='./.git-worktree' --exclude='./.venv*' --exclude='./.scratch*' --exclude='./data/cache' --exclude='./examples/rust/target' --exclude='__pycache__' -cf - . | tar -xf - -C "$export_dir"
test ! -e "$export_dir/data/cache"
mkdir -p "$export_dir/.offline-home"
cd "$export_dir"
env -u REFERENCE_FMU -u PYTHONPATH HOME="$PWD/.offline-home" XDG_CACHE_HOME="$PWD/.offline-home/cache" PYTHONDONTWRITEBYTECODE=1 PYTHON="$CORE_PYTHON" sh scripts/validate_all.sh
```

- `tests/validation_groups.json` に全 `test_*.py` を **各1回** `core`、`fmi`、`ssp` のいずれかに登録する。新規・欠落・重複ファイルは実行前に失敗し、任意テストが暗黙にcoreへ混入しない。新規の実FMU/FMPy依存は `fmi`、実FMUを埋めたSSPの参照・単位検査は `ssp`。`test_modbus_fmu_integration.py` は固定cache、`test_ssp_units.py` は3件とも固定cache依存。任意群のskipも成功扱いしない。
- オプション環境は別途 `scripts/fetch_reference_fmu.py` で参照FMUとschemaを取得・照合し、`requirements-fmi.txt` のFMPy等とXSD検証用lxmlを導入する。`--fmi` は `REFERENCE_FMU` のほかModbus試験用固定cacheも必要、`--ssp` は固定cacheが必要。schema検証は上記 `--xsd` の別コマンドで明示実施する。参照取得・実行の詳細は [FMI / SSP検証記録](fmi-ssp-validation.md)。

## 引継ぎスクリプト

- `python3 -m unittest tests.test_handoff -v` 成功：一時Git作業領域でbuild、復元と変更検出を試験。
- 現在の共有 `python3 scripts/handoff.py verify` は編集継続中のため多数 mismatch で失敗。共同編集の最終停止後に親がbuild/verifyし直す必要がある。untrackedファイルはpatchに含まれず別途移送が必要。
