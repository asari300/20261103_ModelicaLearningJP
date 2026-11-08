// C 製の 1R1C 熱 FMU（src/C/thermal-fmu、FMI 2 CS）の共有ライブラリを、cgo の dlopen で直接呼ぶ（S023）。
// 一定の入力（外気 293.15 K、加熱 500 W）で 10 s ずつ 60 回進め、各刻みの室温を 1 行ずつ出す。照合は tests/test_lang_fmu.py。
// 実行: cd src/Go/thermal_fmu && mise exec -- go run . <ThermalNative.so の絶対パス>
package main

/*
#cgo LDFLAGS: -ldl
#include <dlfcn.h>
#include <stdlib.h>
typedef struct {
	void (*logger)(void *, const char *, int, const char *, const char *, ...);
	void *(*allocate)(size_t, size_t);
	void (*free)(void *);
	void *step_finished;
	void *environment;
} callbacks_t;
static void logger(void *e, const char *n, int s, const char *c, const char *m, ...) { (void)e; (void)n; (void)s; (void)c; (void)m; }
static callbacks_t cb = { logger, calloc, free, 0, 0 };
static void *lib;
static void *sym(const char *name) { return lib ? dlsym(lib, name) : 0; }
static int open_fmu(const char *path) { lib = dlopen(path, RTLD_NOW); return lib != 0; }
static void *instantiate(const char *guid) {
	void *(*f)(const char *, int, const char *, const char *, const callbacks_t *, int, int) = sym("fmi2Instantiate");
	return f ? f("room", 1, guid, "", &cb, 0, 0) : 0;  // 1 = fmi2CoSimulation
}
static int setup(void *c) {
	int (*s)(void *, int, double, double, int, double) = sym("fmi2SetupExperiment");
	int (*e)(void *) = sym("fmi2EnterInitializationMode");
	int (*x)(void *) = sym("fmi2ExitInitializationMode");
	return s(c, 0, 0, 0, 0, 0) || e(c) || x(c);
}
static int set_inputs(void *c, double t_env, double q) {
	int (*f)(void *, const unsigned *, size_t, const double *) = sym("fmi2SetReal");
	unsigned vr[2] = {0, 1};  // TEnv, Q
	double v[2] = {t_env, q};
	return f(c, vr, 2, v);
}
static int do_step(void *c, double t, double h) { int (*f)(void *, double, double, int) = sym("fmi2DoStep"); return f(c, t, h, 1); }
static double temperature(void *c) {
	int (*f)(void *, const unsigned *, size_t, double *) = sym("fmi2GetReal");
	unsigned vr = 2;  // T
	double v = 0;
	return f(c, &vr, 1, &v) ? -1 : v;
}
static void free_instance(void *c) { void (*f)(void *) = sym("fmi2FreeInstance"); f(c); }
*/
import "C"

import (
	"fmt"
	"os"
	"strconv"
	"unsafe"
)

const guid = "{7adf0b9c-812e-48df-86d2-29eea222d070}" // src/C/thermal-fmu/modelDescription.xml と同じ

func main() {
	path := C.CString(os.Args[1])
	defer C.free(unsafe.Pointer(path))
	if C.open_fmu(path) == 0 {
		panic("dlopen failed")
	}
	g := C.CString(guid)
	defer C.free(unsafe.Pointer(g))
	c := C.instantiate(g)
	if c == nil || C.setup(c) != 0 || C.set_inputs(c, 293.15, 500) != 0 {
		panic("FMU setup failed")
	}
	defer C.free_instance(c)
	for k := 0; k < 60; k++ {
		if C.do_step(c, C.double(10*k), 10) != 0 {
			panic("fmi2DoStep failed")
		}
		fmt.Println(strconv.FormatFloat(float64(C.temperature(c)), 'g', -1, 64))
	}
}
