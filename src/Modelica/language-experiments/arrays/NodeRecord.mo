within ;
model NodeRecord
  "A record variable, a record equation and a function that returns a record: one record equation counts as one scalar equation per field (language arrays, L1-2)"
  record Node "Temperature and heat flux of one node"
    Real T(unit = "degC") "Temperature";
    Real q(unit = "W/m2") "Heat flux";
  end Node;
  function midpoint "Mean temperature and the steady flux through a layer"
    input Real k "W/(m.K)";
    input Real d "m";
    input Real Tin "degC";
    input Real Tout "degC";
    output Node n;
  algorithm
    n.T := (Tin + Tout) / 2;
    n.q := k / d * (Tin - Tout);
  end midpoint;
  parameter Real k = 1.4;
  parameter Real d = 0.1;
  Node a "A record variable: two scalar variables";
equation
  a = midpoint(k, d, 20, 0);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end NodeRecord;
