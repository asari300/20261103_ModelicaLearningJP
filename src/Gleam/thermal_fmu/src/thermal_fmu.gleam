//// C 製の熱 FMU を NIF（src/C/thermal-fmu-nif）経由で動かし、60 刻みの室温を 1 行ずつ出す（S024）。照合は tests/test_lang_fmu.py。
//// 実行: cd src/Gleam/thermal_fmu && THERMAL_FMU_NIF=<nif、拡張子なし> THERMAL_FMU_SO=<ThermalNative.so> mise exec -- gleam run

import gleam/float
import gleam/io
import gleam/list

@external(erlang, "thermal_fmu_nif", "run")
fn run(so_path: String) -> List(Float)

@external(erlang, "thermal_fmu_nif", "so_path")
fn so_path() -> String

pub fn main() -> Nil {
  so_path()
  |> run
  |> list.each(fn(t) { io.println(float.to_string(t)) })
}
