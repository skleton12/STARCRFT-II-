#!/usr/bin/env python3
"""0.1.38 → 0.1.39 (사용자 지시 2026-12-13): 영웅 감염충만 방어 업그레이드 1단계마다 방어력 +3 (다른 감염충은 원작 +1 그대로).
사용: python3 tools/infested_heart/build_v0139.py <0.1.38 zip> <출력 zip>
"""
import sys
from zipfile import ZIP_DEFLATED, ZipFile

UP = "zlab01.SC2Map/base.sc2data/gamedata/upgradedata.xml"
HERO_ARMOR_PER_LEVEL = 3  # 사용자 지정


def main(src, out):
    with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n in z.namelist():
            d = z.read(n)
            if n == "metadata.txt":
                t = d.decode()
                assert "version=0.1.38" in t
                d = t.replace("version=0.1.38", "version=0.1.39").encode()
            elif n == UP:
                t = d.decode("utf-8")
                old = '<EffectArray Reference="Unit,IH_DefiledOne,LifeArmor" Value="1"/>'
                assert t.count(old) == 3
                d = t.replace(old, f'<EffectArray Reference="Unit,IH_DefiledOne,LifeArmor" Value="{HERO_ARMOR_PER_LEVEL}"/>').encode("utf-8")
            o.writestr(n, d)
    print("0.1.39 완료")


if __name__ == "__main__":
    main(*sys.argv[1:3])
