#!/usr/bin/env python3
"""preCICE の参加者 Heater: 室温 T を読み、比例制御の加熱量 Q = max(0, K (Tset - T)) [W] を返す（S010）。"""
from pathlib import Path

import numpy as np
import precice

K = 50.0           # W/K
T_SET = 298.15     # K
MESH = 'Heater-Mesh'


def main():
    participant = precice.Participant('Heater', str(Path(__file__).with_name('precice-config.xml')), 0, 1)
    vertex = participant.set_mesh_vertices(MESH, np.zeros((1, participant.get_mesh_dimensions(MESH))))
    participant.initialize()
    while participant.is_coupling_ongoing():
        dt = participant.get_max_time_step_size()
        temperature = participant.read_data(MESH, 'Temperature', vertex, dt)[0]
        participant.write_data(MESH, 'HeatFlow', vertex, np.array([max(0.0, K * (T_SET - temperature))]))
        participant.advance(dt)
    participant.finalize()


if __name__ == '__main__':
    main()
