#!/usr/bin/env python3
"""手元の omc で Modelica.Media.Air.MoistAir（MSL 4.1.0）の関数を実行し、結果の表を data/hvac-psychro-omc/ に書き直す（S216、L3-1）。

使い方（リポジトリ直下、omc が PATH にあること）: .venv/bin/python src/Modelica/hvac-experiments/psychro/refresh_psychro_omc.py
- omc を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_hvac_psychro.py）は書いた CSV を読むだけで、omc を呼ばない
- モデルは一時フォルダで simulate し、書き終えたら一時フォルダを消す。コミットするのは data/hvac-psychro-omc/ の CSV・messages.txt・provenance.json
- omc の版と MSL の版は omc に尋ねて provenance.json に書く（教材と CI の固定は 1.27.2。手元はそれより新しい開発版のことがある）
"""
import csv
import datetime
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / 'data/hvac-psychro-omc'
MODELS = ('SweepT', 'SweepPhi', 'SweepP', 'BasePoint', 'WrongX')

# モデルは文字列で持ち、一時フォルダに PsychroProbe.mo として書いて omc に読ませる。
# src/Modelica/ の .mo に MSL のクラス名を書けるのは package.mo だけ（tests/test_ch07_msl_usage.py）。ソルバーの実験（build_models）と同じ作り方
PROBE = '''// S216: 湿り空気の掘り下げ資料 L3-1 の実験用モデル。Modelica.Media.Air.MoistAir（MSL 4.1.0）の関数を、時間 time を掃引の変数にして呼ぶ。
// 教材の package.mo は変えない。結果は refresh_psychro_omc.py が data/hvac-psychro-omc/ に CSV で残す。
package PsychroProbe
  // 温度の掃引。T = 263.15 K（-10 degC）から 1 s ごとに 1 K 上げる（StopTime = 60 s で 50 degC）。相対湿度 phi_set と圧力 p は一定。
  // X_w は MoistAir の X（湿り空気 1 kg あたりの水蒸気の質量分率）。絶対湿度 x_dry は乾き空気 1 kg あたりの量で、X_w/(1-X_w)
  model SweepT
    package Medium = Modelica.Media.Air.MoistAir;
    parameter Real phi_set = 0.5 "relative humidity that sets X";
    parameter Real p = 101325 "pressure in Pa";
    Real T = 263.15 + time "K";
    Real X_w "mass fraction of water per kg of MOIST air";
    Real x_dry "kg of water per kg of DRY air";
    Real phi_back "relativeHumidity(state)";
    Real h_moist "J per kg of MOIST air";
    Real h_dry "J per kg of DRY air = h_moist/(1-X_w)";
    Real psat "saturationPressure(T)";
    Real x_sat "xsaturation(state), per kg of dry air";
    Real X_sat "Xsaturation(state), per kg of moist air";
    Real rho "density(state)";
    Real cp "specificHeatCapacityCp(state), per kg of moist air";
    Real T_dew "saturationTemperature(p_v)";
    Real h_air "enthalpyOfNonCondensingGas(T), J/kg";
    Real h_steam "enthalpyOfCondensingGas(T), J/kg";
    Medium.ThermodynamicState st;
  equation
    X_w = Medium.massFraction_pTphi(p, T, phi_set);
    st = Medium.setState_pTX(p, T, {X_w});
    x_dry = X_w/(1 - X_w);
    phi_back = Medium.relativeHumidity(st);
    h_moist = Medium.specificEnthalpy(st);
    h_dry = h_moist/(1 - X_w);
    psat = Medium.saturationPressure(T);
    x_sat = Medium.xsaturation(st);
    X_sat = Medium.Xsaturation(st);
    rho = Medium.density(st);
    cp = Medium.specificHeatCapacityCp(st);
    T_dew = Medium.saturationTemperature(phi_set*psat);
    h_air = Medium.enthalpyOfNonCondensingGas(T);
    h_steam = Medium.enthalpyOfCondensingGas(T);
    annotation (experiment(StartTime=0, StopTime=60, Interval=1));
  end SweepT;

  // 相対湿度の掃引。phi_set = 0.05 + 0.05 time（StopTime = 19 s で 1.0）。T = 299.15 K（26 degC）、p = 101325 Pa
  model SweepPhi
    package Medium = Modelica.Media.Air.MoistAir;
    parameter Real T = 299.15;
    parameter Real p = 101325;
    Real phi_set = 0.05 + 0.05*time;
    Real X_w;
    Real x_dry;
    Real phi_back;
    Real h_dry;
    Real T_dew;
    Medium.ThermodynamicState st;
  equation
    X_w = Medium.massFraction_pTphi(p, T, phi_set);
    st = Medium.setState_pTX(p, T, {X_w});
    x_dry = X_w/(1 - X_w);
    phi_back = Medium.relativeHumidity(st);
    h_dry = Medium.specificEnthalpy(st)/(1 - X_w);
    T_dew = Medium.saturationTemperature(phi_set*Medium.saturationPressure(T));
    annotation (experiment(StartTime=0, StopTime=19, Interval=1));
  end SweepPhi;

  // 圧力の掃引。p = 101325 - 1000 time（StopTime = 25 s で 76325 Pa）。T = 299.15 K、phi_set = 0.5。Python の標準大気の式とは独立に、同じ p で比べる
  model SweepP
    package Medium = Modelica.Media.Air.MoistAir;
    parameter Real T = 299.15;
    parameter Real phi_set = 0.5;
    Real p = 101325 - 1000*time;
    Real X_w;
    Real x_dry;
    Real phi_back;
    Real h_dry;
    Medium.ThermodynamicState st;
  equation
    X_w = Medium.massFraction_pTphi(p, T, phi_set);
    st = Medium.setState_pTX(p, T, {X_w});
    x_dry = X_w/(1 - X_w);
    phi_back = Medium.relativeHumidity(st);
    h_dry = Medium.specificEnthalpy(st)/(1 - X_w);
    annotation (experiment(StartTime=0, StopTime=25, Interval=1));
  end SweepP;

  // BaseProperties（状態 p、T、Xi を与えると d、h、x_water、phi が出る）。26 degC、50 %、101325 Pa の 1 点。
  // 流体のモデルは、この BaseProperties を通して湿り空気の量を使う（09 章の Medium の使い方と同じ）
  model BasePoint
    package Medium = Modelica.Media.Air.MoistAir;
    Medium.BaseProperties m;
  equation
    m.p = 101325;
    m.T = 299.15;
    m.Xi[1] = Medium.massFraction_pTphi(101325, 299.15, 0.5);
    annotation (experiment(StartTime=0, StopTime=1, Interval=1));
  end BasePoint;

  // 取り違えの実験: X の位置に乾き空気基準の絶対湿度 x をそのまま入れると、相対湿度がどれだけずれるか。
  // x_in は 26 degC、50 % の x（Python の値 0.0104983 を与える）。X_wrong = x_in をそのまま X に入れる。X_right = x_in/(1+x_in)
  // 1e-12*time は、定数として畳み込まれて結果の表から消えるのを避けるための足しで、値は変わらない（1e-12 は x_in の 1e-10 倍）
  model WrongX
    package Medium = Modelica.Media.Air.MoistAir;
    parameter Real x_in = 0.0104983;
    Real x_t = x_in + 1e-12*time;
    Real phi_wrong = Medium.relativeHumidity(Medium.setState_pTX(101325, 299.15, {x_t}));
    Real phi_right = Medium.relativeHumidity(Medium.setState_pTX(101325, 299.15, {x_t/(1 + x_t)}));
    annotation (experiment(StartTime=0, StopTime=1, Interval=1));
  end WrongX;
end PsychroProbe;
'''


