within ;
package PumpFanExperiments "Pump on the 10 m, 50 mm pipe of chapter 09 (hvac deep dive L3-2, S218). MSL 4.1.0"

  model PumpPipe "PrescribedPump with the 3-point quadratic head curve of L1-4 on the pipe of chapter 09"
    replaceable package Medium = Modelica.Media.Water.ConstantPropertyLiquidWater;
    parameter Real N(unit="rev/min") = 1200 "Pump speed";
    parameter Modelica.Units.SI.Length height = 0 "Height of the pipe outlet over its inlet (static head)";
    parameter Integer nPar = 1 "Pumps in parallel";
    inner Modelica.Fluid.System system;
    Modelica.Fluid.Sources.FixedBoundary source(redeclare package Medium = Medium, nPorts = 1, p = system.p_ambient, T = system.T_ambient);
    Modelica.Fluid.Machines.PrescribedPump pump(
      redeclare package Medium = Medium,
      redeclare function flowCharacteristic = Modelica.Fluid.Machines.BaseClasses.PumpCharacteristics.quadraticFlow(
        V_flow_nominal = {0, 0.010, 0.020}, head_nominal = {20, 14, 0}),
      N_nominal = 1200, N_const = N, nParallel = nPar, m_flow_start = 10);
    Modelica.Fluid.Pipes.StaticPipe pipe(redeclare package Medium = Medium, length = 10, diameter = 0.05, height_ab = height);
    Modelica.Fluid.Sources.FixedBoundary sink(redeclare package Medium = Medium, nPorts = 1, p = system.p_ambient, T = system.T_ambient);
  equation
    connect(source.ports[1], pump.port_a);
    connect(pump.port_b, pipe.port_a);
    connect(pipe.port_b, sink.ports[1]);
    annotation(experiment(StopTime = 1));
  end PumpPipe;

  model PumpPipePar "Two of the same pumps in parallel"
    extends PumpPipe(nPar = 2);
    annotation(experiment(StopTime = 1));
  end PumpPipePar;

end PumpFanExperiments;
