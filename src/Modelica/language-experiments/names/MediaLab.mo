package MediaLab "S288 (language L2-6): the structure of a Medium of the Media package of the Modelica Standard Library 4.1.0 and four media in one small model"
  // One fluid of 1 kg is heated at the constant pressure p0 by Q: m der(h) = Q.  The same model is run with four media (package Examples).
  // Three Probe instances read h, d and cp at fixed points through ThermodynamicState and the basic functions.  Their integrals over the run
  // (Ih, Id, Icp: the property times the stop time of 100 s) are states, so the value is in the result of every omc version
  // (a variable that only repeats a function of parameters may be left out of the csv of some versions, S258).
  // This is the only file of the names folder that uses the Media package, so tests/test_ch07_msl_usage.py lists it by name (MSL_BY_DESIGN).

  model Probe "Properties of a Medium at one (p, T) point, read with setState_pTX and the basic functions"
    replaceable package Medium = Modelica.Media.Interfaces.PartialMedium;
    parameter Real p = 3e6 "Pressure, Pa";
    parameter Real T = 300 "Temperature, K";
    Medium.ThermodynamicState state = Medium.setState_pTX(p, T, Medium.X_default);
    Real h = Medium.specificEnthalpy(state) "J/kg";
    Real d = Medium.density(state) "kg/m3";
    Real cp = Medium.specificHeatCapacityCp(state) "J/(kg.K)";
    Real Ih(start = 0, fixed = true);
    Real Id(start = 0, fixed = true);
    Real Icp(start = 0, fixed = true);
  equation
    der(Ih) = h;
    der(Id) = d;
    der(Icp) = cp;
  end Probe;

  model Heated "1 kg of a fluid heated at the constant pressure p0, written with Medium.BaseProperties"
    replaceable package Medium = Modelica.Media.Interfaces.PartialMedium;
    parameter Real m = 1 "Mass, kg";
    parameter Real Q = 1000 "Heat flow rate, W";
    parameter Real p0 = 3e6 "Pressure of the fluid, Pa";
    parameter Real T0 = 300 "Initial temperature, K";
    parameter Real T2 = 350 "Temperature of the third probe, K";
    parameter Real h0 = Medium.specificEnthalpy_pTX(p0, T0, Medium.X_default) "Initial specific enthalpy";
    Medium.BaseProperties medium;
    Probe a(redeclare package Medium = Medium, p = 3e6, T = 300);
    Probe b(redeclare package Medium = Medium, p = 80e6, T = 300);
    Probe c(redeclare package Medium = Medium, p = 3e6, T = T2);
  initial equation
    medium.h = h0;
  equation
    medium.p = p0;
    m*der(medium.h) = Q;
  end Heated;

  model HeatedFn "The same heating without BaseProperties: a state h, a ThermodynamicState and the basic functions"
    replaceable package Medium = Modelica.Media.Interfaces.PartialMedium;
    parameter Real m = 1 "Mass, kg";
    parameter Real Q = 1000 "Heat flow rate, W";
    parameter Real p0 = 3e6 "Pressure of the fluid, Pa";
    parameter Real T0 = 300 "Initial temperature, K";
    parameter Real T2 = 350 "Temperature of the third probe, K";
    parameter Real h0 = Medium.specificEnthalpy_pTX(p0, T0, Medium.X_default) "Initial specific enthalpy";
    Real h(start = h0, fixed = true) "Specific enthalpy of the fluid";
    Medium.ThermodynamicState state = Medium.setState_phX(p0, h, Medium.X_default);
    Real T = Medium.temperature(state);
    Real d = Medium.density(state);
    Probe a(redeclare package Medium = Medium, p = 3e6, T = 300);
    Probe b(redeclare package Medium = Medium, p = 80e6, T = 300);
    Probe c(redeclare package Medium = Medium, p = 3e6, T = T2);
  equation
    m*der(h) = Q;
  end HeatedFn;

  package Examples "The four media, each in the same Heated model"

    model WaterConstant "Constant properties"
      extends Heated(redeclare package Medium = Modelica.Media.Water.ConstantPropertyLiquidWater);
      annotation (experiment(StartTime = 0, StopTime = 100, Tolerance = 1e-10, Interval = 1));
    end WaterConstant;

    model GlycolTable "An incompressible medium made from tables (a 2nd degree polynomial fitted to each table)"
      extends Heated(redeclare package Medium = Modelica.Media.Incompressible.Examples.Glycol47);
      annotation (experiment(StartTime = 0, StopTime = 100, Tolerance = 1e-10, Interval = 1));
    end GlycolTable;

    model AirIdeal "An ideal gas (NASA coefficients)"
      extends Heated(redeclare package Medium = Modelica.Media.Air.DryAirNasa);
      annotation (experiment(StartTime = 0, StopTime = 100, Tolerance = 1e-10, Interval = 1));
    end AirIdeal;

    model WaterIF97 "IAPWS-IF97, explicit in p and h"
      extends Heated(redeclare package Medium = Modelica.Media.Water.StandardWater, T2 = 500);
      annotation (experiment(StartTime = 0, StopTime = 100, Tolerance = 1e-10, Interval = 1));
    end WaterIF97;

    model WaterConstantFn "The constant-property water without BaseProperties"
      extends HeatedFn(redeclare package Medium = Modelica.Media.Water.ConstantPropertyLiquidWater);
      annotation (experiment(StartTime = 0, StopTime = 100, Tolerance = 1e-10, Interval = 1));
    end WaterConstantFn;
  end Examples;

  package Broken "Three forms that stop"

    model NoRedeclare "The replaceable Medium is never redeclared: PartialMedium is partial"
      extends Heated;
      annotation (experiment(StartTime = 0, StopTime = 100, Tolerance = 1e-10, Interval = 1));
    end NoRedeclare;

    model WrongXSize "Three mass fractions for a medium of two substances (CombustionAir: N2 and O2)"
      package Medium = Modelica.Media.IdealGases.MixtureGases.CombustionAir;
      Medium.ThermodynamicState state = Medium.setState_pTX(1e5, 300, {0.5, 0.3, 0.2});
      Real d = Medium.density(state);
      annotation (experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 0.1));
    end WrongXSize;

    model OutOfRange "StandardWater at 2500 K, above the 2273.15 K that IF97 covers"
      Probe pt(redeclare package Medium = Modelica.Media.Water.StandardWater, p = 3e6, T = 2500);
      annotation (experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 0.1));
    end OutOfRange;
  end Broken;
end MediaLab;
