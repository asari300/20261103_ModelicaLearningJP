within ;
model TableRoom
  "Room whose outside temperature and heater power are read from a time table, MSL CombiTimeTable (language data, L2-11)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real T0 = 10 "Room temperature at the start (degC)";
  parameter Real table[:, :] = [0, 10, 0; 1, 4, 600; 2, 8, 600; 3, 8, 0; 4, 0, 0; 5, 6, 300] "Hour, outside temperature (degC), heater power (W): a synthetic table";
  parameter Boolean tableOnFile = false "Read the table from a file";
  parameter String tableName = "NoName" "Name of the table in a text or MAT file";
  parameter String fileName = "NoName" "File of the table";
  parameter Integer nHeaderLines = 0 "Header lines of a CSV file to skip";
  parameter Integer columns[:] = {2, 3} "Columns of the table that are the two outputs";
  parameter Modelica.Blocks.Types.Smoothness smoothness = Modelica.Blocks.Types.Smoothness.LinearSegments "Interpolation";
  parameter Modelica.Blocks.Types.Extrapolation extrapolation = Modelica.Blocks.Types.Extrapolation.LastTwoPoints "Outside the table";
  parameter Modelica.Blocks.Types.TimeEvents timeEvents = Modelica.Blocks.Types.TimeEvents.Always "Time events at the rows";
  parameter Real timeScale = 3600 "Seconds in one unit of the first column";
  parameter Real startTime = 0 "Before this time the outputs are the offset (0)";
  parameter Real shiftTime = startTime "The first row is at this time";
  Modelica.Blocks.Sources.CombiTimeTable tab(table = table, tableOnFile = tableOnFile, tableName = tableName, fileName = fileName, nHeaderLines = nHeaderLines,
    columns = columns, smoothness = smoothness, extrapolation = extrapolation, timeEvents = timeEvents, timeScale = timeScale,
    startTime = startTime, shiftTime = shiftTime, verboseRead = false);
  Real T(start = T0, fixed = true) "Room temperature (degC)";
  Real Tout = tab.y[1] "Outside temperature (degC)";
  Real Q = tab.y[2] "Heater power (W)";
equation
  C * der(T) = Q + G * (Tout - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 18000, Tolerance = 1e-10, Interval = 100));
end TableRoom;
