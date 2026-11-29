#!/usr/bin/env python3
"""0.17.11 -> 0.17.12 (TZeratul02): 백인대장 그림자 기절·공허 포격기 분광 정렬 열기 (사용자 2026-11-29 "백인대장 스킬 왜 하나만 풀림").
- 백인대장(ZealotShakuras) 두 번째 능력 ShadowChargeStun은 요구조건 HaveResearchShadowStun(업그레이드 ZealotResearchShadowStun)인데
  0.17.1이 그림자 돌진(ZealotResearchShadowCharge)만 처음부터 줬다 -> ZealotResearchShadowStun도 지급.
- 조라야 군단 공허 포격기(ZeratulSummonVoidRay)의 분광 정렬(VoidRayVoidDamageBoost)은 요구조건 UsePrismaticAlignment가 맵·의존성에
  정의되지 않은 업그레이드 PrismaticBeam을 센다 -> 협동전 원본과 같은 빈 업그레이드 PrismaticBeam을 정의하고 지급.
- 코덱스 검토: 백인대장 그림자 돌진/기절 효과가 협동전 보라준 위신 검증기 2개(TargetNonUnstoppableWithoutVorazunStasisPrestige,
  TargetMassiveOrHeroicOrUnstoppableWithoutVorazunStasisPrestige)를 참조하는데 맵·의존성에 없다 -> 위신 조건을 뺀 같은 검증기로 정의
  (저지 불가 대상 제외 / 거대·영웅·저지 불가면 기절 대신 감속). 분광 정렬은 협동전 원본도 표시용 패시브(시전 능력 아님).
Usage: build_v01712.py <0.17.11 zip> <out>"""
import sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.17.11', b'version=0.17.12'
G = 'TZeratul02.SC2Map/'
UPG = '''    <CUpgrade id="PrismaticBeam">
        <EditorCategories value="Race:Protoss,UpgradeType:SpellResearch" />
    </CUpgrade>
'''
VAL = '''    <CValidatorCombine id="TargetNonUnstoppableWithoutVorazunStasisPrestige">
        <ResultFailed value="CantTargetUnstoppableUnits" />
        <CombineArray value="TargetIsNotUnstoppable" />
    </CValidatorCombine>
    <CValidatorCombine id="TargetMassiveOrHeroicOrUnstoppableWithoutVorazunStasisPrestige">
        <Type value="And" />
        <CombineArray value="TargetMassiveOrHeroicOrUnstoppable" />
    </CValidatorCombine>
'''
A = '    gf_rmUnitUpgAdd(1, "ZealotResearchShadowCharge");\n'
B = A + '    gf_rmUnitUpgAdd(1, "ZealotResearchShadowStun");\n    gf_rmUnitUpgAdd(1, "PrismaticBeam");\n'


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        f = G + 'base.sc2data/gamedata/upgradedata.xml'; t = z.read(f).decode('utf-8-sig')
        assert 'id="PrismaticBeam"' not in t and 'id="ZealotResearchShadowStun"' in t and t.count('</Catalog>') == 1
        rep[f] = t.replace('</Catalog>', UPG + '</Catalog>').encode('utf-8')
        f = G + 'base.sc2data/gamedata/validatordata.xml'; t = z.read(f).decode('utf-8-sig')
        assert 'WithoutVorazunStasisPrestige"' not in t and t.count('</Catalog>') == 1
        rep[f] = t.replace('</Catalog>', VAL + '</Catalog>').encode('utf-8')
        f = G + 'mapscript.galaxy'; t = z.read(f).decode('utf-8-sig'); a, b = A, B
        if '\r\n' in t: a, b = a.replace('\n', '\r\n'), b.replace('\n', '\r\n')
        assert t.count(a) == 1; rep[f] = t.replace(a, b).encode('utf-8')
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as o:
            for i in z.infolist():
                o.writestr(i, rep.get(i.filename, z.read(i.filename)))
    with zipfile.ZipFile(out) as o: assert o.testzip() is None
    print('ok', out)


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
