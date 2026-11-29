#!/usr/bin/env python3
"""0.17.6 -> 0.17.7 (TZeratul02): 가스 간헐천 원래대로 + 재생에 가스 추가 (사용자 2026-11-29 "가스 정제소는 왜그럼", "재생은 광물/가스라고").
- 자날 탐사정 건설에는 풍부한 융화소(AssimilatorRich)가 없어 풍부한 가스 위에 융화소를 못 지었다 -> 본진 가스 2를 일반 간헐천(VespeneGeyser)으로 되돌리고 매장량만 x2 유지.
- 융화소 외형: 협동전 제라툴 융화소 -> 이한리 융화소(Assimilator_Ihanrii, 다른 건물과 같은 스킨) (사용자 "가스 정재소가 이한리 가스정재소가 아니야").
- 재생 1단계: 0.5초마다 플레이어 1 연결체 12칸 안 광물 +2(상한 10000), 플레이어 1 융화소 가스 +3(상한 50000), 100 아래면 100 (RM6_EternalRes 1단계 값).
Usage: build_v0177.py <0.17.6 zip> <out>"""
import copy, re, sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.17.6', b'version=0.17.7'
G = 'TZeratul02.SC2Map/'
REPL = {
 'base.sc2data/gamedata/actordata.xml': [('Send="ModelSwap Assimilator_Zeratul_COOP"', 'Send="ModelSwap Assimilator_Ihanrii"')],
 'base.sc2data/gamedata/modeldata.xml': [('</Catalog>', '    <CModel id="Assimilator_Ihanrii" parent="AssimilatorBase">\n        <Model value="Assets\\Buildings\\Protoss\\Assimilator_Ihanrii\\Assimilator_Ihanrii.m3" />\n    </CModel>\n</Catalog>')],
 'mapscript.galaxy': [('            if (StringFind(UnitGetType(u), "Mineral", c_stringNoCase) == c_stringNotFound) { continue; }\n            cur = UnitGetPropertyInt(u, c_unitPropResources, c_unitPropCurrent);\n            if (cur < 100) { cur = 100; }\n            else if (cur < 10000) { cur = MinI(10000, cur + 2); }\n            else { continue; }', '            top = 10000; step = 2;\n            if (StringFind(UnitGetType(u), "Assimilator", c_stringNoCase) != c_stringNotFound) {\n                if (UnitGetOwner(u) != 1) { continue; }\n                top = 50000; step = 3;\n            }\n            else if (StringFind(UnitGetType(u), "Mineral", c_stringNoCase) == c_stringNotFound) { continue; }\n            cur = UnitGetPropertyInt(u, c_unitPropResources, c_unitPropCurrent);\n            if (cur < 100) { cur = 100; }\n            else if (cur < top) { cur = MinI(top, cur + step); }\n            else { continue; }'), ('    int cur;\n    if (!runActions) { return true; }\n    halls = UnitGroup("Nexus"', '    int cur;\n    int top;\n    int step;\n    if (!runActions) { return true; }\n    halls = UnitGroup("Nexus"')],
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
        assert o.count('UnitType="RichVespeneGeyser"') == 2
        rep[G + 'objects'] = o.replace('UnitType="RichVespeneGeyser"', 'UnitType="VespeneGeyser"').encode('utf-8')
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist(): w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__': build(*sys.argv[1:])
