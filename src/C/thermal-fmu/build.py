"""Build a local Linux x86-64 FMI 2 CS archive without extracting archives."""
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]

def main():
    if (platform.system(), platform.machine()) != ('Linux', 'x86_64'):
        raise SystemExit('Only Linux x86_64 ABI is supported')
    # Optional argument: output path (tests build into a temp dir).
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'data/cache/thermal-native/ThermalNative.fmu'
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp) / 'ThermalNative.so'
        subprocess.run(['cc', '-std=c11', '-O2', '-fPIC', '-shared', '-I', str(HERE / 'include'), str(HERE / 'thermal.c'), '-lm', '-o', str(binary)], check=True)
        with ZipFile(dest, 'w', ZIP_DEFLATED) as z:
            z.write(HERE / 'modelDescription.xml', 'modelDescription.xml')
            z.write(binary, 'binaries/linux64/ThermalNative.so')
            # Include the upstream license in the binary distribution.
            z.write(HERE / 'include/fmi2Functions.h', 'documentation/fmi2Functions.h')
    print(dest)

if __name__ == '__main__': main()