def omc_text(omc, mos, cwd):
    done = subprocess.run([omc, str(mos)], cwd=cwd, capture_output=True, text=True, timeout=1200)
    return done.stdout + done.stderr


def read_result(path):
    with Path(path).open(newline='') as f:
        rows = list(csv.reader(f))
    names = rows[0]
    return names, [[float(v) for v in r] for r in rows[1:]]


def main():
    omc = shutil.which('omc')
    if not omc:
        raise SystemExit('omc is not on the PATH')
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix='psychro-omc-'))
    try:
        probe = tmp / 'PsychroProbe.mo'
        probe.write_text(PROBE, encoding='utf-8')
        lines = ['loadModel(Modelica, {"4.1.0"}); getErrorString();', f'loadFile("{probe}"); getErrorString();', f'cd("{tmp}");',
                 'print("OMC_VERSION " + getVersion() + "\\n");', 'print("MSL_VERSION " + getVersion(Modelica) + "\\n");']
        for m in MODELS:
            lines.append(f'print("--- {m}\\n"); res := simulate(PsychroProbe.{m}, outputFormat="csv", fileNamePrefix="{m}"); print(res.resultFile + "\\n"); print(getErrorString());')
        mos = tmp / 'run.mos'
        mos.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        log = omc_text(omc, mos, tmp)
        (OUT / 'messages.txt').write_text(log, encoding='utf-8')
        version = next(l.split(' ', 1)[1] for l in log.splitlines() if l.startswith('OMC_VERSION '))
        msl = next(l.split(' ', 1)[1] for l in log.splitlines() if l.startswith('MSL_VERSION '))
        for m in MODELS:
            path = tmp / f'{m}_res.csv'
            if not path.is_file():
                raise SystemExit(f'no result for {m}\n{log[-3000:]}')
            names, rows = read_result(path)
            with (OUT / f'{m}.csv').open('w', newline='') as f:
                w = csv.writer(f, lineterminator='\n')
                w.writerow(names)
                for r in rows:
                    w.writerow([f'{v:.12g}' for v in r])
        prov = {'omc': version, 'msl': msl, 'date': datetime.date.today().isoformat(), 'command': '.venv/bin/python src/Modelica/hvac-experiments/psychro/refresh_psychro_omc.py',
                'models': {m: f'PsychroProbe.{m}' for m in MODELS}, 'ci_version_not_run': '1.27.2 (not run)', 'note': 'local run, not CI'}
        (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        print(json.dumps(prov, indent=2, ensure_ascii=False))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
