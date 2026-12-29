within ;
model UnitTrapWrong
  "The set point is written 22 and meant as 22 degC, but the type is kelvin: the room is driven to about 34 K (language annot, L2-5)"
  type Temperature = Real(unit = "K", displayUnit = "degC", quantity = "ThermodynamicTemperature", min = 0);
  type HeatCapacity = Real(unit = "J/K");
  type Conductance = Real(unit = "W/K");
  type Power = Real(unit = "W");
  parameter HeatCapacity C = 2e5 "Heat capacity of the room";
  parameter Conductance G = 50 "Conductance to the outside";
  parameter Conductance Kp = 1000 "Gain of the heater: power per kelvin of error";
  parameter Temperature Tout = 273.15 "Outside temperature (0 degC)";
  parameter Temperature Tset = 22 "Set point: 22 was meant as degC, but the value is read in K";
  Temperature T(start = 273.15, fixed = true) "Room temperature";
  Power Q "Heater power";
equation
  Q = Kp * (Tset - T);
  C * der(T) = Q + G * (Tout - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 2000, Tolerance = 1e-10, Interval = 20));
end UnitTrapWrong;
