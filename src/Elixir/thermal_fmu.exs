# C 製の熱 FMU を NIF（src/C/thermal-fmu-nif）経由で動かし、60 刻みの室温を 1 行ずつ出す（S024）。照合は tests/test_lang_fmu.py。
# Gleam と同じ Erlang のモジュール（src/Gleam/thermal_fmu/src/thermal_fmu_nif.erl）をその場でコンパイルして使う。
# 実行: THERMAL_FMU_NIF=<nif、拡張子なし> THERMAL_FMU_SO=<ThermalNative.so> mise exec -- elixir src/Elixir/thermal_fmu.exs
erl = Path.expand("../Gleam/thermal_fmu/src/thermal_fmu_nif.erl", __DIR__) |> String.to_charlist()
{:ok, mod, bin} = :compile.file(erl, [:binary, :report])
{:module, :thermal_fmu_nif} = :code.load_binary(mod, erl, bin)

:thermal_fmu_nif.so_path()
|> :thermal_fmu_nif.run()
|> Enum.each(&IO.puts(Float.to_string(&1)))
