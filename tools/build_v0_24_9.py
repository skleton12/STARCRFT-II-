#!/usr/bin/env python3
"""0.24.8 -> 0.24.9: Inexhaustible Resources level 3 also gives +1 mineral per SCV trip.

User 2026-12-08: "그 광물 올라가는 업그레이드 있잖음 3단계 되면 채굴량 1 올려줘".
- Hidden upgrade RM24_MineBonus: Abil,SCVHarvest,ResourceAmountBonus[Minerals] +1 (same field the Liberty
  MicroFiltering upgrade uses for vespene). Granted once by the existing gt_rmEternal tick when
  RM6_EternalRes reaches level 3 (all 16 maps that have the research).
- Tooltips (research button, level-3 info icon) mention it. Trial value.
"""
import argparse, re, zipfile
from pathlib import Path
import xml.etree.ElementTree as E
import build_v035 as V35
from build_v0111 import GD, KO
from build_v062 import set_lines
from build_v092 import end_insert

OLD, NEW = b'version=0.24.8', b'version=0.24.9'
ANCHOR = '    lv = MinI(3, TechTreeUpgradeCount(1, "RM6_EternalRes", c_techCountCompleteOnly));\n'
ADD = ('    // 0.24.9: level 3 also +1 mineral per SCV trip (hidden upgrade, once)\n'
       '    if (lv >= 3 && TechTreeUpgradeCount(1, "RM24_MineBonus", c_techCountCompleteOnly) == 0) {\n'
       '        TechTreeUpgradeAllow(1, "RM24_MineBonus", true);\n'
       '        TechTreeUpgradeAddLevel(1, "RM24_MineBonus", 1);\n'
       '    }\n')
UPG = ('<CUpgrade id="RM24_MineBonus"><EditorCategories value="Race:Terran,UpgradeType:Talents" />'
       '<EffectArray Operation="Add" Reference="Abil,SCVHarvest,ResourceAmountBonus[Minerals]" Value="1" />'
       '<Flags index="UpgradeCheat" value="0" /></CUpgrade>')
KO_ADD, EN_ADD = ' 3단계가 되면 건설로봇이 한 번에 캐는 광물이 1 늘어납니다.', ' At Level 3, SCVs also carry 1 more mineral per trip.'


SHOW_ADD = (' 건설로봇이 한 번에 캐는 광물 +1.', ' SCVs carry +1 mineral per trip.')


def add_sentence(line, ka=KO_ADD, ea=EN_ADD):
    k, v = line.split('=', 1)
    ko, en = v.split(' /// ', 1)
    if ka.strip() in ko: return line
    return f'{k}={ko.rstrip()}{ka} /// {en.rstrip()}{ea}'


def patch(files):
    changed = set()
    maps = [n.split('.SC2Map/')[0] for n in files if n.endswith('.SC2Map/mapscript.galaxy')
            and ANCHOR.strip() in files[n].decode('utf-8-sig')]
    assert len(maps) == 16, maps
    for m in maps:
        k = f'{m}.SC2Map/mapscript.galaxy'; t = files[k].decode('utf-8-sig'); nl = '\r\n' if '\r\n' in t else '\n'; t = t.replace('\r\n', '\n')
        assert t.count(ANCHOR) == 1 and 'RM24_MineBonus' not in t, m
        t = t.replace(ANCHOR, ANCHOR + ADD); files[k] = t.replace('\n', nl).encode('utf-8'); changed.add(k)
        p = f'{m}.SC2Map/{GD}upgradedata.xml'; u = files[p].decode('utf-8')
        assert 'RM24_MineBonus' not in u, m
        files[p] = end_insert(u, UPG).encode('utf-8'); E.fromstring(files[p]); changed.add(p)
        k = f'{m}.SC2Map/{KO}'; raw = files[k].decode('utf-8-sig')
        vals = {}
        for key in ('Button/Tooltip/RM6_EternalRes', 'Behavior/Tooltip/RM6_EternalShow3'):
            mm = re.search(rf'^{re.escape(key)}=.*$', raw, re.M); assert mm, (m, key)
            vals[key] = add_sentence(mm.group(0).rstrip('\r'), *((KO_ADD, EN_ADD) if 'Button' in key else SHOW_ADD)).split('=', 1)[1]
        ko = set_lines(files[k], vals); V35.gate('kokr', ko); files[k] = ko; changed.add(k)
        for loc in V35.OTHER_LOCALES:
            q = f'{m}.SC2Map/{loc}.sc2data/localizeddata/gamestrings.txt'; files[q] = V35.other_locale(ko); changed.add(q)
    return changed


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src', type=Path); ap.add_argument('dst', type=Path)
    a = ap.parse_args()
    if a.dst.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(a.src) as zi:
        files = {i.filename: zi.read(i) for i in zi.infolist()}; order = [i.filename for i in zi.infolist()]; dates = {i.filename: i.date_time for i in zi.infolist()}
    assert OLD in files['metadata.txt']; files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
    changed = patch(files)
    with zipfile.ZipFile(a.dst, 'x', zipfile.ZIP_DEFLATED) as zo:
        for name in order:
            z = zipfile.ZipInfo(name, dates[name]); z.external_attr = 0o644 << 16; z.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(z, files[name])
    print(a.dst, len(changed), 'changed')


if __name__ == '__main__':
    main()
