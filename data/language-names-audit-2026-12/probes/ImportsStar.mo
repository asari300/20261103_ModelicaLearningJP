within ;
package ImportsStar
  "Audit probe: two unqualified imports bring v; one model does not read v, one reads it; two qualified imports with the same name and no use"
  package Lib1
    constant Real v = 10;
    constant Real w = 11;
  end Lib1;

  package Lib2
    constant Real v = 20;
    constant Real x = 21;
  end Lib2;

  model StarUnused
    import ImportsStar.Lib1.*;
    import ImportsStar.Lib2.*;
    Real y = w "w and x are different names; v is never read";
    annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
  end StarUnused;

  model StarUsed
    import ImportsStar.Lib1.*;
    import ImportsStar.Lib2.*;
    Real y = v;
    annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
  end StarUsed;

  model QualifiedUnused
    import ImportsStar.Lib1.v;
    import ImportsStar.Lib2.v;
    Real y = 1 "v is never read";
    annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
  end QualifiedUnused;
end ImportsStar;
