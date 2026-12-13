#!/usr/bin/env python3
"""0.1.42 → 0.1.43 (사용자 보고 2026-12-13): 스투코프 감염 SCV가 감염 무늬 없이 보라색 SCV로만 나옴, 캐스크에서도 파일을 못 찾음.
감염 무늬 텍스처가 협동전 묶음 밖에서 불러와지지 않으므로, 0.1.41의 녹색 감염 SCV 외형으로 되돌린다.
사용: python3 tools/infested_heart/build_v0143.py <0.1.42 zip> <출력 zip> <SC2GameData 사본>
"""
import re
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_v0142 import ACTOR_NEW, ACTOR_OLD, IDS  # noqa: E402

GD = "zlab01.SC2Map/base.sc2data/gamedata/"


def main(src, out, ref=None):
    with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n in z.namelist():
            d = z.read(n)
            if n == "metadata.txt":
                t = d.decode()
                assert "version=0.1.42" in t
                d = t.replace("version=0.1.42", "version=0.1.43").encode()
            elif n == GD + "actordata.xml":
                t = d.decode("utf-8")
                assert t.count(ACTOR_NEW) == 1
                d = t.replace(ACTOR_NEW, ACTOR_OLD).encode("utf-8")
            elif n == GD + "modeldata.xml":
                t = d.decode("utf-8")
                for rid in IDS:
                    t, k = re.subn(rf'    <CModel id="{rid}"[^>]*?(?:/>|>.*?\n    </CModel>)\n', "", t, flags=re.S)
                    assert k == 1, rid
                d = t.encode("utf-8")
            o.writestr(n, d)
    print("0.1.43 완료")


if __name__ == "__main__":
    main(*sys.argv[1:3])
