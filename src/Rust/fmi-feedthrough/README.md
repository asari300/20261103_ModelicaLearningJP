# Rust FMI 2 Co-Simulation

`Cargo.lock` fixes this dependency-free package (no external Rust crates). The `fmi2-feedthrough` binary targets Linux x86_64 and uses `dlopen` plus a C compiler and `ar` for the variadic logger callback. FMI 2 types map to `int`, `uint32_t`, `size_t`, and `double`; the `#[repr(C)]` callback layout follows FMI 2's C struct. The logger is implemented as C variadic function, not an incorrectly fixed Rust function. This only establishes the ABI for the target platform, not Windows or FMI 3. Load only trusted FMUs: native code executes in-process, and the FMU controls its printf format string.

```sh
python3 scripts/fetch_reference_fmu.py
cargo test --manifest-path src/Rust/fmi-feedthrough/Cargo.toml --locked
REFERENCE_FMU_DIR="$PWD/data/cache/fmi-ssp/feedthrough" cargo test --manifest-path src/Rust/fmi-feedthrough/Cargo.toml --locked -- --ignored --nocapture
cargo run --manifest-path src/Rust/fmi-feedthrough/Cargo.toml --bin fmi2-feedthrough -- data/cache/fmi-ssp/feedthrough
```

Expected `t=1 output=2`. The real-FMU test is explicitly ignored by the normal offline run and is selected with `--ignored`; mock/error tests run offline. `Instance` frees before `Library` unloads even when setup or a later call fails; terminate is called only on the successful path. The mock setup-error test checks that free was invoked, not every possible FMU failure state. The example hard-codes the reference FMU GUID and value references and is not a generic importer.

Reference FMUs v0.0.42: BSD 2-Clause, copyright and complete terms in `data/cache/fmi-ssp/reference-fmus-LICENSE.txt` after fetching; see also https://github.com/modelica/Reference-FMUs/blob/v0.0.42/LICENSE.txt. SSP schema v2.0: BSD 2-Clause, `data/cache/fmi-ssp/ssp-schema-LICENSE.txt`; consult the upstream documents for specification licensing separately. This repository's own license is not selected by these notices.
