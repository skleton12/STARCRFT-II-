#!/usr/bin/env python3
"""0.17.5 -> 0.17.6 (TZeratul02): 수정탑 없이 건물 짓기 철회 + 제라툴 본진 풍부한 자원·광물 재생 1단계 (사용자 2026-11-29
"수정탑없이 건물 짓는거 지우고 일단 풍부한 광물지대에 그 광물 자원 재생 1단계 업그레이드 돼있게 해줘").
- 0.17.3의 플레이어 1 건물 PowerSource 부여·배치 동력 0을 지운다(원작처럼 수정탑으로 동력). 버려진 건물은 원작 수정탑 트리거 + 동력 범위 확인 그대로.
- 제라툴 본진 연결체 (49.5,132.5) 광물 8 -> 풍부한 광물 +20%, 가스 2 -> 풍부한 가스 x2 (공통 규칙).
- 고갈되지 않는 자원 1단계(광물만): 0.5초마다 플레이어 1 연결체 12칸 안 광물 +2, 상한 10000, 100 아래면 100 (3~15번 RM6_EternalRes 1단계 광물 값).
Usage: build_v0176.py <0.17.5 zip> <out>"""
import copy, re, sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.17.5', b'version=0.17.6'
G = 'TZeratul02.SC2Map/'
REPL = {
 'mapscript.galaxy': [('    g = UnitGroup(null, 1, RegionEntireMap(), UnitFilter((1 << c_targetFilterStructure), 0, 0, (1 << (c_targetFilterUnderConstruction - 32)) | (1 << (c_targetFilterDead - 32))), 0);\n    for (i = UnitGroupCount(g, c_unitCountAll); i > 0; i -= 1) {\n        if (!UnitHasBehavior2(UnitGroupUnit(g, i), "PowerSource")) { UnitBehaviorAdd(UnitGroupUnit(g, i), "PowerSource", UnitGroupUnit(g, i), 1); }\n    }\n', ''), ('    CatalogFieldValueSet(c_gameCatalogBehavior, "PowerUserQueue", "PlacementMinPowerLevel", 1, "0");\n    CatalogFieldValueSet(c_gameCatalogBehavior, "PowerUserQueueSmall", "PlacementMinPowerLevel", 1, "0");\n    CatalogFieldValueSet(c_gameCatalogBehavior, "PowerUserBaseDefenseSmall", "PlacementMinPowerLevel", 1, "0");\n', '    TriggerAddEventTimePeriodic(TriggerCreate("gt_rm17Regen_Func"), 0.5, c_timeGame);\n'), ('\nvoid InitTriggers () {', '\n// 0.17.6: Inexhaustible Resources level 1 (minerals) near Zeratul\'s nexuses (user 2026-11-29).\nbool gt_rm17Regen_Func (bool testConds, bool runActions) {\n    unitgroup halls;\n    unitgroup g;\n    unit u;\n    int i;\n    int j;\n    int cur;\n    if (!runActions) { return true; }\n    halls = UnitGroup("Nexus", 1, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterUnderConstruction - 32)) | (1 << (c_targetFilterDead - 32))), 0);\n    for (i = UnitGroupCount(halls, c_unitCountAll); i > 0; i -= 1) {\n        g = UnitGroup(null, c_playerAny, RegionCircle(UnitGetPosition(UnitGroupUnit(halls, i)), 12.0), UnitFilter(0, 0, 0, 0), 0);\n        for (j = UnitGroupCount(g, c_unitCountAll); j > 0; j -= 1) {\n            u = UnitGroupUnit(g, j);\n            if (StringFind(UnitGetType(u), "Mineral", c_stringNoCase) == c_stringNotFound) { continue; }\n            cur = UnitGetPropertyInt(u, c_unitPropResources, c_unitPropCurrent);\n            if (cur < 100) { cur = 100; }\n            else if (cur < 10000) { cur = MinI(10000, cur + 2); }\n            else { continue; }\n            UnitSetPropertyInt(u, c_unitPropResources, cur);\n        }\n    }\n    return true;\n}\n\nvoid InitTriggers () {')],
}


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        for f, pairs in REPL.items():
            t = z.read(G + f).decode('utf-8-sig')
            for a, b in pairs:
                if '\r\n' in t: a, b = a.replace('\n', '\r\n'), b.replace('\n', '\r\n')
                assert t.count(a) == 1, (f, a[:60]); t = t.replace(a, b)
            rep[G + f] = t.encode('utf-8')
        o = z.read(G + 'objects').decode('utf-8-sig')
        def ok(m):
            s = m.group(0); x, y = map(float, re.search(r'Position="([^,]+),([^,]+)', s).groups())
            if (x - 49.5) ** 2 + (y - 132.5) ** 2 >= 144: return s
            r = int(re.search(r'Resources="(\d+)"', s).group(1))
            if 'UnitType="MineralField"' in s: s = s.replace('UnitType="MineralField"', 'UnitType="RichMineralField"'); r = r * 6 // 5
            elif 'UnitType="VespeneGeyser"' in s: s = s.replace('UnitType="VespeneGeyser"', 'UnitType="RichVespeneGeyser"'); r = r * 2
            else: return s
            return re.sub(r'Resources="\d+"', 'Resources="%d"' % r, s)
        o2, n = re.subn(r'<ObjectUnit [^>]*UnitType="(?:MineralField|VespeneGeyser)"[^>]*Resources="\d+"[^>]*/>', ok, o)
        assert o2.count('RichMineralField') == 8 and o2.count('RichVespeneGeyser') == 2, (o2.count('RichMineralField'), o2.count('RichVespeneGeyser'))
        rep[G + 'objects'] = o2.encode('utf-8')
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist(): w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__': build(*sys.argv[1:])
