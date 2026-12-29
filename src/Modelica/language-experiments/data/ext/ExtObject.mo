within ;
model ExtObject
  "RC room whose table is held by an ExternalObject: the constructor copies the table into memory it allocates, the destructor frees it, and C counts the evaluations (language data, L3-3)"
  class ExtTab "A table kept by C between calls"
    extends ExternalObject;
    function constructor "Allocate and fill the table"
      input Real x[:];
      input Real y[size(x, 1)];
      output ExtTab tab;
    external "C" tab = ext_tab_new(x, y, size(x, 1))
      annotation(Include = "#include <stdlib.h>
#include <stddef.h>
#include \"ModelicaUtilities.h\"
typedef struct { size_t n; double *x; double *y; long calls; } ExtTabData;
static void *ext_tab_new(const double *x, const double *y, size_t n)
{
  size_t i;
  ExtTabData *t = (ExtTabData *) malloc(sizeof(ExtTabData));
  if (t == NULL) ModelicaError(\"ext_tab_new: out of memory\");
  t->x = (double *) malloc(2 * n * sizeof(double));
  if (t->x == NULL) { free(t); ModelicaError(\"ext_tab_new: out of memory\"); }
  t->y = t->x + n;
  t->n = n;
  t->calls = 0;
  for (i = 0; i < n; i++) { t->x[i] = x[i]; t->y[i] = y[i]; }
  ModelicaFormatMessage(\"ext_tab_new: %d points\\n\", (int) n);
  return t;
}
static void ext_tab_free(void *p)
{
  ExtTabData *t = (ExtTabData *) p;
  if (t == NULL) return;
  ModelicaFormatMessage(\"ext_tab_free: %ld evaluations\\n\", t->calls);
  free(t->x);
  free(t);
}
static double ext_tab_eval(void *p, double u)
{
  ExtTabData *t = (ExtTabData *) p;
  size_t i = 0;
  t->calls++;
  if (u <= t->x[0]) return t->y[0];
  if (u >= t->x[t->n - 1]) return t->y[t->n - 1];
  while (u > t->x[i + 1]) i++;
  return t->y[i] + (t->y[i + 1] - t->y[i]) * (u - t->x[i]) / (t->x[i + 1] - t->x[i]);
}");
    end constructor;
    function destructor "Free the table"
      input ExtTab tab;
    external "C" ext_tab_free(tab)
      annotation(Include = "/* defined with the constructor */");
    end destructor;
  end ExtTab;
  function readTab "Read the table kept by C at u"
    input ExtTab tab;
    input Real u;
    output Real v;
  external "C" v = ext_tab_eval(tab, u)
    annotation(Include = "/* defined with the constructor */");
  end readTab;
  function interpMo "The same interpolation, written in Modelica"
    input Real x[:];
    input Real y[size(x, 1)];
    input Real u;
    output Real v;
  protected
    Integer n = size(x, 1);
    Integer i = 1;
  algorithm
    if u <= x[1] then
      v := y[1];
    elseif u >= x[n] then
      v := y[n];
    else
      while u > x[i + 1] loop
        i := i + 1;
      end while;
      v := y[i] + (y[i + 1] - y[i]) * (u - x[i]) / (x[i + 1] - x[i]);
    end if;
  end interpMo;
  constant Real tt[6] = {0, 3600, 7200, 10800, 14400, 18000} "Times of the table (s)";
  constant Real ta[6] = {10, 4, 8, 8, 0, 6} "Outside temperature (degC)";
  constant Real tq[6] = {0, 600, 600, 0, 0, 300} "Heater power (W)";
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  ExtTab outside = ExtTab(tt, ta) "Outside temperature table (kept by C)";
  ExtTab heater = ExtTab(tt, tq) "Heater power table (kept by C)";
  Real Tout = readTab(outside, time) "Outside temperature read in C (degC)";
  Real Q = readTab(heater, time) "Heater power read in C (W)";
  Real ToutMo = interpMo(tt, ta, time) "Outside temperature read in Modelica (degC)";
  Real QMo = interpMo(tt, tq, time) "Heater power read in Modelica (W)";
  Real T(start = 10, fixed = true) "Room temperature, tables kept by C (degC)";
  Real Tmo(start = 10, fixed = true) "Room temperature, tables read in Modelica (degC)";
equation
  C * der(T) = Q + G * (Tout - T);
  C * der(Tmo) = QMo + G * (ToutMo - Tmo);
  annotation(
    experiment(StartTime = 0, StopTime = 18000, Tolerance = 1e-10, Interval = 100));
end ExtObject;
