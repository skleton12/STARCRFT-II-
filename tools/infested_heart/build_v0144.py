#!/usr/bin/env python3
"""0.1.43 → 0.1.44 (사용자 지적 2026-12-13 "아까 됐었는데"): 스투코프 감염 SCV 외형은 협동전 의존성이 있을 때(0.1.32~0.1.36) 제대로 나왔다.
협동전 의존성을 다시 넣고 감염 SCV 액터를 스투코프 모델로 되돌린다. 대가: 화면의 메뉴 버튼이 사라짐(F10·ESC로 메뉴는 열림, 0.1.36 확인).
사용: python3 tools/infested_heart/build_v0144.py <0.1.43 zip> <출력 zip>
"""
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_v0123 import COOP_DEP, DEPENDENCIES, replace_dependencies  # noqa: E402
from build_v0142 import ACTOR_NEW, ACTOR_OLD  # noqa: E402

MAP = "zlab01.SC2Map/"
SWARM = "        <Value>bnet:Swarm Story (Campaign)/0.0/999,file:Campaigns/SwarmStory.SC2Campaign</Value>"


def main(src, out):
    with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n in z.namelist():
            d = z.read(n)
            if n == "metadata.txt":
                t = d.decode()
                assert "version=0.1.43" in t
                d = t.replace("version=0.1.43", "version=0.1.44").encode()
            elif n == MAP + "documentheader":
                d = replace_dependencies(d, DEPENDENCIES[1:], DEPENDENCIES)
            elif n == MAP + "documentinfo":
                t = d.decode("utf-8")
                assert t.count(SWARM) == 1
                d = t.replace(SWARM, f"        <Value>{COOP_DEP}</Value>\r\n" + SWARM).encode("utf-8")
            elif n == MAP + "base.sc2data/gamedata/actordata.xml":
                t = d.decode("utf-8")
                assert t.count(ACTOR_OLD) == 1
                d = t.replace(ACTOR_OLD, ACTOR_NEW).encode("utf-8")
            o.writestr(n, d)
    print("0.1.44 완료")


if __name__ == "__main__":
    main(*sys.argv[1:3])
