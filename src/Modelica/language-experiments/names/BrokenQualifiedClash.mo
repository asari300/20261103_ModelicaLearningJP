within ;
package BrokenQualifiedClash
  "Broken on purpose: two qualified imports have the same import name v (language names, L2-3)"
  package Lib1
    constant Real v = 10;
  end Lib1;

  package Lib2
    constant Real v = 20;
  end Lib2;

  model Use
    import BrokenQualifiedClash.Lib1.v;
    import BrokenQualifiedClash.Lib2.v;
    Real y = v;
    annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
  end Use;
  annotation(uses(Modelica(version = "4.1.0")));
end BrokenQualifiedClash;
