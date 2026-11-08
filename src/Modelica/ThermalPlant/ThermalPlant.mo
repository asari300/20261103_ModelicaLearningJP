model ThermalPlant
  parameter Real C(unit="J/K") = 1000;
  parameter Real G(unit="W/K") = 10;
  parameter Real T0(unit="K") = 293.15 "initial temperature; FMU users set this (the start of T is not settable in the OpenModelica FMU, S016)";
  input Real TEnv(unit="K") = 293.15;
  input Real Q(unit="W") = 0;
  output Real T(unit="K", start=T0, fixed=true);
equation
  C*der(T) = G*(TEnv - T) + Q;
end ThermalPlant;
