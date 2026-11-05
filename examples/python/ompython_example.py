#!/usr/bin/env python3
"""Minimal OMPython invocation; requires installed OMPython and OpenModelica."""
from OMPython import OMCSessionZMQ

omc = OMCSessionZMQ()
if not omc.sendExpression('loadModel(Modelica)'):
    raise RuntimeError(omc.sendExpression('getErrorString()'))
print('OpenModelica:', omc.sendExpression('getVersion()'))
print('Modelica version:', omc.sendExpression('getVersion(Modelica)'))
print('Diagnostics:', omc.sendExpression('getErrorString()'))
