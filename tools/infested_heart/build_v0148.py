#!/usr/bin/env python3
"""0.1.47 → 0.1.48 (사용자 보고·지시 2026-12-13).
- "부화장 자꾸 생성하라 함": 사령부를 감염하면(부화장 단계 완료) 원본 부화장 안내·도움말 반복 트리거를 끈다.
  (대군주 단계는 원본대로 광물 75 채취 후 시작 — 채취 목표 진행으로 넘어감.)
- "자원 자동충전 1씩": 1초마다 광물 +1 (시험값, IH_INCOME_PER_SECOND). 채취량 목표에는 들어가지 않음.
사용: python3 tools/infested_heart/build_v0148.py <0.1.47 zip> <출력 zip>
"""
import sys
from zipfile import ZIP_DEFLATED, ZipFile

MAP = "zlab01.SC2Map/"
HATCH_OLD = "void IH_FirstHatcheryReady(unit hatchery) {\r\n    TriggerEnable(gt_HatcheryMutationCompleted, false);\r\n"
HATCH_NEW = HATCH_OLD + "".join(f"    TriggerEnable({t}, false);\r\n" for t in (
    "gt_HatcheryTeachtoMutate", "gt_HatcheryPlacement", "gt_ButtonClickedBasicMutation", "gt_ButtonClickedMutateHatchery",
    "gt_HatcheryBuildHelpLine01Q", "gt_HatcheryBuildHelpLine02Q", "gt_HatcheryMutationStartedQ"))
INCOME_FN = """const int IH_INCOME_PER_SECOND = 1; // 시험값: 자동 광물\r
\r
bool IH_Income(bool testConds, bool runActions) {\r
    if (runActions && !gv_inCinematic) {\r
        PlayerModifyPropertyInt(IH_PLAYER, c_playerPropMinerals, c_playerPropOperAdd, IH_INCOME_PER_SECOND);\r
    }\r
    return true;\r
}\r
\r
void IH_Start() {"""
START_HOOK = '    TriggerAddEventUnitTrainProgress(worker, null, c_unitProgressStageComplete);\r\n'


def once(t, a, b):
    assert t.count(a) == 1, a[:60]
    return t.replace(a, b)


def main(src, out):
    with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n in z.namelist():
            d = z.read(n)
            if n == "metadata.txt":
                t = d.decode()
                assert "version=0.1.47" in t
                d = t.replace("version=0.1.47", "version=0.1.48").encode()
            elif n == MAP + "mapscript.galaxy":
                t = d.decode("utf-8")
                t = once(t, HATCH_OLD, HATCH_NEW)
                t = once(t, "void IH_Start() {", INCOME_FN)
                t = once(t, START_HOOK, START_HOOK + '    TriggerAddEventTimePeriodic(TriggerCreate("IH_Income"), 1.0, c_timeGame);\r\n')
                d = t.encode("utf-8")
            o.writestr(n, d)
    print("0.1.48 완료")


if __name__ == "__main__":
    main(*sys.argv[1:3])
