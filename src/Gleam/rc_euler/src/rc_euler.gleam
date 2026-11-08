//// 1 次の RC 応答 dy/dt = 1 - y を陽的オイラー法で解き、各時刻の y を 1 行ずつ出す（basics.csv の rc_numeric 列と同じ計算）。
//// 実行: cd src/Gleam/rc_euler && mise exec -- gleam run

import gleam/float
import gleam/io

const dt = 0.02

pub fn main() -> Nil {
  step(0, float.round(5.0 /. dt), 0.0)
}

fn step(i: Int, n: Int, y: Float) -> Nil {
  case i > n {
    True -> Nil
    False -> {
      io.println(float.to_string(y))
      step(i + 1, n, y +. dt *. { 1.0 -. y })
    }
  }
}
