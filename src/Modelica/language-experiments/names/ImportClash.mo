within ;
package ImportClash
  "Accepted by omc: a qualified import and a local declaration have the same name v (language names, L2-3)"
  package Lib1
    constant Real v = 10;
  end Lib1;

  model Use
    import ImportClash.Lib1.v;
    constant Real v = 2;
    Real y = v;
    Real Iy(start = 0, fixed = true) "integral of y over the 1 s run: its end value is y";
  equation
    der(Iy) = y;
    annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
  end Use;
  annotation(uses(Modelica(version = "4.1.0")));
end ImportClash;
