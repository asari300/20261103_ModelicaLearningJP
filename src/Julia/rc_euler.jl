# 1 次の RC 応答 dy/dt = 1 - y を陽的オイラー法で解き、各時刻の y を 1 行ずつ出す。
# data/basics/basics.csv の rc_numeric 列（src/Python/examples/basics.py）と同じ計算。照合は tests/test_lang_examples.py。
# 実行: mise exec -- julia src/Julia/rc_euler.jl
dt, stop = 0.02, 5.0
y = 0.0
for i in 0:round(Int, stop / dt)
    println(y)
    global y += dt * (1 - y)
end
