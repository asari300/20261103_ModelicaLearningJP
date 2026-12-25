within ;
package H4Loops "S229 audit controls for L3-3 (MSL 4.1.0)"

  model LoopAdiabaticOneRef "The closed loop of L3-3 (one pressure reference) without the wall heat sink; default system settings"
    replaceable package Medium = Modelica.Media.Water.ConstantPropertyLiquidWater;
    inner Modelica.Fluid.System system;
    Modelica.Fluid.Machines.PrescribedPump pump(
      redeclare package Medium = Medium,
      redeclare function flowCharacteristic = Modelica.Fluid.Machines.BaseClasses.PumpCharacteristics.quadraticFlow(
        V_flow_nominal = {0, 0.010, 0.020}, head_nominal = {20, 14, 0}),
      N_nominal = 1200, N_const = 1200, m_flow_start = 10);
    Modelica.Fluid.Pipes.DynamicPipe pipe(redeclare package Medium = Medium, length = 10, diameter = 0.05, nNodes = 2);
    Modelica.Fluid.Sources.FixedBoundary ref(redeclare package Medium = Medium, nPorts = 1, p = 100000, T = system.T_ambient);
  equation
    connect(pump.port_b, pipe.port_a);
    connect(pipe.port_b, pump.port_a);
    connect(ref.ports[1], pump.port_a);
    annotation(experiment(StopTime = 1));
  end LoopAdiabaticOneRef;


  model LoopAdiabaticSteadyInit "Same as LoopAdiabaticOneRef, but the system asks for a steady initial state"
    extends LoopAdiabaticOneRef(system(energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyStateInitial));
  end LoopAdiabaticSteadyInit;

end H4Loops;
