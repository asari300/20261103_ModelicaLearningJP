within ;
model ExtInterp
  "RC room whose outside temperature and heater power are read from the table of L2-11 by a C function that takes arrays and their size, next to the same interpolation in Modelica (language data, L3-3)"
  function interpC "Linear interpolation in the table (x, y) at u, computed in C; the size of x is passed as size_t"
    input Real x[:] "Abscissas, increasing";
    input Real y[size(x, 1)] "Ordinates";
    input Real u "Where to read";
    output Real v "Interpolated value";
  external "C" v = ext_interp(x, y, size(x, 1), u)
    annotation(Include = "#include <stddef.h>
static double ext_interp(const double *x, const double *y, size_t n, double u)
{
  size_t i = 0;
  if (u <= x[0]) return y[0];
  if (u >= x[n - 1]) return y[n - 1];
  while (u > x[i + 1]) i++;
  return y[i] + (y[i + 1] - y[i]) * (u - x[i]) / (x[i + 1] - x[i]);
}");
  end interpC;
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
  Real Tout = interpC(tt, ta, time) "Outside temperature read in C (degC)";
  Real Q = interpC(tt, tq, time) "Heater power read in C (W)";
  Real ToutMo = interpMo(tt, ta, time) "Outside temperature read in Modelica (degC)";
  Real QMo = interpMo(tt, tq, time) "Heater power read in Modelica (W)";
  Real T(start = 10, fixed = true) "Room temperature, table read in C (degC)";
  Real Tmo(start = 10, fixed = true) "Room temperature, table read in Modelica (degC)";
equation
  C * der(T) = Q + G * (Tout - T);
  C * der(Tmo) = QMo + G * (ToutMo - Tmo);
  annotation(
    experiment(StartTime = 0, StopTime = 18000, Tolerance = 1e-10, Interval = 100));
end ExtInterp;
