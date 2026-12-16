// S131: ThermalPlant と同じ式で、experiment 注釈の許容誤差だけを 1e-10 にしたモデル（CVODE の FMU の許容誤差が
// 書き出し時に決まることを確かめる。教材の ThermalPlant.mo は変えない）。ThermalPlant.mo を先に読み込む。
model ThermalPlantTight
  extends ThermalPlant;
  annotation(experiment(StopTime=600, Tolerance=1e-10));
end ThermalPlantTight;
