#!/usr/bin/env python3
"""0.1.39 → 0.1.40 (사용자 정정 2026-12-13 "방어력을 3으로"): 영웅 기본 방어력 2 → 3, 업그레이드는 원작처럼 단계당 +1로 되돌림.
사용: python3 tools/infested_heart/build_v0140.py <0.1.39 zip> <출력 zip>
"""
import sys
from zipfile import ZIP_DEFLATED, ZipFile

GD = "zlab01.SC2Map/base.sc2data/gamedata/"


def main(src, out):
    with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n in z.namelist():
            d = z.read(n)
            if n == "metadata.txt":
                t = d.decode()
                assert "version=0.1.39" in t
                d = t.replace("version=0.1.39", "version=0.1.40").encode()
            elif n == GD + "upgradedata.xml":
                t = d.decode("utf-8")
                old = '<EffectArray Reference="Unit,IH_DefiledOne,LifeArmor" Value="3"/>'
                assert t.count(old) == 3
                d = t.replace(old, '<EffectArray Reference="Unit,IH_DefiledOne,LifeArmor" Value="1"/>').encode("utf-8")
            elif n == GD + "unitdata.xml":
                t = d.decode("utf-8")
                i = t.index('<CUnit id="IH_DefiledOne">')
                j = t.index("</CUnit>", i)
                seg = t[i:j]
                assert seg.count('<LifeArmor value="2" />') == 1
                d = (t[:i] + seg.replace('<LifeArmor value="2" />', '<LifeArmor value="3" />') + t[j:]).encode("utf-8")
            o.writestr(n, d)
    print("0.1.40 완료")


if __name__ == "__main__":
    main(*sys.argv[1:3])
