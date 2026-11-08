model ThermalPlant
  parameter Real C(unit="J/K") = 1000;
  parameter Real G(unit="W/K") = 10;
  input Real TEnv(unit="K") = 293.15;
  input Real Q(unit="W") = 0;
  output Real T(unit="K", start=293.15, fixed=true);
equation
  C*der(T) = G*(TEnv - T) + Q;
end ThermalPlant;
