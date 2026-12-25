within ;
package NominalExperiments "Nominal values and the regularization of zero flow (hvac deep dive L2-6, L2-7, S232). MSL 4.1.0, Buildings 12.1.2"

  model BldSweep "Buildings PressureDrop between two pressure boundaries; the pressure difference sweeps during time = 0..1 (sweep 1: log-spaced dpMax*10^(-6*(1-time)); sweep 2: linear dpMax*(2*time-1))"
    package Medium = Buildings.Media.Water;
    parameter Real mNom = 1 "m_flow_nominal (kg/s)";
    parameter Real dpNom = 10000 "dp_nominal (Pa)";
    parameter Real deltaM = 0.3 "PressureDrop.deltaM";
    parameter Real dpMax = 100000 "End of the sweep (Pa)";
    parameter Integer sweep = 1 "1: log-spaced, 2: linear through zero";
    parameter Boolean fromDp = false annotation(Evaluate = true);
    parameter Real pB = 300000;
    Modelica.Blocks.Sources.RealExpression pIn(y = pB + (if sweep == 1 then dpMax*10^(-6*(1 - time)) else dpMax*(2*time - 1)));
    Buildings.Fluid.Sources.Boundary_pT bouA(redeclare package Medium = Medium, use_p_in = true, nPorts = 1, T = 293.15);
    Buildings.Fluid.Sources.Boundary_pT bouB(redeclare package Medium = Medium, p = pB, nPorts = 1, T = 293.15);
    Buildings.Fluid.FixedResistances.PressureDrop res(redeclare package Medium = Medium, m_flow_nominal = mNom, dp_nominal = dpNom, deltaM = deltaM, from_dp = fromDp);
  equation
    connect(pIn.y, bouA.p_in);
    connect(bouA.ports[1], res.port_a);
    connect(res.port_b, bouB.ports[1]);
    annotation(experiment(StartTime = 0, StopTime = 1));
  end BldSweep;

  model BldSweepFromDp "BldSweep with m_flow = f(dp) (basicFlowFunction_dp) instead of dp = f(m_flow)"
    extends BldSweep(fromDp = true);
  end BldSweepFromDp;

  model OrificeBase "Modelica.Fluid.Fittings.SimpleGenericOrifice between two pressure boundaries; sweep as in BldSweep"
    package Medium = Modelica.Media.Water.ConstantPropertyLiquidWater;
    parameter Real mNom = 0.5 "m_flow_nominal (kg/s)";
    parameter Real dpNom = 5 "dp_nominal (Pa)";
    parameter Real dpMax = 50 "End of the sweep (Pa)";
    parameter Boolean useEps = false annotation(Evaluate = true);
    parameter Integer sweep = 1;
    inner Modelica.Fluid.System system(use_eps_Re = useEps, p_ambient = 300000);
    Modelica.Blocks.Sources.RealExpression pIn(y = system.p_ambient + (if sweep == 1 then dpMax*10^(-6*(1 - time)) else dpMax*(2*time - 1)));
    Modelica.Fluid.Sources.Boundary_pT bouA(redeclare package Medium = Medium, use_p_in = true, nPorts = 1, T = 293.15);
    Modelica.Fluid.Sources.Boundary_pT bouB(redeclare package Medium = Medium, p = system.p_ambient, nPorts = 1, T = 293.15);
    Modelica.Fluid.Fittings.SimpleGenericOrifice orifice(redeclare package Medium = Medium, diameter = 0.05, use_zeta = false, zeta = 1, m_flow_nominal = mNom, dp_nominal = dpNom);
  equation
    connect(pIn.y, bouA.p_in);
    connect(bouA.ports[1], orifice.port_a);
    connect(orifice.port_b, bouB.ports[1]);
    annotation(experiment(StartTime = 0, StopTime = 1));
  end OrificeBase;

  model OrificeClassic "system.use_eps_Re = false: the regularization width is system.dp_small = 1 Pa, whatever the nominal values are"
    extends OrificeBase(useEps = false);
  end OrificeClassic;

  model OrificeEpsRe "system.use_eps_Re = true: the width scales with the nominal values (eps_m_flow*m_flow_nominal)"
    extends OrificeBase(useEps = true);
  end OrificeEpsRe;

  model FunctionProbe "Regularization functions of MSL 4.1.0 and Buildings 12.1.2 on a fixed grid (the values at time 0)"
    parameter Real xs[19] = {-1, -0.3, -0.1, -0.03, -0.01, -0.0075, -0.005, -0.003, -0.001, 0, 0.001, 0.003, 0.005, 0.0075, 0.01, 0.03, 0.1, 0.3, 1};
    Real regRoot[19];
    Real regSquare[19];
    Real regRoot2Sym[19];
    Real regRoot2Asym[19];
    Real regSquare2Sym[19];
    Real regSquare2Asym[19];
    Real regRoot2Yd0[19];
    Real regStep[19];
    Real bldDp[19];
    Real bldM[19];
  equation
    for i in 1:19 loop
      regRoot[i] = Modelica.Fluid.Utilities.regRoot(xs[i], 0.01);
      regSquare[i] = Modelica.Fluid.Utilities.regSquare(xs[i], 0.01);
      regRoot2Sym[i] = Modelica.Fluid.Utilities.regRoot2(xs[i], 0.01, 1, 1);
      regRoot2Asym[i] = Modelica.Fluid.Utilities.regRoot2(xs[i], 0.01, 1, 3);
      regSquare2Sym[i] = Modelica.Fluid.Utilities.regSquare2(xs[i], 0.01, 1, 1);
      regSquare2Asym[i] = Modelica.Fluid.Utilities.regSquare2(xs[i], 0.01, 1, 3);
      regRoot2Yd0[i] = Modelica.Fluid.Utilities.regRoot2(xs[i], 0.01, 1, 1, true, 5);
      regStep[i] = Modelica.Fluid.Utilities.regStep(xs[i], 1, 3, 0.005);
      bldDp[i] = Buildings.Fluid.BaseClasses.FlowModels.basicFlowFunction_dp(xs[i], 1, 0.1);
      bldM[i] = Buildings.Fluid.BaseClasses.FlowModels.basicFlowFunction_m_flow(xs[i], 1, 0.1);
    end for;
    annotation(experiment(StartTime = 0, StopTime = 1));
  end FunctionProbe;

  model ZeroFlowBld "Buildings: a cosine pressure difference drives the flow through zero in a chain boundary A - PressureDrop - MixingVolume (5 kg of water) - PressureDrop - boundary B; hot water (80 degC) at A, cold water (20 degC) at B"
    package Medium = Buildings.Media.Water;
    parameter Real mNom = 1;
    parameter Real dpNom = 5000 "dp_nominal of each of the two resistances (Pa)";
    parameter Real deltaM = 0.3;
    parameter Real amp = 2000 "Amplitude of the pressure difference across the chain (Pa)";
    parameter Real period = 60 "Period (s)";
    parameter Boolean rev = true "allowFlowReversal" annotation(Evaluate = true);
    parameter Real pB = 300000;
    Modelica.Blocks.Sources.RealExpression pIn(y = pB + amp*cos(2*Modelica.Constants.pi*time/period));
    Buildings.Fluid.Sources.Boundary_pT bouA(redeclare package Medium = Medium, use_p_in = true, nPorts = 1, T = 353.15);
    Buildings.Fluid.Sources.Boundary_pT bouB(redeclare package Medium = Medium, p = pB, nPorts = 1, T = 293.15);
    Buildings.Fluid.FixedResistances.PressureDrop res1(redeclare package Medium = Medium, m_flow_nominal = mNom, dp_nominal = dpNom, deltaM = deltaM, allowFlowReversal = rev);
    Buildings.Fluid.FixedResistances.PressureDrop res2(redeclare package Medium = Medium, m_flow_nominal = mNom, dp_nominal = dpNom, deltaM = deltaM, allowFlowReversal = rev);
    Buildings.Fluid.MixingVolumes.MixingVolume vol(redeclare package Medium = Medium, m_flow_nominal = mNom, V = 0.005, nPorts = 2, allowFlowReversal = rev,
      energyDynamics = Modelica.Fluid.Types.Dynamics.FixedInitial, massDynamics = Modelica.Fluid.Types.Dynamics.FixedInitial, T_start = 293.15, p_start = 300000);
  equation
    connect(pIn.y, bouA.p_in);
    connect(bouA.ports[1], res1.port_a);
    connect(res1.port_b, vol.ports[1]);
    connect(vol.ports[2], res2.port_a);
    connect(res2.port_b, bouB.ports[1]);
    annotation(experiment(StartTime = 0, StopTime = 60));
  end ZeroFlowBld;

  model ZeroFlowBldNoRev "ZeroFlowBld with allowFlowReversal = false"
    extends ZeroFlowBld(rev = false);
  end ZeroFlowBldNoRev;

  model ZeroFlowMsl "Modelica.Fluid: the same chain with two SimpleGenericOrifice and a ClosedVolume (default system: m_flow_small = 0.01 kg/s, dp_small = 1 Pa)"
    package Medium = Modelica.Media.Water.ConstantPropertyLiquidWater;
    parameter Real mNom = 1;
    parameter Real dpNom = 5000;
    parameter Real amp = 2000;
    parameter Real period = 60;
    parameter Boolean rev = true annotation(Evaluate = true);
    inner Modelica.Fluid.System system(p_ambient = 300000);
    Modelica.Blocks.Sources.RealExpression pIn(y = system.p_ambient + amp*cos(2*Modelica.Constants.pi*time/period));
    Modelica.Fluid.Sources.Boundary_pT bouA(redeclare package Medium = Medium, use_p_in = true, nPorts = 1, T = 353.15);
    Modelica.Fluid.Sources.Boundary_pT bouB(redeclare package Medium = Medium, p = system.p_ambient, nPorts = 1, T = 293.15);
    Modelica.Fluid.Fittings.SimpleGenericOrifice orifice1(redeclare package Medium = Medium, diameter = 0.05, use_zeta = false, zeta = 1, m_flow_nominal = mNom, dp_nominal = dpNom, allowFlowReversal = rev);
    Modelica.Fluid.Fittings.SimpleGenericOrifice orifice2(redeclare package Medium = Medium, diameter = 0.05, use_zeta = false, zeta = 1, m_flow_nominal = mNom, dp_nominal = dpNom, allowFlowReversal = rev);
    Modelica.Fluid.Vessels.ClosedVolume vol(redeclare package Medium = Medium, V = 0.005, nPorts = 2, use_portsData = false, use_HeatTransfer = false,
      energyDynamics = Modelica.Fluid.Types.Dynamics.FixedInitial, massDynamics = Modelica.Fluid.Types.Dynamics.FixedInitial, T_start = 293.15, p_start = 300000);
  equation
    connect(pIn.y, bouA.p_in);
    connect(bouA.ports[1], orifice1.port_a);
    connect(orifice1.port_b, vol.ports[1]);
    connect(vol.ports[2], orifice2.port_a);
    connect(orifice2.port_b, bouB.ports[1]);
    annotation(experiment(StartTime = 0, StopTime = 60));
  end ZeroFlowMsl;

  model ZeroFlowMslNoRev "ZeroFlowMsl with allowFlowReversal = false"
    extends ZeroFlowMsl(rev = false);
  end ZeroFlowMslNoRev;

  model BareBld "Buildings: one PressureDrop and a static temperature sensor between the boundaries, the cosine pressure difference of ZeroFlowBld (no volume, so no state)"
    package Medium = Buildings.Media.Water;
    parameter Real mNom = 1;
    parameter Real dpNom = 10000;
    parameter Real amp = 2000;
    parameter Real period = 60;
    parameter Boolean rev = true "allowFlowReversal" annotation(Evaluate = true);
    parameter Real pB = 300000;
    Modelica.Blocks.Sources.RealExpression pIn(y = pB + amp*cos(2*Modelica.Constants.pi*time/period));
    Buildings.Fluid.Sources.Boundary_pT bouA(redeclare package Medium = Medium, use_p_in = true, nPorts = 1, T = 353.15);
    Buildings.Fluid.Sources.Boundary_pT bouB(redeclare package Medium = Medium, p = pB, nPorts = 1, T = 293.15);
    Buildings.Fluid.FixedResistances.PressureDrop res(redeclare package Medium = Medium, m_flow_nominal = mNom, dp_nominal = dpNom, allowFlowReversal = rev);
    Buildings.Fluid.Sensors.TemperatureTwoPort sen(redeclare package Medium = Medium, m_flow_nominal = mNom, tau = 0, allowFlowReversal = rev);
  equation
    connect(pIn.y, bouA.p_in);
    connect(bouA.ports[1], res.port_a);
    connect(res.port_b, sen.port_a);
    connect(sen.port_b, bouB.ports[1]);
    annotation(experiment(StartTime = 0, StopTime = 60));
  end BareBld;

  model BareBldNoRev "BareBld with allowFlowReversal = false"
    extends BareBld(rev = false);
  end BareBldNoRev;

  model MixingNearZero "Two inflows (80 degC and 20 degC, flow ratio 2:1) shrink together, 1 kg/s * 10^(-8*time); the exact mixture is 60 degC; a sensor reads inStream of the connection set"
    package Medium = Modelica.Media.Water.ConstantPropertyLiquidWater;
    parameter Real tHot = 353.15;
    parameter Real tCold = 293.15;
    parameter Real ratio = 0.5 "Cold flow / hot flow";
    inner Modelica.Fluid.System system(p_ambient = 300000);
    Modelica.Blocks.Sources.RealExpression mHot(y = 10^(-8*time));
    Modelica.Blocks.Sources.RealExpression mCold(y = ratio*10^(-8*time));
    Modelica.Fluid.Sources.MassFlowSource_T srcHot(redeclare package Medium = Medium, use_m_flow_in = true, nPorts = 1, T = tHot);
    Modelica.Fluid.Sources.MassFlowSource_T srcCold(redeclare package Medium = Medium, use_m_flow_in = true, nPorts = 1, T = tCold);
    Modelica.Fluid.Sources.Boundary_pT sink(redeclare package Medium = Medium, p = system.p_ambient, nPorts = 1, T = 293.15);
    Modelica.Fluid.Fittings.TeeJunctionIdeal junction(redeclare package Medium = Medium);
    Modelica.Fluid.Sensors.Temperature sen(redeclare package Medium = Medium);
  equation
    connect(mHot.y, srcHot.m_flow_in);
    connect(mCold.y, srcCold.m_flow_in);
    connect(srcHot.ports[1], junction.port_1);
    connect(srcCold.ports[1], junction.port_2);
    connect(junction.port_3, sink.ports[1]);
    connect(sen.port, junction.port_3);
    annotation(experiment(StartTime = 0, StopTime = 1));
  end MixingNearZero;

  model FarFromNominal "Buildings HeaterCooler_u (1000 W at m_flow_nominal = 1 kg/s) with an actual flow far below the nominal one"
    package Medium = Buildings.Media.Water;
    parameter Real mFlow = 0.001 "Actual mass flow rate (kg/s)";
    parameter Real mNom = 1 "m_flow_nominal (kg/s)";
    Buildings.Fluid.Sources.MassFlowSource_T src(redeclare package Medium = Medium, m_flow = mFlow, T = 293.15, nPorts = 1);
    Buildings.Fluid.HeatExchangers.HeaterCooler_u hea(redeclare package Medium = Medium, m_flow_nominal = mNom, dp_nominal = 0, Q_flow_nominal = 1000, energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyState);
    Buildings.Fluid.Sources.Boundary_pT sink(redeclare package Medium = Medium, p = 300000, nPorts = 1);
    Modelica.Blocks.Sources.Constant u(k = 1);
    Buildings.Fluid.Sensors.TemperatureTwoPort sen(redeclare package Medium = Medium, m_flow_nominal = mNom, tau = 0);
  equation
    connect(src.ports[1], hea.port_a);
    connect(hea.port_b, sen.port_a);
    connect(sen.port_b, sink.ports[1]);
    connect(u.y, hea.u);
    annotation(experiment(StartTime = 0, StopTime = 1));
  end FarFromNominal;

  model NominalAttribute "A flow with inertia, L*der(m) = dp - R*m*|m|: the attribute nominal of the state m only changes the error tolerance of the solver"
    parameter Real nomM = 1 "nominal of m (kg/s)";
    parameter Real R = 1e8 "Resistance (Pa/(kg/s)^2)";
    parameter Real L = 4e4 "Inertia (Pa s/(kg/s))";
    Real m(start = 0, fixed = true, nominal = nomM) "Mass flow rate (kg/s)";
    Real dp = if time < 30 then 100 else 400 "Driving pressure difference (Pa)";
  equation
    L*der(m) = dp - R*m*abs(m);
    annotation(experiment(StartTime = 0, StopTime = 60));
  end NominalAttribute;

  model NominalAttribute1 "nominal = 1 (the default)"
    extends NominalAttribute(nomM = 1);
  end NominalAttribute1;

  model NominalAttributeRight "nominal = 1e-3 (the size of m)"
    extends NominalAttribute(nomM = 1e-3);
  end NominalAttributeRight;

  model NominalAttributeBig "nominal = 1e3 (a million times the size of m)"
    extends NominalAttribute(nomM = 1e3);
  end NominalAttributeBig;

end NominalExperiments;
