#!/usr/bin/env python3
"""0.19.5 -> 0.19.6 (user 2026-12-03 "그 동맹의 공중 업그레이드가 ... 공중쪽이 적용 않되는듯").

미래의 메아리(TZeratul03, 동맹 7·8·9)·암흑 속에서(TZeratul04, 동맹 13·14·15)의 프로토스 동맹 업그레이드 연동이
제라툴의 지상 무기·지상 장갑·보호막만 넘기고 공중 무기·공중 장갑은 넘기지 않았다 (다른 미션 gf_rmUpSync는 공중도 줌).
그래서 동맹 불사조·우주모함·요격기·폭풍함·정찰기·중재자·파멸자 등은 공방업 0이었다.
이제 단계 n마다 제라툴이 (지상 무기 n 또는 공중 무기 n)이면 동맹에게 ProtossAirWeaponsLevel n,
(지상 장갑 n 또는 공중 장갑 n)이면 ProtossAirArmorsLevel n을 한 번 준다 (gf_rmUnitUpgAdd: 이미 있으면 안 줌).
공허 캠페인 데이터의 공중 업그레이드가 공허 공중 유닛을 가리킨다 (확인). Game not run.

Usage: python3 tools/build_v0196.py <0.19.5 zip> <new output zip>
"""
import copy, sys, zipfile
from pathlib import Path

OLD, NEW = b'version=0.19.5', b'version=0.19.6'
ANCHOR = '    line[1] = "ProtossGroundWeapons"; line[2] = "ProtossGroundArmors"; line[3] = "ProtossShields";\n'
ALLIES = {'TZeratul03.SC2Map/': (7, 9), 'TZeratul04.SC2Map/': (13, 15)}


def block(lo, hi):
    c = 'c_techCountCompleteOnly'
    return f'''    // 0.19.6 (user 2026-12-03): allies also get Protoss AIR weapons/armor = max(Zeratul ground, Zeratul air) level
    for (n = 1; n <= 3; n += 1) {{
        if (TechTreeUpgradeCount(1, "ProtossGroundWeaponsLevel" + IntToString(n), {c}) + TechTreeUpgradeCount(1, "ProtossAirWeaponsLevel" + IntToString(n), {c}) > 0) {{
            for (a = {lo}; a <= {hi}; a += 1) {{ gf_rmUnitUpgAdd(a, "ProtossAirWeaponsLevel" + IntToString(n)); }}
        }}
        if (TechTreeUpgradeCount(1, "ProtossGroundArmorsLevel" + IntToString(n), {c}) + TechTreeUpgradeCount(1, "ProtossAirArmorsLevel" + IntToString(n), {c}) > 0) {{
            for (a = {lo}; a <= {hi}; a += 1) {{ gf_rmUnitUpgAdd(a, "ProtossAirArmorsLevel" + IntToString(n)); }}
        }}
    }}
'''


def script(raw, lo, hi):
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    assert t.count(ANCHOR) == 1, 'anchor'
    t = t.replace(ANCHOR, block(lo, hi) + ANCHOR)
    return t.replace('\n', '\r\n').encode('utf-8')


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert z.testzip() is None and OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        for m, (lo, hi) in ALLIES.items():
            p = m + 'mapscript.galaxy'
            rep[p] = script(z.read(p), lo, hi)
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist():
                    w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__':
    build(*sys.argv[1:])
