#!/usr/bin/env python3
"""0.1.33 → 0.1.34 (사용자 지시 2026-12-12).

- "사령부 감염이 일벌레 클릭 후 바로 가능해서 그거 이미 처리됨으로": 사령부를 먼저 감염시켰으면 원본 부화장 변이 안내
  (gt_HatcheryTeachtoMutate: 부화장 목표 생성·대사·건설 버튼 안내)를 건너뛴다. 목표 완료와 채취 안내는 감염 때 이미 실행됨.
- "우모자 병력에 병영 추가": 적 2번(우모자) 방어 거점 근처에 병영 1채 (감염 대상, 위치 배치 검사로 찾음, 시험값).
사용: python3 tools/infested_heart/build_v0134.py <0.1.33 zip> <출력 zip>
"""
import sys
from zipfile import ZIP_DEFLATED, ZipFile

MAP = "zlab01.SC2Map/"
TEACH_OLD = """    TriggerEnable(TriggerGetCurrent(), false);\r
    TriggerExecute(gt_ObjectiveMutateHatcheryCreateQ, true, false);\r
    TriggerExecute(gt_HatcheryMutationUIUpdate, true, false);\r
"""
TEACH_NEW = """    TriggerEnable(TriggerGetCurrent(), false);\r
    if (IH_commandCenterConverted) {\r
        return true;  // 0.1.34: 사령부 감염으로 이미 처리됨 → 부화장 변이 안내 생략\r
    }\r
    TriggerExecute(gt_ObjectiveMutateHatcheryCreateQ, true, false);\r
    TriggerExecute(gt_HatcheryMutationUIUpdate, true, false);\r
"""
SPAWN_OLD = '    IH_Spawn("CommandCenter", IH_NEUTRAL, Point(43.5, 76.5), IH_SPAWN_RADIUS, 270.0);\r\n'
SPAWN_NEW = SPAWN_OLD + '    IH_Spawn("Barracks", 2, Point(102.5, 61.5), IH_SPAWN_RADIUS * 2.0, 270.0);  // 0.1.34: 우모자 병영 (시험값)\r\n'


def once(t, a, b):
    assert t.count(a) == 1, a[:70]
    return t.replace(a, b)


def main(src, out):
    with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n in z.namelist():
            d = z.read(n)
            if n == "metadata.txt":
                t = d.decode()
                assert "version=0.1.33" in t
                d = t.replace("version=0.1.33", "version=0.1.34").encode()
            elif n == MAP + "mapscript.galaxy":
                t = once(d.decode("utf-8"), TEACH_OLD, TEACH_NEW)
                d = once(t, SPAWN_OLD, SPAWN_NEW).encode("utf-8")
            o.writestr(n, d)
    print("0.1.34 완료")


if __name__ == "__main__":
    main(*sys.argv[1:3])
