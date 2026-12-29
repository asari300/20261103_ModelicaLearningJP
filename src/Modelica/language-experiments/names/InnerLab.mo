within ;
package InnerLab
  "A site condition put once with inner and read by rooms with outer, and a wall that can be replaced (language names, L2-4)"
  model Site "Outside condition of a building"
    parameter Real Tout = 0 "Outside temperature (K above the start value of the rooms)";
  end Site;

  model SiteWithWind
    "A subtype of Site: it has everything Site has, and a wind speed"
    extends Site;
    parameter Real wind = 3 "m/s";
  end SiteWithWind;

  partial model Layer "Constraining type of a wall: the heat flow Q for the two temperatures"
    parameter Real G = 50 "W/K";
    input Real Ta;
    input Real Tb;
    Real Q;
  end Layer;

  model Plain
    extends Layer;
  equation
    Q = G * (Ta - Tb);
  end Plain;

  model Insulated
    extends Layer;
    parameter Real k = 0.5 "Factor of the insulation";
  equation
    Q = k * G * (Ta - Tb);
  end Insulated;

  model Room "One thermal capacity between the room and the site"
    outer Site site;
    parameter Real C = 1e5 "J/K";
    replaceable Plain wall constrainedby Layer;
    Real T(start = 0, fixed = true);
  equation
    wall.Ta = T;
    wall.Tb = site.Tout;
    C * der(T) = -wall.Q;
  end Room;

  model Annex "A part of the building that has its own site condition"
    inner Site site(Tout = 20);
    Room room;
  end Annex;

  model Zone "Gets the site of the building and passes a new one to its room: inner outer without a modification"
    inner outer Site site;
    Room room;
  end Zone;

  model ZoneOffset "Passes a site that is 5 K warmer than the one it gets: the modification applies to the inner part only"
    inner outer Site site(Tout = site.Tout + 5);
    Room room;
  end ZoneOffset;

  model Nested
    "roomA reads the inner of Nested (Tout = 10), annex.room reads the inner of Annex (Tout = 20, the nearer one)"
    inner Site site(Tout = 10);
    Room roomA;
    Annex annex;
    annotation(experiment(StartTime = 0, StopTime = 10000, Tolerance = 1e-10, Interval = 100));
  end Nested;

  model InnerOuterBare
    "zone.room reads zone.site, a new Site with the default Tout = 0, not the inner of InnerOuterBare"
    inner Site site(Tout = 10);
    Zone zone;
    annotation(experiment(StartTime = 0, StopTime = 10000, Tolerance = 1e-10, Interval = 100));
  end InnerOuterBare;

  model InnerOuterOffset
    "zone.room reads zone.site, whose Tout is the outer one (10) plus 5"
    inner Site site(Tout = 10);
    ZoneOffset zone;
    annotation(experiment(StartTime = 0, StopTime = 10000, Tolerance = 1e-10, Interval = 100));
  end InnerOuterOffset;

  model Weather "Does not extend Site, but has the same elements as Site (a subtype, because the type of a class is its elements)"
    parameter Real Tout = 0;
  end Weather;

  model InnerStructural
    "The inner has the type Weather, which does not extend Site but has the same elements"
    inner Weather site(Tout = 10);
    Room room;
    annotation(experiment(StartTime = 0, StopTime = 10000, Tolerance = 1e-10, Interval = 100));
  end InnerStructural;

  model SubtypeInner
    "The inner has the type SiteWithWind, a subtype of the outer's type Site"
    inner SiteWithWind site(Tout = 10);
    Room room;
    annotation(experiment(StartTime = 0, StopTime = 10000, Tolerance = 1e-10, Interval = 100));
  end SubtypeInner;

  model Redeclared
    "The wall of roomB is replaced by Insulated (k = 0.5), the wall of roomA is the default Plain"
    inner Site site(Tout = 10);
    Room roomA;
    Room roomB(redeclare Insulated wall);
    annotation(experiment(StartTime = 0, StopTime = 10000, Tolerance = 1e-10, Interval = 100));
  end Redeclared;

  model RoomDecl "The modifier G = 80 is in the declaration of the replaceable wall"
    outer Site site;
    parameter Real C = 1e5 "J/K";
    replaceable Plain wall(G = 80) constrainedby Layer;
    Real T(start = 0, fixed = true);
  equation
    wall.Ta = T;
    wall.Tb = site.Tout;
    C * der(T) = -wall.Q;
  end RoomDecl;

  model RoomConstr "The modifier G = 80 is in the constrainedby clause"
    outer Site site;
    parameter Real C = 1e5 "J/K";
    replaceable Plain wall constrainedby Layer(G = 80);
    Real T(start = 0, fixed = true);
  equation
    wall.Ta = T;
    wall.Tb = site.Tout;
    C * der(T) = -wall.Q;
  end RoomConstr;

  model DeclModifier
    "G = 80 is in the declaration of the wall, so the redeclared Insulated wall has G = 50 (the default of Layer)"
    inner Site site(Tout = 10);
    RoomDecl room(redeclare Insulated wall);
    annotation(experiment(StartTime = 0, StopTime = 10000, Tolerance = 1e-10, Interval = 100));
  end DeclModifier;

  model ConstrModifier
    "G = 80 is in the constrainedby clause, so the redeclared Insulated wall keeps it"
    inner Site site(Tout = 10);
    RoomConstr room(redeclare Insulated wall);
    annotation(experiment(StartTime = 0, StopTime = 10000, Tolerance = 1e-10, Interval = 100));
  end ConstrModifier;

  model EachWall
    "Two rooms in an array: redeclare each applies the redeclaration to every element"
    inner Site site(Tout = 10);
    Room rooms[2](redeclare each Insulated wall);
    annotation(experiment(StartTime = 0, StopTime = 10000, Tolerance = 1e-10, Interval = 100));
  end EachWall;
  annotation(uses(Modelica(version = "4.1.0")));
end InnerLab;
