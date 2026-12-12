#!/usr/bin/env python3
"""0.1.35 → 0.1.36 (사용자 보고 2026-12-12): 메뉴 버튼 없음·ESC 메뉴 안 열림, 대군주 변태·사령부 감염 뒤 진행 안 됨.

- ESC 키 가로채기(0.1.35 IH_EscRestore 이벤트)를 뺀다 → ESC는 원래대로 게임 메뉴를 연다.
- 진행 막힘 원인: 0.1.34~35에서 원본 튜토리얼 순서를 건너뛰게 함(사령부를 일찍 감염하면 부화장 안내 생략, 대군주를 처음부터 허용)
  → 원본 다음 단계 트리거가 켜지기 전에 행동이 끝나 이벤트를 놓침. 원본 순서를 지키도록 되돌린다.
  * 건물 감염 능력은 처음엔 막고, 원본 '부화장 변이 안내' 단계가 시작될 때 연다 (그 단계의 목표 = 사령부 감염).
  * 대군주는 원본처럼 튜토리얼이 허용할 때 생산.
사용: python3 tools/infested_heart/build_v0136.py <0.1.35 zip> <출력 zip>
"""
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_v0134 import TEACH_NEW, TEACH_OLD  # noqa: E402

MAP = "zlab01.SC2Map/"
TEACH_V36 = """    TriggerEnable(TriggerGetCurrent(), false);\r
    TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("IH_InfestStructure", 0), true);  // 0.1.36: 이 단계부터 사령부 감염\r
    TriggerExecute(gt_ObjectiveMutateHatcheryCreateQ, true, false);\r
    TriggerExecute(gt_HatcheryMutationUIUpdate, true, false);\r
"""
EDITS = [
    (TEACH_NEW, TEACH_V36),
    ('    TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("IH_InfestStructure", 0), true);\r\n',
     '    TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("IH_InfestStructure", 0), false);  // 0.1.36: 부화장 안내 단계에서 연다\r\n'),
    ('    TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("LarvaTrain", 2), true);  // 0.1.35: 대군주 처음부터\r\n', ''),
    ('    TriggerAddEventKeyPressed(TriggerCreate("IH_EscRestore"), IH_PLAYER, c_keyEscape, true, c_keyModifierStateIgnore, c_keyModifierStateIgnore, c_keyModifierStateIgnore);\r\n', ''),
]


def main(src, out):
    with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n in z.namelist():
            d = z.read(n)
            if n == "metadata.txt":
                t = d.decode()
                assert "version=0.1.35" in t
                d = t.replace("version=0.1.35", "version=0.1.36").encode()
            elif n == MAP + "mapscript.galaxy":
                t = d.decode("utf-8")
                for a, b in EDITS:
                    assert t.count(a) == 1, a[:60]
                    t = t.replace(a, b)
                d = t.encode("utf-8")
            o.writestr(n, d)
    print("0.1.36 완료")


if __name__ == "__main__":
    main(*sys.argv[1:3])
