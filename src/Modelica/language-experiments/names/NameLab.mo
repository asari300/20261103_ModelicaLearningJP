within ;
package NameLab
  "Same names put in several places, to see which declaration a name finds (language names, L2-3). v = 1 here, 10 in Lib1, 20 in Lib2, 3 in Parent, 2 in a model"
  constant Real v = 1 "the value of v in the package NameLab itself";

  package Lib1
    constant Real v = 10;
    constant Real w = 11;
  end Lib1;

  package Lib2
    constant Real v = 20;
    constant Real w = 21;
  end Lib2;

  model Parent
    constant Real v = 3 "v found through extends";
  end Parent;

  model ParentWithImport
    import NameLab.Lib1.v;
    Real yp = v "v is Lib1.v here";
  end ParentWithImport;

  encapsulated package Sealed
    "An encapsulated package: a name is not looked up outside it, except the predefined types"
    model WithImport
      import NameLab.v;
      Real y = v;
      annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
    end WithImport;

    model WithDot
      Real y = .NameLab.v;
      annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
    end WithDot;
  end Sealed;

  package Examples
    model FromEnclosing
      "v is not declared here and not in Examples: found in NameLab, two scopes up"
      Real y = v;
      annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
    end FromEnclosing;

    model FromLocal
      constant Real v = 2;
      Real y = v;
      annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
    end FromLocal;

    model FromInherited
      extends NameLab.Parent;
      Real y = v;
      annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
    end FromInherited;

    model ImportQualified
      import NameLab.Lib1.v;
      Real y = v;
      annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
    end ImportQualified;

    model ImportRenamed
      import L = NameLab.Lib2;
      Real y = L.v;
      annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
    end ImportRenamed;

    model ImportUnqualified
      import NameLab.Lib1.*;
      Real y = v;
      annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
    end ImportUnqualified;

    model ImportMulti
      import NameLab.Lib2.{v, w};
      Real y = v + w;
      annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
    end ImportMulti;

    model QualifiedBeatsUnqualified
      import NameLab.Lib1.*;
      import NameLab.Lib2.v;
      Real y = v "qualified import of Lib2.v";
      Real z = w "w only comes from the unqualified import of Lib1";
      annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
    end QualifiedBeatsUnqualified;

    model LocalBeatsUnqualified
      import NameLab.Lib1.*;
      constant Real v = 2;
      Real y = v;
      annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
    end LocalBeatsUnqualified;

    model ImportNotInherited
      extends NameLab.ParentWithImport;
      Real yc = v "the import of ParentWithImport is not inherited: v is the one of NameLab";
      annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
    end ImportNotInherited;

    model LeadingDot
      constant Real Lib1 = 5 "a component that has the name of a package";
      Real y = .NameLab.Lib1.v "the dot at the front starts at the top level";
      Real z = Lib1;
      annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
    end LeadingDot;
  end Examples;
  annotation(uses(Modelica(version = "4.1.0")));
end NameLab;
