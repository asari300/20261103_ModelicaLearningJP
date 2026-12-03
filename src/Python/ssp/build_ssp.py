#!/usr/bin/env python3
"""Build and check the accompanying two-Feedthrough SSP, not arbitrary SSPs."""
import argparse
import io
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CACHE = ROOT / 'data/cache/fmi-ssp'
SSD = '{http://ssp-standard.org/SSP1/SystemStructureDescription}'
SSV = '{http://ssp-standard.org/SSP1/SystemStructureParameterValues}'
SSM = '{http://ssp-standard.org/SSP1/SystemStructureParameterMapping}'
FILES = ('SystemStructure.ssd', 'resources/Feedthrough.fmu', 'resources/parameters.ssv', 'resources/mapping.ssm')


def validate(archive, xsd=False):
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or set(names) != set(FILES):
            raise ValueError('unexpected, missing, or duplicate archive entries')
        for name in names:
            p = PurePosixPath(name)
            if p.is_absolute() or '..' in p.parts or '\\' in name:
                raise ValueError('unsafe archive path')
        docs = {name: z.read(name) for name in FILES if not name.endswith('.fmu')}
        ssd, ssv, ssm = (ET.fromstring(docs[n]) for n in (FILES[0], FILES[2], FILES[3]))
        if (ssd.tag, ssv.tag, ssm.tag) != (SSD+'SystemStructureDescription', SSV+'ParameterSet', SSM+'ParameterMapping'):
            raise ValueError('incorrect XML root')
        if any(e.get('version') != '2.0' for e in (ssd, ssv, ssm)):
            raise ValueError('expected SSP 2.0')
        with zipfile.ZipFile(io.BytesIO(z.read(FILES[1]))) as fmu:
            model = ET.fromstring(fmu.read('modelDescription.xml'))
        if model.get('fmiVersion') != '2.0' or model.find('CoSimulation') is None:
            raise ValueError('expected FMI 2 Co-Simulation')
        variables = {v.get('name'): v for v in model.find('ModelVariables')}
        components = {c.get('name'): c for c in ssd.iter(SSD+'Component')}
        if len(components) != 2:
            raise ValueError('expected two unique components')
        for c in components.values():
            if c.get('source') != FILES[1]:
                raise ValueError('missing FMU reference')
            for connector in c.iter(SSD+'Connector'):
                v = variables.get(connector.get('name'))
                if (v is None or v.get('causality') != connector.get('kind') or v.find('Real') is None
                        or connector.find('{http://ssp-standard.org/SSP1/SystemStructureCommon}Real') is None):
                    raise ValueError('connector does not match FMU')
                fmu_unit = v.find('Real').get('unit')
                connector_unit = connector.find('{http://ssp-standard.org/SSP1/SystemStructureCommon}Real').get('unit')
                if fmu_unit != connector_unit:
                    raise ValueError('connector unit does not match FMU (including unspecified)')
        connections = list(ssd.iter(SSD+'Connection'))
        if not connections:
            raise ValueError('missing connection')
        for con in connections:
            units = []
            for prefix, kind in [('start', 'output'), ('end', 'input')]:
                c = components.get(con.get(prefix+'Element'))
                matches = [] if c is None else [x for x in c.iter(SSD+'Connector') if x.get('name') == con.get(prefix+'Connector') and x.get('kind') == kind]
                if len(matches) != 1:
                    raise ValueError('invalid connection endpoint')
                units.append(matches[0].find('{http://ssp-standard.org/SSP1/SystemStructureCommon}Real').get('unit'))
            if units[0] != units[1]:
                raise ValueError('connection unit mismatch')
        bindings = list(ssd.iter(SSD+'ParameterBinding'))
        if len(bindings) != 1 or bindings[0].get('source') != FILES[2]:
            raise ValueError('invalid parameter binding')
        mapping = bindings[0].find(SSD+'ParameterMapping')
        if mapping is None or mapping.get('source') != FILES[3]:
            raise ValueError('invalid mapping reference')
        params = {p.get('name') for p in ssv.iter(SSV+'Parameter') if p.find(SSV+'Real') is not None}
        entries = list(ssm.iter(SSM+'MappingEntry'))
        if not entries:
            raise ValueError('empty mapping')
        for entry in entries:
            target = variables.get(entry.get('target'))
            if entry.get('source') not in params or target is None or target.get('causality') != 'parameter' or target.find('Real') is None:
                raise ValueError('invalid mapped parameter')
        if xsd:
            from lxml import etree
            schema_dir = CACHE / 'ssp-standard-2.0/schema'
            for filename, schema in [(FILES[0], 'SystemStructureDescription.xsd'), (FILES[2], 'SystemStructureParameterValues.xsd'), (FILES[3], 'SystemStructureParameterMapping.xsd')]:
                etree.XMLSchema(etree.parse(str(schema_dir / schema))).assertValid(etree.fromstring(docs[filename]))
    print('SSP references verified' + ('; SSP 2.0 XSD valid' if xsd else '; XSD not checked'))


def build(archive):
    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for name in FILES:
            src = CACHE / 'Feedthrough.fmu' if name.endswith('.fmu') else HERE / name
            z.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), src.read_bytes(), zipfile.ZIP_DEFLATED)  # fixed time: same inputs, same bytes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--validate', action='store_true')
    parser.add_argument('--xsd', action='store_true', help='also validate with lxml and cached official SSP 2.0 schemas')
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    if not args.validate:
        build(args.archive)
    validate(args.archive, args.xsd)


if __name__ == '__main__':
    main()
