# 1 次の RC 応答 dy/dt = 1 - y を陽的オイラー法で解き、各時刻の y を 1 行ずつ出す（basics.csv の rc_numeric 列と同じ計算）。
# 実行: mise exec -- elixir src/Elixir/rc_euler.exs
dt = 0.02
n = round(5.0 / dt)

Enum.reduce(0..n, 0.0, fn _, y ->
  IO.puts(Float.to_string(y))
  y + dt * (1 - y)
end)
