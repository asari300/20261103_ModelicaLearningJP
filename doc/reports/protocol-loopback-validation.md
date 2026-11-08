# BACnet / KNX UDP loopback 検証

確認 2026-11-06 04:39 UTC、Python 3.12.3、Linux。目的は教材用の狭いsubsetで、適合性試験、実設備試験、安全認証ではない。

## 依存・一次資料

- BACpypes3 0.0.110, MIT、[配布元](https://pypi.org/project/bacpypes3/)、[公式コード](https://github.com/JoelBender/bacpypes3)、[公式 Read/WriteProperty とpriority](https://bacpypes3.readthedocs.io/en/latest/gettingstarted/running.html)。
- XKNX 3.15.0, MIT、[公式コード](https://github.com/XKNX/xknx)、[公式資料](https://xknx.io/xknx)、[UDP tunnel実装](https://github.com/XKNX/xknx/blob/main/xknx/io/tunnel.py)。両ライブラリの版とMITはインストール済みdistribution metadataでも確認。推移依存も[固定ファイル](../../src/Python/controls/requirements-protocols.txt)に記録。ライセンス・ソースの再確認は再配布者の責任。

```sh
python3 -m venv --without-pip .venv-protocols
uv pip install --python .venv-protocols/bin/python -r examples/controls/requirements-protocols.txt
.venv-protocols/bin/python -m unittest discover -s tests -p test_protocol_loopback.py -v
.venv-protocols/bin/python examples/controls/protocol_loopback.py
```

`uv` がない場合はensurepip対応Pythonで `python3 -m venv .venv-protocols`、そのvenvのpipで同固定ファイルを導入する。今回 `python3 -m venv` はensurepip欠如で失敗し、生成されたvenvにuvで導入した。権限昇格やOS package導入はしていない。

## 検証済み（実UDP、127.0.0.1のみ）

- BACpypes3のdevice/client applicationを別UDP portに生成し、analog-input,1 / present-value の ReadProperty が21.5を返した。deviceのunitsはdegrees-celsiusに設定。portは47821/47822固定で競合時は失敗しうる。clientは宛先固定、interfaceは127.0.0.1/32固定。discoveryとbroadcastの送信は行わない。WritePropertyやpriorityのwire検証は行っていない。BACpypes3全体の全サービスを制限した隔離用firewallではないので、共有ホストで動かさないこと。
- XKNXのKNXIPFrame・ConnectRequest/Response・TunnellingRequest/Ack・cEMI・GroupValueRead/Responseのcodecを利用。127.0.0.1の一時port同士で接続、group 1/2/3へのread、ACK、応答telegram、ACKを送信し、DPT 9.001を21.5 ℃に復号。両側とも教材コードであり、完全なXKNX tunnel clientとの相互運用は**未検証**。peerから広告されたHPAIには送らず受信元に返す。宛先を外部指定するAPIはなく、peerのIPも127.0.0.1以外は無視する。実設備設定ファイルは読まない。multicast/broadcast送信はない。
- 同じ模擬serverに2回ConnectRequestを送って成功応答が得られること、沈黙するloopback socketへの送信後のtimeoutを検証。これは接続再試行の一部の挙動であり、切断・自動再接続・backoff・再読込を備えた本番再接続実装ではない。
- 実行 `.venv-protocols/bin/python -m unittest discover -s tests -p test_protocol_loopback.py -v`: **7 tests OK**。サンプル実行出力は `BACnet analog-input,1 present-value: 21.5 degC` と `KNX 1/2/3 DPT 9.001: 21.5 degC`。追加で `python3 -m unittest discover -s tests -p test_adapter_acceptance.py -v`: **4 tests OK**。RED: 最初に2件は未実装でFAIL、timeout関数追加前はERRORを確認。送信先guard導入時はBACpypes3のIPv4Addressの扱いを誤りtimeoutと未回収task警告を生じたが修正後は再実行で発生していない。

BACnet送信境界でライブラリの `IPv4DatagramServer.indication` をデモ中のみ一時的に置換し、宛先が127.0.0.1以外またはbroadcastなら拒否する。process全体に影響するため同じprocess内で他のBACpypes3 applicationと並行利用しない。元のmethodはfinallyで復元。テストは外部IPとlocal broadcastの拒否も直接確認する。これはOS firewallではない。

## FMU adapter、priority、安全の範囲

`map_fc03_temperature(read_celsius, set_variable, variable, unit)` は名前にFC03を含む既存の汎用温度setter契約であり、protocolごとに読取値を取得し、同期済みの有限な℃値を `lambda: value` として渡せる。例えば `map_fc03_temperature(lambda: value, lambda name, v: fmu.setReal([reference[name]], [v]), 'T', 'K')` は21.5 ℃を294.65 Kにする。変換テストは辞書setterであり、**このprotocolから実FMUを駆動していない**。units propertyのclient側照合も未実装。`reference`、FMI lifecycle、時刻同期、通信例外処理は呼出側の責任。

既存 `MockAnalogOutput` はpriority 4/8競合、None解放、unitと型不一致をテストしただけでありBACnet WritePropertyではない。既存 `Controller` に対する明示的なage=11のstale、manual、auto、NaN時0の検査はメモリ内で、wall-clock鮮度の追跡や通信timeoutとの自動接続はない。実設備には使わない。

## 未対応・注意

KNX heartbeat、disconnect、再送・重複ACK、複数channel、失効管理、Secure、routing、gatewayの実バス、網羅的malformed frame handlingは未実装。KNXのACKは教材側から送るがserverのACK処理確認はない。BACnet network discovery、実設備、wire上のWriteProperty priority、安全な書込権限、units読取、timeoutからの復旧は未検証。固定port使用と他process干渉の可能性あり。すべての型・単位・故障や耐障害性を検証したものではない。実設備の設定やaddressを入力する拡張は禁止。
