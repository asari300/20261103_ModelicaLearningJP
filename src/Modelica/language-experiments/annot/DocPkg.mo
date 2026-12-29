within ;
package DocPkg "A small package with a User's Guide: the layout of a documented library (language annot, L3-4)"
  package UsersGuide "User's Guide of DocPkg"
    class Overview "What the package is for"
      annotation(
        DocumentationClass = true,
        Documentation(info = "<html><h4>Overview</h4><p>One room with a heater.</p><ul><li>Room: the model</li><li>ReleaseNotes: what changed</li></ul></html>"));
    end Overview;

    class ReleaseNotes "Release notes"
      annotation(
        DocumentationClass = true,
        Documentation(info = "<html><p>Version 1.0 is the first version.</p></html>", revisions = "<html><ul><li><b>2026-12-29</b> first version</li></ul></html>"));
    end ReleaseNotes;
    annotation(DocumentationClass = true);
  end UsersGuide;

  model Room "The room of AnnotPlain, documented in the way of a library"
    parameter Real C = 2e5 "Heat capacity of the room (J/K)";
    parameter Real G = 50 "Conductance to the outside (W/K)";
    parameter Real Tout = 0 "Outside temperature (degC)";
    parameter Real Q = 500 "Heater power (W)";
    Real T(start = 0, fixed = true) "Room temperature (degC)";
    Real Qloss "Heat lost to the outside (W)";
  equation
    C * der(T) = Q - Qloss;
    Qloss = G * (T - Tout);
    annotation(
      Documentation(info = "<html><p>The room of the <a href=\"modelica://DocPkg.UsersGuide.Overview\">overview</a>. It has the quotation marks \"inside\" a sentence.</p><p>Second paragraph.</p></html>",
        revisions = "<html><ul><li>first</li></ul></html>"),
      experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
  end Room;
  annotation(
    version = "1.0",
    uses(Modelica(version = "4.1.0")),
    Documentation(info = "<html><p>Package information. The classes are <b>UsersGuide</b> and <b>Room</b>.</p></html>"));
end DocPkg;
