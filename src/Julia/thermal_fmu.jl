# C 製の 1R1C 熱 FMU（src/C/thermal-fmu、FMI 2 CS）の共有ライブラリを ccall で直接呼ぶ（S023）。
# 一定の入力（外気 293.15 K、加熱 500 W）で 10 s ずつ 60 回進め、各刻みの室温を 1 行ずつ出す。照合は tests/test_lang_fmu.py。
# 実行: mise exec -- julia src/Julia/thermal_fmu.jl <ThermalNative.so>
using Libdl

const GUID = "{7adf0b9c-812e-48df-86d2-29eea222d070}"   # src/C/thermal-fmu/modelDescription.xml と同じ
struct Callbacks          # fmi2CallbackFunctions
    logger::Ptr{Cvoid}
    allocate::Ptr{Cvoid}
    free::Ptr{Cvoid}
    step_finished::Ptr{Cvoid}
    environment::Ptr{Cvoid}
end
logger() = nothing        # この FMU はロガーを保存するだけで呼ばない

lib = dlopen(ARGS[1])
f(name) = dlsym(lib, name)
callbacks = Ref(Callbacks(@cfunction(logger, Cvoid, ()), cglobal(:calloc), cglobal(:free), C_NULL, C_NULL))
c = ccall(f(:fmi2Instantiate), Ptr{Cvoid}, (Cstring, Cint, Cstring, Cstring, Ptr{Callbacks}, Cint, Cint),
          "room", 1, GUID, "", callbacks, 0, 0)            # 1 = fmi2CoSimulation
c == C_NULL && error("fmi2Instantiate failed")
check(status) = status == 0 || error("FMI status $status")
check(ccall(f(:fmi2SetupExperiment), Cint, (Ptr{Cvoid}, Cint, Cdouble, Cdouble, Cint, Cdouble), c, 0, 0.0, 0.0, 0, 0.0))
check(ccall(f(:fmi2EnterInitializationMode), Cint, (Ptr{Cvoid},), c))
check(ccall(f(:fmi2ExitInitializationMode), Cint, (Ptr{Cvoid},), c))
inputs = UInt32[0, 1]     # TEnv, Q の value reference
check(ccall(f(:fmi2SetReal), Cint, (Ptr{Cvoid}, Ptr{UInt32}, Csize_t, Ptr{Cdouble}), c, inputs, 2, [293.15, 500.0]))
temperature = [0.0]
for k in 0:59
    check(ccall(f(:fmi2DoStep), Cint, (Ptr{Cvoid}, Cdouble, Cdouble, Cint), c, 10.0k, 10.0, 1))
    check(ccall(f(:fmi2GetReal), Cint, (Ptr{Cvoid}, Ptr{UInt32}, Csize_t, Ptr{Cdouble}), c, UInt32[2], 1, temperature))
    println(temperature[1])
end
ccall(f(:fmi2FreeInstance), Cvoid, (Ptr{Cvoid},), c)
