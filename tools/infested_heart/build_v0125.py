#!/usr/bin/env python3
"""0.1.24 → 0.1.25: CCM 목록에 안 뜨는 문제 (사용자 보고 2026-12-12 "CCM에 안뜨는게 뭔짓거리").

0.1.23부터 campaign=LotV + PAiur01.SC2Map(공허 1번 슬롯)로 바꾼 뒤 CCM에 표시되지 않음. 군심일 때(0.1.22까지)는 표시됨.
CCM 슬롯은 군심(campaign=HotS, zlab01.SC2Map)으로 되돌리고, 맵 의존성(공허·군심 캠페인 데이터)은 그대로 둔다 → 공허 데이터 기반 유지.
내용 변경 없음: 경로 이름·metadata만 바꾼다.
사용: python3 tools/infested_heart/build_v0125.py <0.1.24 zip> <출력 zip>
"""
import sys
from zipfile import ZIP_DEFLATED, ZipFile

src, out = sys.argv[1:3]
with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
    for n in z.namelist():
        d = z.read(n)
        if n == "metadata.txt":
            t = d.decode()
            assert "version=0.1.24" in t and "campaign=LotV" in t
            d = t.replace("version=0.1.24", "version=0.1.25").replace("campaign=LotV", "campaign=HotS").encode()
        elif n.startswith("PAiur01.SC2Map/"):
            n = "zlab01.SC2Map/" + n[len("PAiur01.SC2Map/"):]
        o.writestr(n, d)
print("0.1.25 완료")
