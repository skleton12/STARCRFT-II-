#!/usr/bin/env python3
"""0.1.40 → 0.1.41 (사용자 보고 2026-12-13): 메뉴 버튼은 돌아옴(원인 = StarCoop 의존성 확정), 감염된 SCV가 안 나옴.

원인 추정: 0.1.37에서 생산 시간 0 + 충전 방식으로 바꾼 생산 능력이 동작하지 않음(원작 스투코프는 충전으로 '고치 생성 효과'를 쓰지
유닛을 직접 훈련하지 않는다). 일반 생산(시간 12초, 시험값)으로 되돌린다.
사용: python3 tools/infested_heart/build_v0141.py <0.1.40 zip> <출력 zip>
"""
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile

AB = "zlab01.SC2Map/base.sc2data/gamedata/abildata.xml"


def main(src, out):
    with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n in z.namelist():
            d = z.read(n)
            if n == "metadata.txt":
                t = d.decode()
                assert "version=0.1.40" in t
                d = t.replace("version=0.1.40", "version=0.1.41").encode()
            elif n == AB:
                t = d.decode("utf-8")
                i = t.index('<CAbilTrain id="IH_TrainSCV">')
                j = t.index("</CAbilTrain>", i)
                seg = t[i:j]
                seg2 = re.sub(r"\n\s*<Charge>.*?</Charge>", "", seg, flags=re.S).replace('Time="0"', 'Time="12"')
                assert seg2 != seg and "<Charge>" not in seg2 and 'Time="12"' in seg2
                d = (t[:i] + seg2 + t[j:]).encode("utf-8")
            o.writestr(n, d)
    print("0.1.41 완료")


if __name__ == "__main__":
    main(*sys.argv[1:3])
