within ;
model FlowlessForgot
  "Audit probe (S262): a connector with a potential variable and no flow variable, the connect is forgotten"
  connector Level
    Real h "Potential only, no flow variable";
  end Level;
  model Hold
    parameter Real h0 = 2;
    Level p;
  equation
    p.h = h0;
  end Hold;
  model Use
    Level p;
    Real y;
  equation
    y = 3 * p.h;
  end Use;
  Hold hold;
  Use use;
equation
  annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end FlowlessForgot;
