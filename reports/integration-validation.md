# 連成教材: 検証記録と未完了事項

- 記録: 2026-11-05 UTC、実装モデル `gpt-6.1-terra`、Effort実値未確認。
- 環境: Python 3.12.3、rustc 1.99.1、cargo 1.99.1、Linux x86_64、FMPy 0.3.26、NumPy 2.5.4。外部設備への接続なし。
- `python3 -m venv .venv-integration` はensurepipなしで失敗。代替として `python3 -m venv --without-pip .venv-integration`、`curl -fsSL https://bootstrap.pypa.io/get-pip.py -o /tmp/modelicajp-get-pip.py`、`.venv-integration/bin/python /tmp/modelicajp-get-pip.py`、`.venv-integration/bin/pip install 'fmpy==0.3.26'` は成功。`requirements-fmi.txt` はこの環境のfreeze。再現時は同じpip bootstrapが必要な場合がある。venvは未追跡で、配布やコミットの対象外。

## 実行結果

- RED: `python3 -m unittest tests/test_integration_local.py -v` は実装不存在 `ModuleNotFoundError`。追加したregisterとtimeout/reconnectも各々実装前に `unittest discover` で `ImportError` を確認。GREEN: `python3 -m unittest discover -s tests -p test_integration_local.py -v` は4件合格。全関数に個別のREDがあるわけではない。
- RED: `REFERENCE_FMU=/tmp/Feedthrough-2.fmu .venv-integration/bin/python -m unittest discover -s tests -p test_integration_fmu_runner.py -v` はrunnerが存在せず失敗。実装後は合格。
- `REFERENCE_FMU=/tmp/Feedthrough-2.fmu .venv-integration/bin/python scripts/validate_integrations.py`: Python 5件、Rust 2件合格。入力していない5変数についてFMPyが警告を出す。省略入力を検証したと主張しない。`REFERENCE_FMU`未指定ではFMUテストはskipされる。
- `cargo run --quiet --manifest-path examples/rust/Cargo.toml`: `q_a=-100 W q_b=100 W sum=0 W`。これは独立したRust数値例でありFMUライフサイクルではない。
- `.venv-integration/bin/python examples/python/fmu_run.py /tmp/Feedthrough-2.fmu examples/fmi/feedthrough_input.csv examples/fmi/feedthrough_result.csv Float64_continuous_output`: FMI 2 Co-Simulationの公式実FMUを実行、CSVとSVG各501点。入力は `time,Float64_continuous_input`、0〜2秒で値0〜2、値は無次元。入力に対する出力の最大差 0.004000000000000059。最初、差が1e-10未満という検査は**失敗**、通信点遅れを含む実測に対する許容差0.004000001では合格。これを他のFMUの精度保証としない。
- `.venv-integration/bin/pip check`: 依存関係の破綻なし。検査は2026-11-05 UTC。
- 章20〜26・28〜33は各10個の二次見出し。機械検査は件数のみで、全内容の独立レビューではない。

## 公式FMUの再取得と出所

[Modelica Association Reference-FMUs v0.0.42](https://github.com/modelica/Reference-FMUs/releases/tag/v0.0.42) の配布zipを取得し、`2.0/Feedthrough.fmu` を `/tmp/Feedthrough-2.fmu` へ展開。FMU自体はリポジトリに同梱していない。zip SHA-256 `b6b4a195b9c0f6bdd3459cd949cbb35fc21ee2049d6dab4cb7a3ba7da63b1e97`、FMU SHA-256 `97efc93d9317a4f313a7075aac199107416015dfe394407ff341030861914f96`。zip内のlinux64バイナリをLinux x86_64で実行。以下で取得できる:

```sh
curl -fL https://github.com/modelica/Reference-FMUs/releases/download/v0.0.42/Reference-FMUs.zip -o /tmp/Reference-FMUs-v0.0.42.zip
sha256sum /tmp/Reference-FMUs-v0.0.42.zip
unzip -p /tmp/Reference-FMUs-v0.0.42.zip 2.0/Feedthrough.fmu > /tmp/Feedthrough-2.fmu
sha256sum /tmp/Feedthrough-2.fmu
REFERENCE_FMU=/tmp/Feedthrough-2.fmu .venv-integration/bin/python scripts/validate_integrations.py
```

## 未完了・安全上の注意

- `omc` と `foamRun` は見つからない。ModelicaからのFMU生成mosは静的記述のみで未実行。OpenFOAM Foundation 12の実ケース・adapterは未実装。Python熱収支はCFDではない。
- RustのFMI crate/FFI、lifecycle・解放・失敗処理は未実装。SSPのSSD/SSV/SSM、zip生成、XSD・参照検証、実行器検証は未実装。
- 実Modbus/BACnet/KNX通信、サーバ、FMU adapter、実時間同期、retry backoff、PID/MPC、anti-windupは未実装。MockLinkは時刻を進めないインメモリ再接続模擬。制御例は安全認証された実機制御ではない。実設備に接続しない。
- BACnet公式 `https://bacnet.org/` はHTTP 403で一次情報本文を取得できなかった。BACnet章の詳細と版は未検証。出典台帳のstatusに注意。
- `FMPy` の配布物は2-Clause BSD、同梱する第三者要素は別条件を含む。今回venv内にインストールし、venvを成果物として再配布しない。再配布時は https://raw.githubusercontent.com/CATIA-Systems/FMPy/main/LICENSE.txt の全noticeを確認・添付する。FMU自体を再配布する場合は以下のライセンス全文を維持すること。

## Reference FMUs license (distribution zip LICENSE.txt)

```text
Copyright (c) 2026, Modelica Association Project "FMI".
All rights reserved.

The Reference FMUs are released under the 2-Clause BSD license:

--------------------------------------------------------------------------------
Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIEDi
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR
ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES
(INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND
ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
--------------------------------------------------------------------------------

```
