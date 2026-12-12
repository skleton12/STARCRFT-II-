#!/usr/bin/env python3
"""0.1.29 → 0.1.30: 감염된 사령부에 감염된 테란 소환 버튼이 나오고 감염된 건설로봇 버튼이 사라짐 (사용자 보고 2026-12-12).

원인: 맵의 InfestedCC 레코드는 게임의 자날 캠페인 InfestedCC 위에 덮여 합쳐진다. 지운 줄은 합치기에서 지워지지 않아
원작 감염 괴물 생산(InfestedMonsterTrain)과 버튼(첫 칸 감염된 민간인)이 남고, 같은 칸의 감염된 건설로봇 버튼을 덮었다.
수정: 감염된 사령부를 모드 전용 유닛 IH_InfestedCC로 분리한다 (원작 InfestedCC를 덮지 않음). 액터도 전용으로 복제하고
외형 모델은 원작 InfestedCC 모델을 명시한다. 교체 스크립트·목표 1 판정은 IH_InfestedCC를 쓴다.
사용: python3 tools/infested_heart/build_v0130.py <0.1.29 zip> <출력 zip>
"""
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile

MAP = "zlab01.SC2Map/"
GD = MAP + "base.sc2data/gamedata/"


def once(t, a, b):
    assert t.count(a) == 1, a[:70]
    return t.replace(a, b)


src, out = sys.argv[1:3]
with ZipFile(src) as z:
    files = {n: z.read(n) for n in z.namelist()}
t = files["metadata.txt"].decode()
assert "version=0.1.29" in t
files["metadata.txt"] = t.replace("version=0.1.29", "version=0.1.30").encode()

u = files[GD + "unitdata.xml"].decode("utf-8")
files[GD + "unitdata.xml"] = once(u, '<CUnit id="InfestedCC">', '<CUnit id="IH_InfestedCC">').encode("utf-8")

a = files[GD + "actordata.xml"].decode("utf-8")
m = re.search(r'    <CActorUnit id="InfestedCC" [^>]*>.*?\n    </CActorUnit>\n', a, re.S)
copy = m.group(0).replace('id="InfestedCC"', 'id="IH_InfestedCC"').replace('unitName="InfestedCC"', 'unitName="IH_InfestedCC"')
copy = copy.replace(">\n", '>\n        <Model value="InfestedCC"/>\n', 1)
files[GD + "actordata.xml"] = (a[:m.start()] + copy + a[m.end():]).encode("utf-8")  # 원작 InfestedCC 액터 덮어쓰기는 지움

s = files[MAP + "mapscript.galaxy"].decode("utf-8")
s = once(s, 'if (original == "CommandCenter") { return "InfestedCC"; }', 'if (original == "CommandCenter") { return "IH_InfestedCC"; }')
s = once(s, 'if (kind == "InfestedCC") {', 'if (kind == "IH_InfestedCC") {')
s = once(s, 'UnitGetType(producer) == "InfestedCC"', 'UnitGetType(producer) == "IH_InfestedCC"')
files[MAP + "mapscript.galaxy"] = s.encode("utf-8")

for n in list(files):
    if n.endswith("localizeddata/gamestrings.txt"):
        kokr = "/kokr.sc2data/" in n
        g = files[n].decode("utf-8-sig").rstrip("\r\n")
        g += "\r\nUnit/Name/IH_InfestedCC=" + ("감염된 사령부 /// Infested Command Center" if kokr else "Infested Command Center")
        files[n] = (g + "\r\n").encode("utf-8-sig")
with ZipFile(out, "w", ZIP_DEFLATED) as o:
    for n, d in files.items():
        o.writestr(n, d)
print("0.1.30 완료")
