within ;
model ExtAuditSilent
  "S290 audit probe: the Include prototype says int but Modelica passes a Real; the C compiler converts without stopping"
  function trunc "Real in, int in the C prototype"
    input Real x;
    output Real y;
  external "C" y = c_trunc(x)
    annotation(Include = "static double c_trunc(int x) { return (double) x; }");
  end trunc;
  Real y;
equation
  y = trunc(time / 4.0);
  annotation(experiment(StartTime = 0, StopTime = 20, Tolerance = 1e-10, Interval = 1));
end ExtAuditSilent;
