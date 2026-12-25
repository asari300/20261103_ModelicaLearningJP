within ;
package NetworkExperiments "Parallel branches, a valve in series with a pipe, and closed loops with and without a pressure reference (hvac deep dive L2-4, L2-5, L3-3, S226). MSL 4.1.0"

  partial model PartialBranches "Three parallel 50 mm pipes of 10, 20 and 40 m; branch 1 has a valve (linear characteristic, 20 kPa at 6 kg/s full open)"
    replaceable package Medium = Modelica.Media.Water.ConstantPropertyLiquidWater;
    parameter Real x = 1 "Opening of the valve in branch 1";
    inner Modelica.Fluid.System system;
    Modelica.Blocks.Sources.Constant opening(k = x);
    Modelica.Fluid.Valves.ValveIncompressible valve(
      redeclare package Medium = Medium,
      CvData = Modelica.Fluid.Types.CvTypes.OpPoint, dp_nominal = 20000, m_flow_nominal = 6, rho_nominal = 995.586);
    Modelica.Fluid.Pipes.StaticPipe pipe1(redeclare package Medium = Medium, length = 10, diameter = 0.05);
    Modelica.Fluid.Pipes.StaticPipe pipe2(redeclare package Medium = Medium, length = 20, diameter = 0.05);
    Modelica.Fluid.Pipes.StaticPipe pipe3(redeclare package Medium = Medium, length = 40, diameter = 0.05);
    Modelica.Fluid.Sources.FixedBoundary sink(redeclare package Medium = Medium, nPorts = 3, p = system.p_ambient, T = system.T_ambient);
  equation
    connect(opening.y, valve.opening);
    connect(valve.port_b, pipe1.port_a);
    connect(pipe1.port_b, sink.ports[1]);
    connect(pipe2.port_b, sink.ports[2]);
    connect(pipe3.port_b, sink.ports[3]);
  end PartialBranches;

  model BranchesPressure "The three branches between two pressure boundaries (dpSet across them)"
    extends PartialBranches;
    parameter Real dpSet = 42400 "Pressure difference of the source (Pa)";
    Modelica.Fluid.Sources.FixedBoundary source(redeclare package Medium = Medium, nPorts = 3, p = system.p_ambient + dpSet, T = system.T_ambient);
  equation
    connect(source.ports[1], valve.port_a);
    connect(source.ports[2], pipe2.port_a);
    connect(source.ports[3], pipe3.port_a);
    annotation(experiment(StopTime = 1));
  end BranchesPressure;

  model BranchesPump "The three branches behind the pump of L1-4 (3-point curve, 1200 rpm nominal)"
    extends PartialBranches;
    parameter Real N(unit = "rev/min") = 1200 "Pump speed";
    Modelica.Fluid.Sources.FixedBoundary source(redeclare package Medium = Medium, nPorts = 1, p = system.p_ambient, T = system.T_ambient);
    Modelica.Fluid.Machines.PrescribedPump pump(
      redeclare package Medium = Medium,
      redeclare function flowCharacteristic = Modelica.Fluid.Machines.BaseClasses.PumpCharacteristics.quadraticFlow(
        V_flow_nominal = {0, 0.010, 0.020}, head_nominal = {20, 14, 0}),
      N_nominal = 1200, N_const = N, m_flow_start = 10);
  equation
    connect(source.ports[1], pump.port_a);
    connect(pump.port_b, valve.port_a);
    connect(pump.port_b, pipe2.port_a);
    connect(pump.port_b, pipe3.port_a);
    annotation(experiment(StopTime = 1));
  end BranchesPump;

  model ValveSeries "Equal-percentage valve (rangeability 50) in series with a pipe of `len` m between two pressure boundaries"
    replaceable package Medium = Modelica.Media.Water.ConstantPropertyLiquidWater;
    parameter Real x = 1 "Opening";
    parameter Modelica.Units.SI.Length len = 10 "Pipe length";
    parameter Real dpSet = 100000 "Pressure difference across valve and pipe (Pa)";
    inner Modelica.Fluid.System system;
    Modelica.Blocks.Sources.Constant opening(k = x);
    Modelica.Fluid.Sources.FixedBoundary source(redeclare package Medium = Medium, nPorts = 1, p = system.p_ambient + dpSet, T = system.T_ambient);
    Modelica.Fluid.Valves.ValveIncompressible valve(
      redeclare package Medium = Medium,
      redeclare function valveCharacteristic = Modelica.Fluid.Valves.BaseClasses.ValveCharacteristics.equalPercentage(rangeability = 50, delta = 0.01),
      CvData = Modelica.Fluid.Types.CvTypes.OpPoint, dp_nominal = 20000, m_flow_nominal = 6, rho_nominal = 995.586);
    Modelica.Fluid.Pipes.StaticPipe pipe(redeclare package Medium = Medium, length = len, diameter = 0.05);
    Modelica.Fluid.Sources.FixedBoundary sink(redeclare package Medium = Medium, nPorts = 1, p = system.p_ambient, T = system.T_ambient);
  equation
    connect(opening.y, valve.opening);
    connect(source.ports[1], valve.port_a);
    connect(valve.port_b, pipe.port_a);
    connect(pipe.port_b, sink.ports[1]);
    annotation(experiment(StopTime = 1));
  end ValveSeries;

  partial model PartialLoop "A pump and the 10 m, 50 mm pipe of chapter 09 in a closed loop (water of constant density)"
    replaceable package Medium = Modelica.Media.Water.ConstantPropertyLiquidWater;
    inner Modelica.Fluid.System system;
    Modelica.Fluid.Machines.PrescribedPump pump(
      redeclare package Medium = Medium,
      redeclare function flowCharacteristic = Modelica.Fluid.Machines.BaseClasses.PumpCharacteristics.quadraticFlow(
        V_flow_nominal = {0, 0.010, 0.020}, head_nominal = {20, 14, 0}),
      N_nominal = 1200, N_const = 1200, m_flow_start = 10);
    // The pump's energy balance is steady-state (Machines.mo), so a closed loop needs a heat sink: the pipe holds the water at the ambient temperature.
    Modelica.Fluid.Pipes.DynamicPipe pipe(
      redeclare package Medium = Medium, length = 10, diameter = 0.05, nNodes = 2, use_HeatTransfer = true,
      redeclare model HeatTransfer = Modelica.Fluid.Pipes.BaseClasses.HeatTransfer.IdealFlowHeatTransfer);
    Modelica.Thermal.HeatTransfer.Sources.FixedTemperature wall(T = system.T_ambient);
  equation
    connect(pump.port_b, pipe.port_a);
    connect(pipe.port_b, pump.port_a);
    connect(wall.port, pipe.heatPorts[1]);
    connect(wall.port, pipe.heatPorts[2]);
  end PartialLoop;

  model LoopNoReference "No boundary anywhere: the closed loop has no pressure reference"
    extends PartialLoop;
    annotation(experiment(StopTime = 1));
  end LoopNoReference;

  model LoopOneReference "One pressure boundary at the pump inlet (pRef)"
    extends PartialLoop;
    parameter Real pRef = 100000 "Reference pressure (Pa)";
    Modelica.Fluid.Sources.FixedBoundary ref(redeclare package Medium = Medium, nPorts = 1, p = pRef, T = system.T_ambient);
  equation
    connect(ref.ports[1], pump.port_a);
    annotation(experiment(StopTime = 1));
  end LoopOneReference;

  model LoopOneReferenceOutlet "One pressure boundary at the pump outlet (pRef)"
    extends PartialLoop;
    parameter Real pRef = 100000 "Reference pressure (Pa)";
    Modelica.Fluid.Sources.FixedBoundary ref(redeclare package Medium = Medium, nPorts = 1, p = pRef, T = system.T_ambient);
  equation
    connect(ref.ports[1], pump.port_b);
    annotation(experiment(StopTime = 1));
  end LoopOneReferenceOutlet;

  model LoopTwoReferences "Two pressure boundaries, at the pump inlet (p1) and at the pump outlet (p2)"
    extends PartialLoop;
    parameter Real p1 = 100000 "Pressure at the pump inlet (Pa)";
    parameter Real p2 = 100000 "Pressure at the pump outlet (Pa)";
    Modelica.Fluid.Sources.FixedBoundary ref1(redeclare package Medium = Medium, nPorts = 1, p = p1, T = system.T_ambient);
    Modelica.Fluid.Sources.FixedBoundary ref2(redeclare package Medium = Medium, nPorts = 1, p = p2, T = system.T_ambient);
  equation
    connect(ref1.ports[1], pump.port_a);
    connect(ref2.ports[1], pump.port_b);
    annotation(experiment(StopTime = 1));
  end LoopTwoReferences;

  model LoopTwoReferencesSameNode "Two pressure boundaries with different pressures on the same node (the pump inlet)"
    extends PartialLoop;
    Modelica.Fluid.Sources.FixedBoundary ref1(redeclare package Medium = Medium, nPorts = 1, p = 100000, T = system.T_ambient);
    Modelica.Fluid.Sources.FixedBoundary ref2(redeclare package Medium = Medium, nPorts = 1, p = 200000, T = system.T_ambient);
  equation
    connect(ref1.ports[1], pump.port_a);
    connect(ref2.ports[1], pump.port_a);
    annotation(experiment(StopTime = 1));
  end LoopTwoReferencesSameNode;

  model WaterState "IF97 water (Modelica.Media.Water.StandardWater): density at (p, T) and saturation pressure at T"
    package Medium = Modelica.Media.Water.StandardWater;
    parameter Real p = 300000 "Pressure (Pa)";
    parameter Real T = 293.15 "Temperature (K)";
    Real d = Medium.density_pT(p, T);
    Real pSat = Medium.saturationPressure(T);
    annotation(experiment(StopTime = 1));
  end WaterState;

end NetworkExperiments;
