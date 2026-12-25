within ;
package StorageExperiments "Buildings.Fluid.Storage.Stratified and StratifiedEnhanced as a discharge, standby and temperature-inversion case (hvac deep dive L2-11, L3-5, S230). Buildings 12.1.2"

  model Case "Tank of 1 m3 and 1.5 m with 0.1 m of insulation. Cold water enters at the bottom (port b) at m_flow, hot water leaves at the top (port a). Heat leaves through the insulation to TAmb"
    package Medium = Buildings.Media.Water;
    parameter Integer nSeg(min = 4) = 10 "Number of segments (segment 1 is the top)";
    parameter Real m_flow(unit = "kg/s") = 0.25 "Mass flow rate of the source at port b (0: standby or inversion case)";
    parameter Modelica.Units.SI.Temperature TTop = 333.15 "Start temperature of the upper nTop segments";
    parameter Modelica.Units.SI.Temperature TBot = 333.15 "Start temperature of the other segments";
    parameter Integer nTop(min = 0) = nSeg "Number of segments, counted from the top, that start at TTop";
    parameter Modelica.Units.SI.Temperature TIn = 293.15 "Temperature of the water that enters";
    parameter Modelica.Units.SI.Temperature TAmb = 293.15 "Temperature outside the insulation";
    parameter Modelica.Units.SI.Time tauB = 1 "tau of the buoyancy model (Buildings default 1 s)";
    replaceable Buildings.Fluid.Storage.Stratified tan constrainedby Buildings.Fluid.Storage.BaseClasses.PartialStratified(
      redeclare package Medium = Medium,
      m_flow_nominal = 0.25, VTan = 1, hTan = 1.5, dIns = 0.1, kIns = 0.04,
      nSeg = nSeg, tau = tauB,
      TFlu_start = {if i <= nTop then TTop else TBot for i in 1:nSeg});
    Buildings.Fluid.Sources.MassFlowSource_T src(redeclare package Medium = Medium, nPorts = 1, m_flow = m_flow, T = TIn);
    Buildings.Fluid.Sources.Boundary_pT sink(redeclare package Medium = Medium, nPorts = 1, p = 300000, T = TIn);
    Modelica.Thermal.HeatTransfer.Sources.FixedTemperature amb(T = TAmb);
  equation
    connect(src.ports[1], tan.port_b);
    connect(sink.ports[1], tan.port_a);
    connect(amb.port, tan.heaPorSid);
    connect(amb.port, tan.heaPorTop);
    connect(amb.port, tan.heaPorBot);
    annotation(experiment(StopTime = 5400, Interval = 10, Tolerance = 1e-8));
  end Case;

  model Case10 = Case(nSeg = 10);
  model Case20 = Case(nSeg = 20);
  model Case40 = Case(nSeg = 40);
  model Enh10 = Case(nSeg = 10, redeclare Buildings.Fluid.Storage.StratifiedEnhanced tan);
  model Enh20 = Case(nSeg = 20, redeclare Buildings.Fluid.Storage.StratifiedEnhanced tan);

end StorageExperiments;
