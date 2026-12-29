within ;
package BrokenEncapsulated
  "Broken on purpose: a model in an encapsulated package reads a constant of the package around it (language names, L2-3)"
  constant Real v = 1;

  encapsulated package Sealed
    model Use
      Real y = v "v is declared in BrokenEncapsulated, outside the encapsulated Sealed";
      annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
    end Use;
  end Sealed;
  annotation(uses(Modelica(version = "4.1.0")));
end BrokenEncapsulated;
