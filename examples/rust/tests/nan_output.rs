use std::{fs, process::Command, time::{SystemTime, UNIX_EPOCH}};

#[test]
fn rejects_nan_from_successful_mock_fmu() {
    let d = std::env::temp_dir().join(format!("fmi-nan-{}-{}", std::process::id(), SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos()));
    fs::create_dir_all(d.join("binaries/linux64")).unwrap();
    let original = include_str!("fmi_reference.rs");
    let c = original.split("r#\"").nth(1).unwrap().split("\"#").next().unwrap()
        .replace("#include <stdio.h>", "#include <stdio.h>\n#include <math.h>")
        .replace("return 3;", "return 0;")
        .replace("(void)v;return 0;}\nint fmi2DoStep", "*v=NAN;return 0;}\nint fmi2DoStep");
    fs::write(d.join("mock.c"), c).unwrap();
    assert!(Command::new("cc").args(["-shared", "-fPIC"]).arg(d.join("mock.c")).arg("-o").arg(d.join("binaries/linux64/Feedthrough.so")).status().unwrap().success());
    let out = Command::new(env!("CARGO_BIN_EXE_fmi2-feedthrough")).arg(&d).env("FREED_MARKER", d.join("freed")).output().unwrap();
    assert!(!out.status.success(), "NaN output must fail");
    assert!(String::from_utf8_lossy(&out.stderr).contains("wrong output"));
    fs::remove_dir_all(d).unwrap();
}
