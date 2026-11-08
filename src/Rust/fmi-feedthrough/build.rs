use std::{env, path::PathBuf, process::Command};
fn main() {
    let out = PathBuf::from(env::var_os("OUT_DIR").unwrap());
    assert!(Command::new("cc").args(["-c", "src/fmi_callbacks.c", "-o"]).arg(out.join("callbacks.o")).status().unwrap().success());
    assert!(Command::new("ar").arg("crs").arg(out.join("libcallbacks.a")).arg(out.join("callbacks.o")).status().unwrap().success());
    println!("cargo:rustc-link-search=native={}", out.display());
    println!("cargo:rustc-link-lib=static=callbacks");
    println!("cargo:rerun-if-changed=src/fmi_callbacks.c");
}
