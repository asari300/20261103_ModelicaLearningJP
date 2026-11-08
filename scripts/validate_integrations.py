"""Run only local integration tests, then Rust unit tests."""
import subprocess
import sys
commands = [[sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_integration*.py", "-v"], ["cargo", "test", "--locked", "--manifest-path", "src/Rust/fmi-feedthrough/Cargo.toml"]]
for command in commands:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, check=True)
