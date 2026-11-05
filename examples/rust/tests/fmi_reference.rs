use std::process::Command;

#[test]
#[ignore = "requires official reference FMU; set REFERENCE_FMU_DIR"]
fn reference_feedthrough_at_communication_points() {
    let root = std::env::var_os("REFERENCE_FMU_DIR").expect("set REFERENCE_FMU_DIR");
    let root = std::path::PathBuf::from(root);
    assert!(root.join("modelDescription.xml").exists(), "fetch reference FMU as documented first");
    let out = Command::new(env!("CARGO_BIN_EXE_fmi2-feedthrough")).arg(root).output().unwrap();
    assert!(out.status.success(), "{}", String::from_utf8_lossy(&out.stderr));
    assert!(String::from_utf8_lossy(&out.stdout).contains("t=1 output=2"));
}

#[test]
fn missing_fmu_fails_cleanly() {
    let out = Command::new(env!("CARGO_BIN_EXE_fmi2-feedthrough")).arg("/nonexistent-fmu").output().unwrap();
    assert!(!out.status.success());
}

#[test]
fn frees_instance_after_setup_error() {
    use std::{fs, time::{SystemTime, UNIX_EPOCH}};
    let d = std::env::temp_dir().join(format!("fmi-test-{}-{}", std::process::id(), SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos()));
    fs::create_dir_all(d.join("binaries/linux64")).unwrap();
    let source = d.join("mock.c");
    fs::write(&source, r#"
#include <stdio.h>
#include <stdlib.h>
#include <stddef.h>
#include <stdint.h>
void *fmi2Instantiate(const char *n, int t, const char *g, const char *r, const void *cb, int v, int l) { (void)n;(void)t;(void)g;(void)r;(void)cb;(void)v;(void)l; return (void*)1; }
void fmi2FreeInstance(void *p) { (void)p; FILE *f=fopen(getenv("FREED_MARKER"),"w"); if(f){fputs("free",f);fclose(f);} }
int fmi2SetupExperiment(void *c, int td, double t, double start, int sd, double stop) { (void)c;(void)td;(void)t;(void)start;(void)sd;(void)stop;return 3; }
int fmi2EnterInitializationMode(void *c){(void)c;return 0;}
int fmi2ExitInitializationMode(void *c){(void)c;return 0;}
int fmi2SetReal(void *c,const uint32_t *r,size_t n,const double *v){(void)c;(void)r;(void)n;(void)v;return 0;}
int fmi2GetReal(void *c,const uint32_t *r,size_t n,double *v){(void)c;(void)r;(void)n;(void)v;return 0;}
int fmi2DoStep(void *c,double t,double h,int b){(void)c;(void)t;(void)h;(void)b;return 0;}
int fmi2Terminate(void *c){(void)c;return 0;}
"#).unwrap();
    assert!(Command::new("cc").args(["-shared", "-fPIC"]).arg(&source).arg("-o").arg(d.join("binaries/linux64/Feedthrough.so")).status().unwrap().success());
    let marker = d.join("freed");
    let out = Command::new(env!("CARGO_BIN_EXE_fmi2-feedthrough")).arg(&d).env("FREED_MARKER", &marker).output().unwrap();
    assert!(!out.status.success());
    assert!(String::from_utf8_lossy(&out.stderr).contains("setup: FMI status 3"));
    assert_eq!(fs::read_to_string(marker).unwrap(), "free");
    fs::remove_dir_all(d).unwrap();
}
