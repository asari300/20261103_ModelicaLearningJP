// S217 (hvac deep dive L2-2): Buildings.Fluid.HeatExchangers.DryCoilEffectivenessNTU at part load.
// Water side (medium 1) is throttled from 100 % to 10 % of nominal over 900 s (f = 1 - t/1000); the air flow is constant.
// Four coils: air flow 0.8 or 1.2 kg/s, and UA that follows the flow (the Buildings default) or is held constant.
// Needs Buildings 12.1.2 (uses Modelica 4.1.0).  Run by refresh_hvac_hx.py; results go to data/hvac-hx-omc/.
package HxPartLoad
  model Coil
    parameter Modelica.Units.SI.MassFlowRate m_w_nominal = 0.25 "Nominal water flow";
    parameter Modelica.Units.SI.MassFlowRate m_a_nominal "Nominal air flow";
    parameter Boolean flowDependent = true "false: hA of both sides held at the nominal value (UA constant)";
    parameter Real eps_nominal = 0.6 "Effectiveness at the nominal point";
    parameter Modelica.Units.SI.Temperature T_w_in = 353.15 "Water inlet";
    parameter Modelica.Units.SI.Temperature T_a_in = 283.15 "Air inlet";
    package MediumW = Modelica.Media.Water.ConstantPropertyLiquidWater;
    package MediumA = Modelica.Media.Air.SimpleAir;
    Buildings.Fluid.Sources.MassFlowSource_T souW(
      redeclare package Medium = MediumW, use_m_flow_in = true, T = T_w_in, nPorts = 1);
    Buildings.Fluid.Sources.MassFlowSource_T souA(
      redeclare package Medium = MediumA, m_flow = m_a_nominal, T = T_a_in, nPorts = 1);
    Buildings.Fluid.Sources.Boundary_pT sinW(redeclare package Medium = MediumW, p = 101325, nPorts = 1);
    Buildings.Fluid.Sources.Boundary_pT sinA(redeclare package Medium = MediumA, p = 101325, nPorts = 1);
    Buildings.Fluid.HeatExchangers.DryCoilEffectivenessNTU hex(
      redeclare package Medium1 = MediumW,
      redeclare package Medium2 = MediumA,
      m1_flow_nominal = m_w_nominal,
      m2_flow_nominal = m_a_nominal,
      dp1_nominal = 1000,
      dp2_nominal = 100,
      allowFlowReversal1 = false,
      allowFlowReversal2 = false,
      configuration = Buildings.Fluid.Types.HeatExchangerConfiguration.CounterFlow,
      Q_flow_nominal = eps_nominal * min(m_w_nominal * MediumW.cp_const, m_a_nominal * MediumA.cp_const) * (T_w_in - T_a_in),
      T_a1_nominal = T_w_in,
      T_a2_nominal = T_a_in,
      hA(waterSideFlowDependent = flowDependent, airSideFlowDependent = flowDependent));
    Modelica.Blocks.Sources.Ramp flowW(height = -0.9 * m_w_nominal, duration = 900, offset = m_w_nominal);
    Real Q_w "Heat from the water to the air (W)";
    Real eps "Effectiveness";
    Real UA "UA used by the model (W/K)";
    Real m_w "Water flow (kg/s)";
  equation
    connect(flowW.y, souW.m_flow_in);
    connect(souW.ports[1], hex.port_a1);
    connect(hex.port_b1, sinW.ports[1]);
    connect(souA.ports[1], hex.port_a2);
    connect(hex.port_b2, sinA.ports[1]);
    Q_w = -hex.Q1_flow;
    eps = hex.eps;
    UA = hex.UA;
    m_w = hex.m1_flow;
  end Coil;

  model Hx
    Coil a_dep(m_a_nominal = 0.8, flowDependent = true);
    Coil a_const(m_a_nominal = 0.8, flowDependent = false);
    Coil b_dep(m_a_nominal = 1.2, flowDependent = true);
    Coil b_const(m_a_nominal = 1.2, flowDependent = false);
    annotation(experiment(StartTime = 0, StopTime = 900, Interval = 50, Tolerance = 1e-6));
  end Hx;
end HxPartLoad;
