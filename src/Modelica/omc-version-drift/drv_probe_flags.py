"""Scratch driver (S196): run a few solver flags on the RC / Stiff2 executables and keep the complete logs
(refresh_solver_om only keeps the parsed numbers). Logs go to argv[1]/<tag>.log."""
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(sys.argv[1])  # 作業用のコピーの根（src/ と data/ をコピーした所）
sys.path.insert(0, str(HERE / 'src/Modelica/solver-experiments'))
sys.path.insert(0, str(HERE / 'src/Python/figures'))
import refresh_solver_om as som  # noqa: E402

out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
omc = shutil.which('omc')
CASES = [('RC', ['-s=dassl']), ('RC', []), ('RC', ['-s=auto']), ('RC', ['-s=rungekutta']), ('RC', ['-s=symSolver']), ('RC', ['-s=qss']),
         ('RC', ['-s=optimization']), ('RC', ['-s=euler']), ('RC', ['-s=cvode']), ('Stiff2', ['-s=dassl', '-jacobian=numerical']),
         ('Stiff2', ['-s=dassl', '-jacobian=nonsense']), ('Stiff2', ['-s=dassl', '-jacobian=coloredSymbolical']), ('RC', ['-s=ida'])]
with tempfile.TemporaryDirectory() as tmp:
    folders = som.build_models(omc, tmp)
    for i, (model, flags) in enumerate(CASES):
        info, log = som.run_exe(folders['default'], model, flags, f'p{i}')
        tag = f'{model}_{"_".join(f.strip("-").replace("=", "-") for f in flags) or "noflag"}'
        (out / f'{tag}.log').write_text(log, encoding='utf-8')
        print(tag, info['completed'], info['steps'], info['note'])
