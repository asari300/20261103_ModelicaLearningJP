within ;
model BrokenRecordHalf
  "Broken on purpose: a record variable of two fields gets one equation for one field (language arrays, L1-2)"
  record Node "Temperature and heat flux of one node"
    Real T(unit = "degC") "Temperature";
    Real q(unit = "W/m2") "Heat flux";
  end Node;
  Node a;
equation
  a.T = 10;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end BrokenRecordHalf;
