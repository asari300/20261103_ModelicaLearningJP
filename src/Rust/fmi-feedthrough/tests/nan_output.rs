use std::{fs, process::Command, time::{SystemTime, UNIX_EPOCH}};

// The mock FMU is written out in full here (not derived from another test's source), so
// the NaN path cannot silently stop being exercised.
const MOCK_C: &str = r#"
#include <stddef.h>
#include <stdint.h>
#include <math.h>
void *fmi2Instantiate(const char *n, int t, const char *g, const char *r, const void *cb, int v, int l) { (void)n;(void)t;(void)g;(void)r;(void)cb;(void)v;(void)l; return (void*)1; }
void fmi2FreeInstance(void *p) { (void)p; }
int fmi2SetupExperiment(void *c, int td, double t, double start, int sd, double stop) { (void)c;(void)td;(void)t;(void)start;(void)sd;(void)stop;return 0; }
int fmi2EnterInitializationMode(void *c){(void)c;return 0;}
int fmi2ExitInitializationMode(void *c){(void)c;return 0;}
int fmi2SetReal(void *c,const uint32_t *r,size_t n,const double *v){(void)c;(void)r;(void)n;(void)v;return 0;}
int fmi2GetReal(void *c,const uint32_t *r,size_t n,double *v){(void)c;(void)r;(void)n;*v=NAN;return 0;}
int fmi2DoStep(void *c,double t,double h,int b){(void)c;(void)t;(void)h;(void)b;return 0;}
int fmi2Terminate(void *c){(void)c;return 0;}
"#;

#[test]
fn rejects_nan_from_successful_mock_fmu() {
    let d = std::env::temp_dir().join(format!("fmi-nan-{}-{}", std::process::id(), SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos()));
    fs::create_dir_all(d.join("binaries/linux64")).unwrap();
    fs::write(d.join("mock.c"), MOCK_C).unwrap();
    assert!(Command::new("cc").args(["-shared", "-fPIC"]).arg(d.join("mock.c")).arg("-o").arg(d.join("binaries/linux64/Feedthrough.so")).status().unwrap().success());
    let out = Command::new(env!("CARGO_BIN_EXE_fmi2-feedthrough")).arg(&d).output().unwrap();
    let stderr = String::from_utf8_lossy(&out.stderr);
    assert!(!out.status.success(), "NaN output must fail");
    assert!(stderr.contains("wrong output NaN"), "expected the NaN itself to be reported, got: {stderr}");
    fs::remove_dir_all(d).unwrap();
}
