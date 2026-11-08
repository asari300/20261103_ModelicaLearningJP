// 1 次の RC 応答 dy/dt = 1 - y を陽的オイラー法で解き、各時刻の y を 1 行ずつ出す（basics.csv の rc_numeric 列と同じ計算）。
// 実行: mise exec -- zig run src/Zig/rc_euler.zig
// shortcut: std.debug.print は stderr に書く。Zig の stdout の API は版ごとに変わるので避けた。版を固定したら stdout に移す。
const std = @import("std");

pub fn main() void {
    const dt: f64 = 0.02;
    const n: usize = @intFromFloat(@round(5.0 / dt));
    var y: f64 = 0.0;
    var i: usize = 0;
    while (i <= n) : (i += 1) {
        std.debug.print("{d}\n", .{y});
        y += dt * (1.0 - y);
    }
}
