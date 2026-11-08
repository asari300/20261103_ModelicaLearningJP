// C 製の 1R1C 熱 FMU（src/C/thermal-fmu、FMI 2 CS）の共有ライブラリを直接リンクして呼ぶ（S023）。
// 一定の入力（外気 293.15 K、加熱 500 W）で 10 s ずつ 60 回進め、各刻みの室温を 1 行ずつ出す。照合は tests/test_lang_fmu.py。
// 実行: mise exec -- zig run src/Zig/thermal_fmu.zig -lc <ThermalNative.so の絶対パス>
// shortcut: 出力は std.debug.print（stderr）。rc_euler.zig と同じ理由（stdout の API が版ごとに変わる）
const std = @import("std");

const Callbacks = extern struct { // fmi2CallbackFunctions
    logger: ?*const anyopaque,
    allocate: ?*const anyopaque,
    free: ?*const anyopaque,
    step_finished: ?*const anyopaque = null,
    environment: ?*anyopaque = null,
};
extern "c" fn calloc(n: usize, size: usize) ?*anyopaque;
extern "c" fn free(p: ?*anyopaque) void;
fn logger() callconv(.c) void {} // この FMU はロガーを保存するだけで呼ばない

extern fn fmi2Instantiate(name: [*:0]const u8, kind: c_int, guid: [*:0]const u8, resource: [*:0]const u8, cb: *const Callbacks, visible: c_int, logging: c_int) ?*anyopaque;
extern fn fmi2SetupExperiment(c: *anyopaque, tol_defined: c_int, tol: f64, start: f64, stop_defined: c_int, stop: f64) c_int;
extern fn fmi2EnterInitializationMode(c: *anyopaque) c_int;
extern fn fmi2ExitInitializationMode(c: *anyopaque) c_int;
extern fn fmi2SetReal(c: *anyopaque, vr: [*]const c_uint, n: usize, v: [*]const f64) c_int;
extern fn fmi2GetReal(c: *anyopaque, vr: [*]const c_uint, n: usize, v: [*]f64) c_int;
extern fn fmi2DoStep(c: *anyopaque, t: f64, h: f64, no_rollback: c_int) c_int;
extern fn fmi2FreeInstance(c: *anyopaque) void;

pub fn main() !void {
    const cb = Callbacks{ .logger = @ptrCast(&logger), .allocate = @ptrCast(&calloc), .free = @ptrCast(&free) };
    const c = fmi2Instantiate("room", 1, "{7adf0b9c-812e-48df-86d2-29eea222d070}", "", &cb, 0, 0) orelse return error.Instantiate;
    defer fmi2FreeInstance(c);
    if (fmi2SetupExperiment(c, 0, 0, 0, 0, 0) != 0 or fmi2EnterInitializationMode(c) != 0 or fmi2ExitInitializationMode(c) != 0)
        return error.Setup;
    const inputs = [_]c_uint{ 0, 1 }; // TEnv, Q
    const values = [_]f64{ 293.15, 500.0 };
    if (fmi2SetReal(c, &inputs, 2, &values) != 0) return error.SetReal;
    var k: usize = 0;
    while (k < 60) : (k += 1) {
        if (fmi2DoStep(c, 10.0 * @as(f64, @floatFromInt(k)), 10.0, 1) != 0) return error.DoStep;
        var temp = [_]f64{0};
        const t_ref = [_]c_uint{2}; // T
        if (fmi2GetReal(c, &t_ref, 1, &temp) != 0) return error.GetReal;
        std.debug.print("{d}\n", .{temp[0]});
    }
}
