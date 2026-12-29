within ;
package BrokenShadowed
  "Broken on purpose: a component has the name of a package, and the model reads Lib1.v (language names, L2-3)"
  package Lib1
    constant Real v = 10;
  end Lib1;

  model Use
    constant Real Lib1 = 5;
    Real y = Lib1.v "Lib1 is the component here, not the package";
    annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
  end Use;
  annotation(uses(Modelica(version = "4.1.0")));
end BrokenShadowed;
