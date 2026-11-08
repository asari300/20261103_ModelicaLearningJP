import importlib.util
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('foam_field', ROOT / 'src/Python/openfoam/field_adapter.py')
m = importlib.util.module_from_spec(spec)

class FieldTests(unittest.TestCase):
    def test_exchange_conserves_and_preserves_other_patch(self):
        spec.loader.exec_module(m)
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(ROOT / 'src/OpenFOAM/fixtures/synthetic-field', Path(d) / 'case')
            case = Path(d) / 'case'
            before = (case / '5/T').read_text()
            result = m.exchange(case, '5/wallHeatFlux', '5/T', patch='cold', areas=[2, 3], area_unit='m2', step=0, time_s=5, dt_s=5, temperature_k=300, capacity_j_k=100)
            self.assertEqual((result['power_w'], result['external_energy_j'], result['cfd_energy_j'], result['temperature_k']), (-80, -400, 400, 296))
            after = (case / '5/T').read_text()
            self.assertEqual(after, before.replace('value uniform 300;', 'value uniform 296;'))

    def test_uniform_flux_and_rejections(self):
        spec.loader.exec_module(m)
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(ROOT / 'src/OpenFOAM/fixtures/synthetic-field', Path(d) / 'case')
            case = Path(d) / 'case'; flux = case / '5/wallHeatFlux'; target = case / '5/T'
            original = flux.read_text(); before = target.read_text()
            kwargs = dict(patch='cold', areas=[2, 3], area_unit='m2', step=0, time_s=5, dt_s=5, temperature_k=300, capacity_j_k=100)
            def call(): return m.exchange(case, '5/wallHeatFlux', '5/T', **kwargs)
            for invalid in ['value nonuniform List<scalar> 3 (10 20);', 'value nonuniform List<scalar> 2 (10 NaN);', 'value uniform 1; value uniform 2;', 'value uniform 1; } cold { value uniform 1;', 'value uniform 1; /* unclosed']:
                flux.write_text(original.replace('value nonuniform List<scalar> 2 (10 20);', invalid))
                with self.assertRaises(ValueError): call()
                self.assertEqual(target.read_text(), before)
            for bad in [original.replace('location "5"', 'location "4"'), original.replace('[1 0 -3 0 0 0 0]', '[0 0 0 0 0 0 0]'), original.replace('format ascii', 'format binary')]:
                flux.write_text(bad)
                with self.assertRaises(ValueError): call()
                self.assertEqual(target.read_text(), before)
            flux.write_text(original.replace('value nonuniform List<scalar> 2 (10 20);', 'value uniform -10;'))
            for key, value in [('patch', 'cold hot'), ('step', 1), ('time_s', 4), ('dt_s', 0), ('area_unit', 'cm2'), ('areas', [float('nan')])]:
                old = kwargs[key]; kwargs[key] = value
                with self.assertRaises(ValueError): call()
                kwargs[key] = old
            with self.assertRaises(ValueError): m.exchange(case, '../outside', '5/T', **kwargs)
            with tempfile.TemporaryDirectory() as outside:
                (case / 'escape').symlink_to(outside, target_is_directory=True)
                (Path(outside) / 'wallHeatFlux').write_text(flux.read_text())  # exists, so only the escape is rejected
                with self.assertRaises(ValueError): m.exchange(case, 'escape/wallHeatFlux', '5/T', **kwargs)
            kwargs['areas'] = [2, -3]
            with self.assertRaises(ValueError): call()
            kwargs['areas'] = [2, 3]
            result = call()
            self.assertEqual(result['power_w'], 50)
            self.assertEqual(result['temperature_k'], 302.5)

    def test_dt_sweep_constant_flux_and_uncoupled_difference(self):
        spec.loader.exec_module(m)
        for dt in (1, .5, .25):
            with tempfile.TemporaryDirectory() as d:
                case = Path(d); temperature = 300
                base = (ROOT / 'src/OpenFOAM/fixtures/synthetic-field/5/T').read_text()
                flux = (ROOT / 'src/OpenFOAM/fixtures/synthetic-field/5/wallHeatFlux').read_text()
                for step in range(int(5/dt)):
                    name = format((step+1)*dt, 'g'); folder = case/name; folder.mkdir()
                    (folder/'T').write_text(base.replace('location "5"', 'location "%s"' % name).replace('value uniform 300;', 'value uniform %s;' % temperature))
                    (folder/'wallHeatFlux').write_text(flux.replace('location "5"', 'location "%s"' % name))
                    result = m.exchange(case, name+'/wallHeatFlux', name+'/T', patch='cold', areas=[2, 3], area_unit='m2', step=step, time_s=(step+1)*dt, dt_s=dt, temperature_k=temperature, capacity_j_k=100)
                    temperature = result['temperature_k']
                self.assertAlmostEqual(temperature, 296)
                self.assertAlmostEqual(temperature - 300, -4)  # fixed-temperature standalone reference

    def test_driver_reports_missing_solver_without_creating_case(self):
        import subprocess, sys, os
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / 'copy'
            env = dict(os.environ, PATH='')
            result = subprocess.run([sys.executable, str(ROOT / 'src/Python/openfoam/run_field.py'), str(target)], capture_output=True, text=True, env=env)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('foamRun', result.stderr)
            self.assertFalse(target.exists())

if __name__ == '__main__': unittest.main()
