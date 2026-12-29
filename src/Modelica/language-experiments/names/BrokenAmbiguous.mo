within ;
package BrokenAmbiguous
  "Broken on purpose: two unqualified imports bring in the name v (language names, L2-3)"
  package Lib1
    constant Real v = 10;
  end Lib1;

  package Lib2
    constant Real v = 20;
  end Lib2;

  model Use
    import BrokenAmbiguous.Lib1.*;
    import BrokenAmbiguous.Lib2.*;
    Real y = v;
    annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
  end Use;
  annotation(uses(Modelica(version = "4.1.0")));
end BrokenAmbiguous;
