within ;
model LinRoom2
  "Two rooms joined by a wall: the heater is in the living room, the output is the bedroom; the states are declared living first, bedroom second (language analysis, L1-6)"
  parameter Real C1 = 1e6 "Heat capacity of the living room (J/K)";
  parameter Real C2 = 5e5 "Heat capacity of the bedroom (J/K)";
  parameter Real G1 = 100 "Living room to outside (W/K)";
  parameter Real G2 = 60 "Bedroom to outside (W/K)";
  parameter Real Gw = 200 "Wall between the rooms (W/K)";
  parameter Real Qmax = 3000 "Heat at u = 1 (W)";
  input Real u(start = 0.5) "Heater of the living room, 0 to 1";
  output Real y "Bedroom temperature minus outside temperature (K)";
  Real Tliving(start = 0, fixed = true) "Living room minus outside (K)";
  Real Tbedroom(start = 0, fixed = true) "Bedroom minus outside (K)";
equation
  C1 * der(Tliving) = Qmax * u - G1 * Tliving - Gw * (Tliving - Tbedroom);
  C2 * der(Tbedroom) = -G2 * Tbedroom + Gw * (Tliving - Tbedroom);
  y = Tbedroom;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end LinRoom2;
