#!/usr/bin/env python3
"""0.1.32 → 0.1.33: 나머지 감염 건물 8종도 사령부(0.1.30)처럼 모드 전용 ID로 분리 (사용자 확인 요청 2026-12-12).

원작 자날 감염 건물(병영·군수공장·우주공항·벙커·보급고·공학 연구소·무기고·미사일 포탑)도 원작 레코드와 합쳐져
감염된 민간인·감염 괴물 소환 버튼이 남는다. IH_ 전용 유닛·액터로 분리하고 외형 모델은 원작 모델을 명시한다.
사용: python3 tools/infested_heart/build_v0133.py <0.1.32 zip> <출력 zip>
"""
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile

MAP = "zlab01.SC2Map/"
GD = MAP + "base.sc2data/gamedata/"
IDS = ["InfestedBarracks", "InfestedFactory", "InfestedStarport", "InfestedBunker", "InfestedSupply",
       "InfestedEngBay", "InfestedArmory", "InfestedMissileTurret"]
NAMES = {"InfestedBarracks": ("감염된 병영", "Infested Barracks"), "InfestedFactory": ("감염된 군수공장", "Infested Factory"),
         "InfestedStarport": ("감염된 우주공항", "Infested Starport"), "InfestedBunker": ("감염된 벙커", "Infested Bunker"),
         "InfestedSupply": ("감염된 보급고", "Infested Supply Depot"), "InfestedEngBay": ("감염된 공학 연구소", "Infested Engineering Bay"),
         "InfestedArmory": ("감염된 무기고", "Infested Armory"), "InfestedMissileTurret": ("감염된 미사일 포탑", "Infested Missile Turret")}


def once(t, a, b):
    assert t.count(a) == 1, a[:70]
    return t.replace(a, b)


def main(src, out):
    with ZipFile(src) as z:
        files = {n: z.read(n) for n in z.namelist()}
    t = files["metadata.txt"].decode()
    assert "version=0.1.32" in t
    files["metadata.txt"] = t.replace("version=0.1.32", "version=0.1.33").encode()
    u = files[GD + "unitdata.xml"].decode("utf-8")
    a = files[GD + "actordata.xml"].decode("utf-8")
    s = files[MAP + "mapscript.galaxy"].decode("utf-8")
    for rid in IDS:
        u = once(u, f'<CUnit id="{rid}">', f'<CUnit id="IH_{rid}">')
        m = re.search(rf'    <CActorUnit id="{rid}" [^>]*>.*?\n    </CActorUnit>\n', a, re.S)
        copy = m.group(0).replace(f'id="{rid}"', f'id="IH_{rid}"').replace(f'unitName="{rid}"', f'unitName="IH_{rid}"')
        copy = copy.replace(">\n", f'>\n        <Model value="{rid}"/>\n', 1)
        a = a[:m.start()] + copy + a[m.end():]
        s = once(s, f'return "{rid}"; }}', f'return "IH_{rid}"; }}')
    files[GD + "unitdata.xml"] = u.encode("utf-8")
    files[GD + "actordata.xml"] = a.encode("utf-8")
    files[MAP + "mapscript.galaxy"] = s.encode("utf-8")
    for n in list(files):
        if n.endswith("localizeddata/gamestrings.txt"):
            kokr = "/kokr.sc2data/" in n
            g = files[n].decode("utf-8-sig").rstrip("\r\n")
            for rid, (ko, en) in NAMES.items():
                g += f"\r\nUnit/Name/IH_{rid}=" + (f"{ko} /// {en}" if kokr else en)
            files[n] = (g + "\r\n").encode("utf-8-sig")
    with ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n, d in files.items():
            o.writestr(n, d)
    print("0.1.33 완료")


if __name__ == "__main__":
    main(*sys.argv[1:3])
