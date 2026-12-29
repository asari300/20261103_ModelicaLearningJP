"""Names (language L2-3 and L2-4, S257): the values that the omc models of src/Modelica/language-experiments/names/ are checked against.

Standard library only.  Two kinds of exact quantity:

- L2-3 (NameLab): every model reads a name that is declared in several places, and the value of the variable says which declaration was found
  (1 in the package, 2 in the model, 3 through extends, 10 in Lib1, 20 in Lib2).  The values are integers, so they are exact.
- L2-4 (InnerLab): a room of thermal capacity C = 1e5 J/K is joined by a wall of conductance k G to a site temperature Tout and starts at 0:
  T(t) = Tout (1 - exp(-k G t / C)).  `site` (inner/outer) and the wall (replaceable) decide which Tout, G and k the room has.
"""
import math

C = 1e5            # J/K, the capacity of every room in InnerLab
G = 50.0           # W/K, the conductance of the default wall (the default of Layer)
T_END = 10000.0    # s, StopTime of the InnerLab models (the time constant of the default wall is 2000 s)
K_INSULATED = 0.5  # the factor of the Insulated wall


def room_exact(t, tout, g=G, k=1.0):
    """Temperature of a room at time t (s) that starts at 0, with outside temperature `tout`, wall conductance g and wall factor k."""
    return tout * (1.0 - math.exp(-k * g * t / C))


def room_error(result, column, tout, g=G, k=1.0):
    """Largest |T - exact| over every row of the omc result (not only the last one)."""
    return max(abs(v - room_exact(t, tout, g, k)) for t, v in zip(result['time'], result[column]))


def time_constant(g=G, k=1.0):
    return C / (k * g)


def state_of(variable):
    """The column that carries the value of `variable`: a state `I<variable>` with der(I) = variable over the 1 s run.  A variable that is bound only to a constant may be left out of the result csv by some versions (S258), a state is always there."""
    return 'I' + variable


# L2-3: model -> ({variable: value}, (equations, variables)).  The names of the models are the classes in NameLab.mo
LOOKUP = {
    'NameLab.Examples.FromEnclosing': ({'y': 1.0}, (2, 2)),
    'NameLab.Examples.FromLocal': ({'y': 2.0}, (2, 2)),
    'NameLab.Examples.FromInherited': ({'y': 3.0}, (2, 2)),
    'NameLab.Examples.ImportQualified': ({'y': 10.0}, (2, 2)),
    'NameLab.Examples.ImportRenamed': ({'y': 20.0}, (2, 2)),
    'NameLab.Examples.ImportUnqualified': ({'y': 10.0}, (2, 2)),
    'NameLab.Examples.QualifiedBeatsUnqualified': ({'y': 20.0, 'z': 11.0}, (4, 4)),
    'NameLab.Examples.LocalBeatsUnqualified': ({'y': 2.0}, (2, 2)),
    'NameLab.Examples.ImportNotInherited': ({'yp': 10.0, 'yc': 1.0}, (4, 4)),
    'NameLab.Examples.LeadingDot': ({'y': 10.0, 'z': 5.0}, (4, 4)),
    'NameLab.Sealed.WithImport': ({'y': 1.0}, (2, 2)),
    'NameLab.Sealed.WithDot': ({'y': 1.0}, (2, 2)),
}

# The two models whose result depends on a feature that an older omc may not have, so CI does not require them (the value is checked when a result comes out)
LOOKUP_VERSION_DEPENDENT = {
    'NameLab.Examples.ImportMulti': ({'y': 41.0}, (2, 2)),                 # import NameLab.Lib2.{v, w};  y = v + w
    'ImportClash.Use': ({'y': 2.0}, (2, 2)),                               # omc accepts a qualified import and a local declaration with the same name; the local one is read
}

# L2-4: model -> ([(column, Tout, g, k)], (equations, variables)).  The exact solution is room_exact
INNER = {
    'InnerLab.Nested': ([('roomA.T', 10.0, G, 1.0), ('annex.room.T', 20.0, G, 1.0)], (8, 8)),
    'InnerLab.SubtypeInner': ([('room.T', 10.0, G, 1.0)], (4, 4)),
    'InnerLab.InnerStructural': ([('room.T', 10.0, G, 1.0)], (4, 4)),
    'InnerLab.Redeclared': ([('roomA.T', 10.0, G, 1.0), ('roomB.T', 10.0, G, K_INSULATED)], (8, 8)),
    'InnerLab.EachWall': ([('rooms[1].T', 10.0, G, K_INSULATED), ('rooms[2].T', 10.0, G, K_INSULATED)], (8, 8)),
}

# Not required by CI: inner outer, the automatically added inner, and the modifiers kept or lost at a redeclaration.  The value is checked when a result comes out
INNER_VERSION_DEPENDENT = {
    'InnerLab.InnerOuterBare': ([('zone.room.T', 0.0, G, 1.0)], (4, 4)),                      # the inner part of an unmodified inner outer is a new Site with Tout = 0
    'InnerLab.InnerOuterOffset': ([('zone.room.T', 15.0, G, 1.0)], (4, 4)),                   # Tout = site.Tout + 5 = 15
    'NoInner.Use': ([('room.T', 0.0, G, 1.0)], (4, 4)),                                        # omc adds an inner Site (Tout = 0) and warns
    'InnerLab.DeclModifier': ([('room.T', 10.0, G, K_INSULATED)], (4, 4)),                    # G = 80 of the declaration is lost: G = 50
    'InnerLab.ConstrModifier': ([('room.T', 10.0, 80.0, K_INSULATED)], (4, 4)),               # G = 80 of the constrainedby clause is kept
}

# Broken models: the model name -> a key phrase of the diagnostic of omc 1.28.0-dev.beta.2 (the record data/language-names/diag.json).  CI only needs "no result and ok is false"
BROKEN = {
    'BrokenNotFound.Use': 'not found in scope',
    'BrokenAmbiguous.Use': 'several unqualified import',
    'BrokenQualifiedClash.Use': 'Qualified import name',
    'BrokenEncapsulated.Sealed.Use': 'not found in scope',
    'BrokenShadowed.Use': 'not found in scope',
    'BrokenOuterMod.Use': 'found on outer element',
    'BrokenInnerType.Use': 'not found in scope',
    'BrokenRedeclareType.Use': 'not found in scope',
    'BrokenConstrainedAccess.Use': 'not found in scope',
    'BrokenEachOrder.Use': 'No viable alternative',
}

# A broken model that one version lets through: omc 1.28.0-dev.beta.2 stops a redeclare of a final replaceable ("Redeclaration of final component wall is not allowed."),
# omc 1.27.2 does not (the check and the simulation pass, no diagnostic).  model -> (key phrase of 1.28.0-dev.beta.2, (column, Tout, g, k) of the room if the redeclare took effect).
# CI does not require "no result"; when a result comes out its last value is recorded, not required (unknown whether 1.27.2 replaced the wall or ignored the redeclare)
BROKEN_VERSION_DEPENDENT = {
    'BrokenFinalRedeclare.Use': ('Redeclaration of final component', ('room.T', 10.0, G, K_INSULATED)),
}

# every broken model with its key phrase of the record
BROKEN_ANY = {**BROKEN, **{m: key for m, (key, _) in BROKEN_VERSION_DEPENDENT.items()}}

# Accepted although a reader may expect an error: not required by CI.  model -> (column, value)
ACCEPTED = {
    'BrokenConstrainedAccess.UseInsulated': ('IkShown', 0.5),     # room.wall.k is read when the wall is Insulated; with the default Plain wall it is an error (BrokenConstrainedAccess.Use)
}
