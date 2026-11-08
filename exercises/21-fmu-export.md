# 演習 21: ModelicaからFMUを生成する

Q=100 W、Tenv=293.15 Kの定常温度は？

ヒント: [章の原理](../docs/chapters/21-fmu-export.md)に戻って、型・単位・符号を確認。

解答: 303.15 K。


## 追加課題と解答例
Q一定の熱容量モデルで定常温度と時定数を導け。解答: `T_ss=Tenv+Q/G`, `tau=C/G`。

## 熱FMU追試

C=1000、G=10、T0=293.15 K、TEnv=300 K、Q=50 Wの100秒後を解析式で求めて実FMUと比較。評価: T∞=305 K、時定数100 s、`305-11.85*exp(-1)` Kを用いる。 [再現手順](../examples/fmi/thermal-native/README.md)。
