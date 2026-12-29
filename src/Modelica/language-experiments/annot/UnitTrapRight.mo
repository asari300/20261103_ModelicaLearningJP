within ;
model UnitTrapRight
  "The set point is converted to kelvin where the value is written: the room goes to about 294 K, 21 degC (language annot, L2-5)"
  type Temperature = Real(unit = "K", displayUnit = "degC", quantity = "ThermodynamicTemperature", min = 0);
  type HeatCapacity = Real(unit = "J/K");
  type Conductance = Real(unit = "W/K");
  type Power = Real(unit = "W");
  parameter HeatCapacity C = 2e5 "Heat capacity of the room";
  parameter Conductance G = 50 "Conductance to the outside";
  parameter Conductance Kp = 1000 "Gain of the heater: power per kelvin of error";
  parameter Temperature Tout = 273.15 "Outside temperature (0 degC)";
  parameter Temperature Tset = 22 + 273.15 "Set point (22 degC), converted to K in the value";
  Temperature T(start = 273.15, fixed = true) "Room temperature";
  Power Q "Heater power";
equation
  Q = Kp * (Tset - T);
  C * der(T) = Q + G * (Tout - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 2000, Tolerance = 1e-10, Interval = 20));
end UnitTrapRight;
