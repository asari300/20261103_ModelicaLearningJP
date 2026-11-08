/* Erlang の NIF: C 製の 1R1C 熱 FMU（src/C/thermal-fmu、FMI 2 CS）の共有ライブラリを dlopen して動かす（S024）。
 * run(SoPath) は一定の入力（外気 293.15 K、加熱 500 W）で 10 s ずつ 60 回進め、各刻みの室温のリストを返す。
 * Elixir（src/Elixir/thermal_fmu.exs）と Gleam（src/Gleam/thermal_fmu）が src/Gleam/thermal_fmu/src/thermal_fmu_nif.erl から使う。
 * ビルド: cc -shared -fPIC -I <erts の include> -o thermal_fmu_nif.so thermal_fmu_nif.c -ldl（tests/test_lang_fmu.py） */
#include <erl_nif.h>
#include <dlfcn.h>
#include <stdlib.h>
#include <string.h>

#define GUID "{7adf0b9c-812e-48df-86d2-29eea222d070}" /* src/C/thermal-fmu/modelDescription.xml と同じ */
#define STEPS 60

typedef struct { /* fmi2CallbackFunctions */
    void (*logger)(void *, const char *, int, const char *, const char *, ...);
    void *(*allocate)(size_t, size_t);
    void (*free)(void *);
    void *step_finished;
    void *environment;
} callbacks_t;
static void logger(void *e, const char *n, int s, const char *c, const char *m, ...) { (void)e; (void)n; (void)s; (void)c; (void)m; }

static ERL_NIF_TERM error(ErlNifEnv *env, const char *what) {
    return enif_raise_exception(env, enif_make_atom(env, what));
}

static ERL_NIF_TERM run(ErlNifEnv *env, int argc, const ERL_NIF_TERM argv[]) {
    ErlNifBinary bin;
    char path[4096];
    if (argc != 1 || !enif_inspect_binary(env, argv[0], &bin) || bin.size == 0 || bin.size >= sizeof path)
        return enif_make_badarg(env);
    memcpy(path, bin.data, bin.size);
    path[bin.size] = 0;
    void *lib = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!lib) return error(env, "dlopen_failed");
    void *(*inst)(const char *, int, const char *, const char *, const callbacks_t *, int, int) = dlsym(lib, "fmi2Instantiate");
    int (*setup)(void *, int, double, double, int, double) = dlsym(lib, "fmi2SetupExperiment");
    int (*enter)(void *) = dlsym(lib, "fmi2EnterInitializationMode");
    int (*leave)(void *) = dlsym(lib, "fmi2ExitInitializationMode");
    int (*set_real)(void *, const unsigned *, size_t, const double *) = dlsym(lib, "fmi2SetReal");
    int (*get_real)(void *, const unsigned *, size_t, double *) = dlsym(lib, "fmi2GetReal");
    int (*do_step)(void *, double, double, int) = dlsym(lib, "fmi2DoStep");
    void (*free_instance)(void *) = dlsym(lib, "fmi2FreeInstance");
    ERL_NIF_TERM result;
    static const callbacks_t cb = {logger, calloc, free, 0, 0};
    void *c = (inst && setup && enter && leave && set_real && get_real && do_step && free_instance)
                  ? inst("room", 1, GUID, "", &cb, 0, 0) : NULL; /* 1 = fmi2CoSimulation */
    if (!c) {
        result = error(env, "instantiate_failed");
    } else {
        const unsigned inputs[2] = {0, 1}, output = 2; /* TEnv, Q / T */
        const double values[2] = {293.15, 500.0};
        ERL_NIF_TERM temps[STEPS];
        int ok = !setup(c, 0, 0, 0, 0, 0) && !enter(c) && !leave(c) && !set_real(c, inputs, 2, values);
        for (int k = 0; ok && k < STEPS; k++) {
            double t = 0;
            ok = !do_step(c, 10.0 * k, 10.0, 1) && !get_real(c, &output, 1, &t);
            temps[k] = enif_make_double(env, t);
        }
        result = ok ? enif_make_list_from_array(env, temps, STEPS) : error(env, "fmi_call_failed");
        free_instance(c);
    }
    dlclose(lib);
    return result;
}

static ErlNifFunc funcs[] = {{"run", 1, run, ERL_NIF_DIRTY_JOB_CPU_BOUND}};
ERL_NIF_INIT(thermal_fmu_nif, funcs, NULL, NULL, NULL, NULL)
