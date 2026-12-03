use std::{fs, process::{Command, Output}, time::{SystemTime, UNIX_EPOCH}};

// FMI 2.0.5 shutdown rules, checked with a mock FMU that leaves a marker file when fmi2Terminate or
// fmi2FreeInstance is called: no fmi2Terminate after fmi2Error or fmi2Fatal, no fmi2FreeInstance after fmi2Fatal.
const MOCK_C: &str = r#"
#include <stdio.h>
#include <stdlib.h>
#include <stddef.h>
#include <stdint.h>
static void mark(const char *name) { const char *p = getenv(name); if (p) { FILE *f = fopen(p, "w"); if (f) { fputs("x", f); fclose(f); } } }
void *fmi2Instantiate(const char *n, int t, const char *g, const char *r, const void *cb, int v, int l) { (void)n;(void)t;(void)g;(void)r;(void)cb;(void)v;(void)l; return (void*)1; }
void fmi2FreeInstance(void *p) { (void)p; mark("FREED_MARKER"); }
int fmi2SetupExperiment(void *c, int td, double t, double start, int sd, double stop) { (void)c;(void)td;(void)t;(void)start;(void)sd;(void)stop;return 0; }
int fmi2EnterInitializationMode(void *c){(void)c;return 0;}
int fmi2ExitInitializationMode(void *c){(void)c;return 0;}
int fmi2SetReal(void *c,const uint32_t *r,size_t n,const double *v){(void)c;(void)r;(void)n;(void)v;return 0;}
int fmi2GetReal(void *c,const uint32_t *r,size_t n,double *v){(void)c;(void)r;(void)n;*v=GET_VALUE;return 0;}
int fmi2DoStep(void *c,double t,double h,int b){(void)c;(void)t;(void)h;(void)b;return DOSTEP_STATUS;}
int fmi2Terminate(void *c){(void)c;mark("TERMINATED_MARKER");return 0;}
"#;

struct Run { out: Output, freed: bool, terminated: bool }

fn run_mock(dostep_status: &str, value: &str) -> Run {
    let d = std::env::temp_dir().join(format!("fmi-shutdown-{}-{}", std::process::id(), SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos()));
    fs::create_dir_all(d.join("binaries/linux64")).unwrap();
    fs::write(d.join("mock.c"), MOCK_C.replace("DOSTEP_STATUS", dostep_status).replace("GET_VALUE", value)).unwrap();
    assert!(Command::new("cc").args(["-shared", "-fPIC"]).arg(d.join("mock.c")).arg("-o").arg(d.join("binaries/linux64/Feedthrough.so")).status().unwrap().success());
    let (freed, terminated) = (d.join("freed"), d.join("terminated"));
    let out = Command::new(env!("CARGO_BIN_EXE_fmi2-feedthrough")).arg(&d).env("FREED_MARKER", &freed).env("TERMINATED_MARKER", &terminated).output().unwrap();
    let run = Run { out, freed: freed.exists(), terminated: terminated.exists() };
    fs::remove_dir_all(d).unwrap();
    run
}

#[test]
fn success_terminates_then_frees() {
    let r = run_mock("0", "2.0");
    assert!(r.out.status.success(), "{}", String::from_utf8_lossy(&r.out.stderr));
    assert!(String::from_utf8_lossy(&r.out.stdout).contains("t=1 output=2"));
    assert!(r.terminated && r.freed);
}

#[test]
fn wrong_output_with_ok_statuses_still_terminates() {
    let r = run_mock("0", "3.0");
    assert!(!r.out.status.success());
    assert!(String::from_utf8_lossy(&r.out.stderr).contains("wrong output 3"));
    assert!(r.terminated && r.freed);
}

#[test]
fn error_status_skips_terminate_but_frees() {
    let r = run_mock("3", "2.0");
    assert!(!r.out.status.success());
    assert!(String::from_utf8_lossy(&r.out.stderr).contains("doStep: FMI status 3"));
    assert!(!r.terminated && r.freed);
}

#[test]
fn fatal_status_calls_neither_terminate_nor_free() {
    let r = run_mock("4", "2.0");
    assert!(!r.out.status.success());
    assert!(String::from_utf8_lossy(&r.out.stderr).contains("doStep: FMI status 4"));
    assert!(!r.terminated && !r.freed);
}
