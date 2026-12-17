package ExtraExperiments
  "Models of the optimization deep dive pages L1-15 and L3-11 (S160): sensitivities through a component hierarchy and through events, and the variability of exported parameters."

  model Flat
    "The 1R1C room of chapter 33 with the parameters at the top level (the reference of L3-3)"
    parameter Real C = 1e6;
    parameter Real G = 100;
    parameter Real Tout = 5;
    parameter Real Q = 1500;
    Real T(start = 5, fixed = true);
  equation
    C*der(T) = G*(Tout - T) + Q;
  end Flat;

  model Wall
    parameter Real C = 1e6;
    parameter Real G = 100;
    input Real Tout;
    input Real Q;
    Real T(start = 5, fixed = true);
  equation
    C*der(T) = G*(Tout - T) + Q;
  end Wall;

  model Passed
    "The same room as a component: the top level parameters are passed down by modifiers"
    parameter Real C = 1e6;
    parameter Real G = 100;
    parameter Real Tout = 5;
    parameter Real Q = 1500;
    Wall wall(C = C, G = G, Tout = Tout, Q = Q);
    Real T = wall.T;
  end Passed;

  model Inner
    "The same room as a component: C and G are set inside the component only (wall.C, wall.G)"
    parameter Real Tout = 5;
    parameter Real Q = 1500;
    Wall wall(C = 1e6, G = 100, Tout = Tout, Q = Q);
    Real T = wall.T;
  end Inner;

  model Thermostat
    "On / off heater between Tlow and Thigh: the state has events"
    parameter Real C = 1e6;
    parameter Real G = 100;
    parameter Real Tout = 5;
    parameter Real Qmax = 3000;
    parameter Real Tlow = 20;
    parameter Real Thigh = 21;
    Real T(start = 20.5, fixed = true);
    Boolean on(start = true, fixed = true);
  equation
    C*der(T) = G*(Tout - T) + (if on then Qmax else 0);
    when T > Thigh then
      on = false;
    elsewhen T < Tlow then
      on = true;
    end when;
  end Thermostat;

  model TunableProbe
    "Parameters written in the ways that a modeller can: which variability does the FMU export?"
    parameter Real C(unit = "J/K") = 1000;
    parameter Real G(unit = "W/K") = 10;
    parameter Real Gx(unit = "W/K") = 10 annotation(Evaluate = false);
    parameter Real G2 = 2*G "depends on a parameter";
    parameter Real Gy(fixed = false) "free initial value";
    parameter Integer n = 2;
    input Real TEnv(unit = "K") = 293.15;
    input Real Q(unit = "W") = 0;
    output Real T(unit = "K", start = 293.15, fixed = true);
  initial equation
    Gy = G + 1;
  equation
    C*der(T) = (G + Gx + G2 + Gy)*(TEnv - T)/4 + Q;
  end TunableProbe;
end ExtraExperiments;
