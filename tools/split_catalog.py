#!/usr/bin/env python3
"""Split one mixed catalog XML (e.g. Drive futurecommanders.xml) into per-catalog files like a mod's gamedata.
Usage: split_catalog.py <mixed.xml> <out gamedata dir>
The out dir can then be a port_units layer (--with-zeratul uses source/starcoop/commanders/zeratul.sc2mod)."""
import os, re, sys
import xml.etree.ElementTree as ET
from collections import defaultdict
MAP = [('CActor', 'actordata'), ('CEffect', 'effectdata'), ('CAbil', 'abildata'), ('CButton', 'buttondata'),
       ('CBehavior', 'behaviordata'), ('CWeapon', 'weapondata'), ('CModel', 'modeldata'), ('CSoundExclusivity', 'soundexclusivitydata'),
       ('CSound', 'sounddata'), ('CUpgrade', 'upgradedata'), ('CRequirementNode', 'requirementnodedata'),
       ('CRequirement', None), ('CValidator', 'validatordata'), ('CLight', 'lightdata'), ('CMover', 'moverdata'),
       ('CArmyCategory', 'armycategorydata'), ('CTargetSort', 'targetsortdata'), ('CTargetFind', 'targetfinddata'),
       ('CSkin', 'skindata'), ('CCommander', 'commanderdata'), ('CUser', 'userdata'), ('CAttachMethod', 'attachmethoddata'),
       ('CUnit', 'unitdata'), ('CTurret', 'turretdata'), ('CFootprint', 'footprintdata'), ('CAccumulator', 'accumulatordata'),
       ('CBeam', 'beamdata'), ('CItem', 'itemdata'), ('CAlert', 'alertdata'), ('CError', 'errordata'), ('CTactical', 'tacticaldata')]


def fname(tag):
    if tag == 'CRequirement': return 'requirementdata'
    if tag.startswith('CRequirement'): return 'requirementnodedata'
    for p, f in MAP:
        if tag.startswith(p) and f: return f
    return re.match(r'C[A-Z][a-z]+', tag).group(0)[1:].lower() + 'data'


def main(src, out):
    root = ET.parse(src).getroot(); groups = defaultdict(list)
    for el in root:
        if isinstance(el.tag, str): groups[fname(el.tag)].append(el)
    os.makedirs(out, exist_ok=True)
    for f, els in groups.items():
        r = ET.Element('Catalog'); r.extend(els)
        ET.ElementTree(r).write(os.path.join(out, f + '.xml'), encoding='utf-8', xml_declaration=True)
        print(f, len(els))


if __name__ == '__main__': main(*sys.argv[1:])
