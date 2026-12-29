within ;
model BlkPBlocks
  "The proportional controller of BlkLimiter without the limiter: Constant, Feedback and Gain only (language events, L3-8)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Kp = 250 "Proportional gain (W/K)";
  parameter Real Tset = 4 "Set point (degC)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Modelica.Blocks.Sources.Constant setpoint(k = Tset);
  Modelica.Blocks.Math.Feedback error;
  Modelica.Blocks.Math.Gain gain(k = Kp);
equation
  connect(setpoint.y, error.u1);
  error.u2 = T;
  connect(error.y, gain.u);
  C * der(T) = gain.y + G * (Tout - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end BlkPBlocks;
