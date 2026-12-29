within ;
model SmStateGraph
  "The same thermostat as two steps and two transitions of Modelica.StateGraph (language events, L3-1)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power when heating (W)";
  parameter Real Tlow = 3 "Idle goes to Heating when the room falls below this (degC)";
  parameter Real Thigh = 6 "Heating goes to Idle when the room rises above this (degC)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Real onTime(start = 0, fixed = true) "Time spent in Heating (s)";
  inner Modelica.StateGraph.StateGraphRoot stateGraphRoot;
  Modelica.StateGraph.InitialStep heating(nIn = 1, nOut = 1) "Heating (the room starts at 0 degC, below Tlow)";
  Modelica.StateGraph.Step idle(nIn = 1, nOut = 1) "Idle";
  Modelica.StateGraph.Transition toIdle(condition = T > Thigh);
  Modelica.StateGraph.Transition toHeating(condition = T < Tlow);
equation
  connect(heating.outPort[1], toIdle.inPort);
  connect(toIdle.outPort, idle.inPort[1]);
  connect(idle.outPort[1], toHeating.inPort);
  connect(toHeating.outPort, heating.inPort[1]);
  C * der(T) = (if heating.active then Q else 0) + G * (Tout - T);
  der(onTime) = if heating.active then 1 else 0;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end SmStateGraph;
