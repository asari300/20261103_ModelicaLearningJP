within ;
package BrokenNotFound
  "Broken on purpose: the model reads a name that no scope declares (language names, L2-3)"
  constant Real v = 1;

  model Use
    Real y = vv "typo of v";
    annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
  end Use;
  annotation(uses(Modelica(version = "4.1.0")));
end BrokenNotFound;
