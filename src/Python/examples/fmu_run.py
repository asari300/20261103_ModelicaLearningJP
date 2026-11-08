"""Run a supplied FMU against a time-series CSV. Never connects to hardware."""
import argparse
import html
from pathlib import Path
import numpy as np
from fmpy import read_csv, simulate_fmu

def main():
    p = argparse.ArgumentParser()
    p.add_argument("fmu"); p.add_argument("input"); p.add_argument("output"); p.add_argument("variable")
    a = p.parse_args()
    signals = read_csv(a.input)
    if len(signals) < 2 or not np.all(np.isfinite(signals["time"])) or np.any(np.diff(signals["time"]) <= 0):
        raise ValueError("input time must contain at least two strictly increasing finite values")
    result = simulate_fmu(a.fmu, fmi_type="CoSimulation", input=signals, start_time=float(signals["time"][0]), stop_time=float(signals["time"][-1]), output=[a.variable])
    values = result[a.variable].astype(float); times = result["time"].astype(float)
    if not np.all(np.isfinite(values)): raise ValueError("non-finite output")
    out=Path(a.output); np.savetxt(out, np.column_stack((times, values)), delimiter=",", header="time,"+a.variable, comments="")
    lo,hi=float(values.min()),float(values.max()); span=hi-lo or 1.0; duration=float(times[-1]-times[0]) or 1.0
    points=" ".join(f"{40+520*(t-times[0])/duration:.2f},{260-220*(v-lo)/span:.2f}" for t,v in zip(times,values))
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="300"><rect width="100%" height="100%" fill="white"/><text x="40" y="20">{html.escape(a.variable)} (range {lo:.4g} to {hi:.4g})</text><polyline fill="none" stroke="blue" points="{points}"/><text x="40" y="290">time (s): {times[0]:g} to {times[-1]:g}</text></svg>'
    out.with_suffix(".svg").write_text(svg, encoding="utf8")
    print(f"{len(result)} rows -> {out}, {out.with_suffix('.svg')}")

if __name__ == "__main__": main()
