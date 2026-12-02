#!/usr/bin/env python3
"""0.19.3 -> 0.19.4: 제라툴 미션 우주관문 비행 유닛·이한리 거신 대공 (사용자 2026-12-02
"불사조 이한리스킨인데 불사조 능력(공허의 유산)+ 정화자 불사조 능력으로 그리고 아마 공중유닛 없을거임 그거 불사조처럼 합쳐줘 유닛 능력",
선택 "공허 포격기·우주모함도", "이한리 거신은 공중도 공격 가능하게 해줘 공중공격은 탈다림거신의 공격으로 스플레쉬 데미지 있게").

TZeratul02·03·04 (플레이어 1만):
  - 공허의 유산 층이 우주관문 카드에 커세어·중재자·폭풍함(막힌 칸)을 같은 자리에 덧붙여 놓았다.
  - 플레이어 1이 만드는 유닛(StargateTrain Train1/Train5/Train3)과 원작 불사조·공허 포격기·우주모함(보급을 쓰고 명령이 없을 때)을 바꾼다:
      불사조 -> 아이어 불사조(PhoenixAiur: 중력자 광선 두 가지) + 정화자 신기루의 위상 장갑(VoidPhoenixPhasingArmor, 스크립트가 플레이어 1 유닛에만 붙임)
      공허 포격기 -> 탈다림 파멸자(VoidRayTaldarim: 튕기는 광선·주변 공격) + 네라짐 공허 포격기의 긴 사거리(튕기는 광선 사거리 +2, 업그레이드 RM19_AirMerge)
      우주모함 -> 아이어 우주모함(CarrierAiur: 요격기·수리 드론) + 탈다림 우주모함의 초공간 도약(CarrierHyperjump, (2,2), RM19_AirMerge가 있는 플레이어 1만 버튼)
    우주관문 카드는 원작 불사조·우주모함·공허 포격기 칸(2·3·5)의 얼굴을 새 유닛으로, 공허 캠페인이 덧붙인 6·7·8칸은 지운다(코덱스 검토).
    차원 소환 연출이 끝나면 원작이 모델을 되돌려서, 표식(RM18_HasSkin)이 있으면 그때 다시 이한리로 바꾼다.
    외형은 플레이어 1만 RM17_Skin -> 이한리(Phoenix/VoidRay/Carrier_Ihanrii, 자날 전쟁 상자 모델, 경로 직접 적음 — 게임 확인 필요).
  - 03·04 이한리 정화자 거신: 공중 무기 RM19_ColAirBeam = 탈다림 거신(분노수호자) 충전 광선(ColossusTaldarimLM, 피해 100·사거리 10·3초)
    공중만 + 맞은 곳 반경 1.5 공중 범위 피해 50(대상 제외, 시험값). 무기는 꺼 두고 플레이어 1 업그레이드 RM19_ColAir가 켠다
    (정화자 동맹 거신은 그대로).
Game not run.

Usage: python3 tools/build_v0194.py <0.19.3 zip> <new output zip>
"""
import copy, sys, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
from build_v051 import set_strings

OLD, NEW = b'version=0.19.3', b'version=0.19.4'
MAPS = ('TZeratul02', 'TZeratul03', 'TZeratul04')
COL_MAPS = ('TZeratul03', 'TZeratul04')
GD = '.SC2Map/base.sc2data/gamedata/'

UNIT = '''    <CUnit id="Stargate">
        <CardLayouts index="0">
            <LayoutButtons index="2" Face="PhoenixAiur" Type="AbilCmd" AbilCmd="StargateTrain,Train1" Row="0" Column="0" />
            <LayoutButtons index="3" Face="CarrierAiur" Type="AbilCmd" AbilCmd="StargateTrain,Train3" Row="0" Column="2" />
            <LayoutButtons index="5" Face="VoidRayTaldarim" Type="AbilCmd" AbilCmd="StargateTrain,Train5" Row="0" Column="1" />
            <LayoutButtons index="6" removed="1" />
            <LayoutButtons index="7" removed="1" />
            <LayoutButtons index="8" removed="1" />
        </CardLayouts>
    </CUnit>
    <CUnit id="VoidRayTaldarim">
        <CardLayouts index="0">
            <LayoutButtons Face="VoidRayVoidPrismaticRange" Type="Passive" Requirements="RM19_HaveAirMerge" Row="2" Column="1" />
        </CardLayouts>
    </CUnit>
    <CUnit id="CarrierAiur">
        <AbilArray Link="CarrierHyperjump" />
        <CardLayouts index="0">
            <LayoutButtons Face="CarrierHyperjump" Type="AbilCmd" AbilCmd="CarrierHyperjump,Execute" Requirements="RM19_HaveAirMerge" Row="2" Column="2" />
        </CardLayouts>
    </CUnit>
'''
REQ = '''    <CRequirement id="RM19_HaveAirMerge">
        <NodeArray index="Show" Link="RM19_AirMergeCount" />
        <NodeArray index="Use" Link="RM19_AirMergeCount" />
    </CRequirement>
'''
REQNODE = '''    <CRequirementCountUpgrade id="RM19_AirMergeCount">
        <Count Link="RM19_AirMerge" State="CompleteOnly" />
    </CRequirementCountUpgrade>
'''
UPGRADE_AIR = '''    <CUpgrade id="RM19_AirMerge">
        <EditorCategories value="Race:Protoss,UpgradeType:Talents" />
        <Flags index="UpgradeCheat" value="0" />
        <EffectArray Reference="Weapon,VoidRayChargeBeamBounce,Range" Value="2" />
    </CUpgrade>
'''
UNIT_COL = '''    <CUnit id="ColossusPurifier">
        <WeaponArray Link="RM19_ColAirBeam" />
    </CUnit>
'''
WEAPON = '''    <CWeaponLegacy id="RM19_ColAirBeam">
        <EditorCategories value="Race:Protoss" />
        <Icon value="Assets\\Textures\\btn-upgrade-protoss-airweaponslevel0.dds" />
        <Effect value="RM19_ColAirSet" />
        <DisplayEffect value="ColossusTaldarimDamage" />
        <DisplayAttackCount value="1" />
        <TargetFilters value="Air,Visible;Missile,Stasis,Dead,Hidden,Invulnerable" />
        <AcquirePrioritization value="ByDistanceFromTarget" />
        <Range value="10" />
        <RangeSlop value="0" />
        <Arc value="90" />
        <Period value="3" />
        <DamagePoint value="2" />
        <AllowedMovement value="Moving" />
        <Options index="OnlyFireWhileInAttackOrder" value="0" />
        <Options index="OnlyFireAtAttackOrderTarget" value="0" />
        <Options index="Disabled" value="1" />
        <Options index="Hidden" value="1" />
    </CWeaponLegacy>
'''
EFFECT = '''    <CEffectSet id="RM19_ColAirSet">
        <EditorCategories value="Race:Protoss" />
        <EffectArray value="ColossusTaldarimLM" />
        <EffectArray value="RM19_ColAirDelay" />
    </CEffectSet>
    <CEffectCreatePersistent id="RM19_ColAirDelay">
        <EditorCategories value="Race:Protoss" />
        <WhichLocation Value="TargetUnit" />
        <ExpireDelay value="0.5" />
        <FinalEffect value="RM19_ColAirSplash" />
    </CEffectCreatePersistent>
    <CEffectEnumArea id="RM19_ColAirSplash">
        <EditorCategories value="Race:Protoss" />
        <SearchFilters value="Air;Player,Ally,Neutral,Missile,Stasis,Dead,Hidden,Invulnerable" />
        <AreaArray Radius="1.5" Effect="RM19_ColAirSplashDamage" />
        <ExcludeArray Value="Target" />
    </CEffectEnumArea>
    <CEffectDamage id="RM19_ColAirSplashDamage" parent="DU_WEAP">
        <EditorCategories value="Race:Protoss" />
        <Kind value="Splash" />
        <Amount value="50" />
        <Death value="Fire" />
    </CEffectDamage>
'''
UPGRADE = '''    <CUpgrade id="RM19_ColAir">
        <EditorCategories value="Race:Protoss,UpgradeType:Talents" />
        <Flags index="UpgradeCheat" value="0" />
        <EffectArray Operation="Set" Reference="Weapon,RM19_ColAirBeam,Options[Disabled]" Value="0" />
        <EffectArray Operation="Set" Reference="Weapon,RM19_ColAirBeam,Options[Hidden]" Value="0" />
    </CUpgrade>
'''
ACTOR = '''    <CActorUnit id="PhoenixAiur">
        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap Phoenix_Ihanrii" />
        <On Terms="AnimDone; AnimName Spell; ValidateUnit RM18_HasSkin" Send="ModelSwap Phoenix_Ihanrii" />
    </CActorUnit>
    <CActorUnit id="VoidRayTaldarim">
        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap VoidRay_Ihanrii" />
        <On Terms="AnimDone; AnimName Spell; ValidateUnit RM18_HasSkin" Send="ModelSwap VoidRay_Ihanrii" />
    </CActorUnit>
    <CActorUnit id="CarrierAiur">
        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap Carrier_Ihanrii" />
        <On Terms="AnimDone; AnimName Spell; ValidateUnit RM18_HasSkin" Send="ModelSwap Carrier_Ihanrii" />
    </CActorUnit>
'''
MODEL = ''.join(f'''    <CModel id="{u}_Ihanrii" parent="{u}Base">
        <Model value="Assets\\\\Units\\\\Protoss\\\\{u}_Ihanrii\\\\{u}_Ihanrii.m3" />
    </CModel>
''' for u in ('Phoenix', 'VoidRay', 'Carrier')).replace('\\\\', '\\')
STRINGS = {'Weapon/Name/RM19_ColAirBeam': ('충전 광선 (공중)', 'Charged Beam (Air)')}

S_ALLOW = '''    TechTreeUnitAllow(1, "ZeratulObserver", TechTreeUnitIsAllowed(1, "Observer"));
'''
S_ALLOW_NEW = S_ALLOW + '''    TechTreeUnitAllow(1, "PhoenixAiur", TechTreeUnitIsAllowed(1, "Phoenix"));
    TechTreeUnitAllow(1, "VoidRayTaldarim", TechTreeUnitIsAllowed(1, "VoidRay"));
    TechTreeUnitAllow(1, "CarrierAiur", TechTreeUnitIsAllowed(1, "Carrier"));
'''
S_TY = '''        ty = UnitGetType(u);
'''
S_TY_NEW = S_TY + '''        // 0.19.4: Stargate air units -> merged Void campaign units (player 1, supply-using, idle)
        if ((ty == "Phoenix" || ty == "VoidRay" || ty == "Carrier") && UnitTestState(u, c_unitStateUsingSupply) && UnitOrderCount(u) == 0 && !gv_inCinematic && !gv_gameOver) {
            if (ty == "Phoenix") { libNtve_gf_ReplaceUnit(u, "PhoenixAiur", libNtve_ge_ReplaceUnitOptions_OldUnitsRelative); }
            else if (ty == "VoidRay") { libNtve_gf_ReplaceUnit(u, "VoidRayTaldarim", libNtve_ge_ReplaceUnitOptions_OldUnitsRelative); }
            else { libNtve_gf_ReplaceUnit(u, "CarrierAiur", libNtve_ge_ReplaceUnitOptions_OldUnitsRelative); }
            continue;
        }
        if (ty == "PhoenixAiur" && !UnitHasBehavior2(u, "VoidPhoenixPhasingArmor")) { UnitBehaviorAdd(u, "VoidPhoenixPhasingArmor", u, 1); }
'''
S_SKIN = 'ty == "VoidRay" || '
S_SKIN_NEW = 'ty == "VoidRay" || ty == "PhoenixAiur" || ty == "VoidRayTaldarim" || ty == "CarrierAiur" || '
S_UNITS = '''    gf_rmUnitUpgAdd(1, "ZeratulSentryEnergyRegen");
'''
S_UNITS_NEW = S_UNITS + '''    CatalogFieldValueSet(c_gameCatalogAbil, "StargateTrain", "InfoArray[Train1].Unit[0]", 1, "PhoenixAiur");
    CatalogFieldValueSet(c_gameCatalogAbil, "StargateTrain", "InfoArray[Train5].Unit[0]", 1, "VoidRayTaldarim");
    CatalogFieldValueSet(c_gameCatalogAbil, "StargateTrain", "InfoArray[Train3].Unit[0]", 1, "CarrierAiur");
'''


def sub1(t, a, b):
    assert t.count(a) == 1, (a[:70], t.count(a)); return t.replace(a, b)


def insert_end(raw, block):
    t = raw.decode('utf-8-sig'); i = t.rindex('</Catalog>')
    nl = '\r\n' if '\r\n' in t else '\n'
    return (t[:i] + block.replace('\n', nl) + t[i:]).encode('utf-8')


def ids_absent(raw, block):
    import re
    have = set(re.findall(r'<C\w+ id="([^"]+)"', raw.decode('utf-8-sig')))
    new = re.findall(r'<C\w+ id="([^"]+)"', block)
    assert not (have & set(new)), have & set(new)


def script(raw, col):
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    t = sub1(t, S_ALLOW, S_ALLOW_NEW)
    a = t.index('bool gt_rm17Tick_Func'); b = t.index('\n}\n', a)
    body = t[a:b]
    body = sub1(body, S_SKIN, S_SKIN_NEW)
    body = sub1(body, S_TY, S_TY_NEW)
    t = t[:a] + body + t[b:]
    t = sub1(t, S_UNITS, S_UNITS_NEW + '    gf_rmUnitUpgAdd(1, "RM19_AirMerge");\n' + ('    gf_rmUnitUpgAdd(1, "RM19_ColAir");\n' if col else ''))
    return t.replace('\n', '\r\n').encode('utf-8')


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert z.testzip() is None and OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        for m in MAPS:
            col = m in COL_MAPS
            g = m + GD
            files = {
                'unitdata.xml': UNIT + (UNIT_COL if col else ''),
                'actordata.xml': ACTOR,
                'modeldata.xml': MODEL,
            }
            files.update({'requirementdata.xml': REQ, 'requirementnodedata.xml': REQNODE,
                          'upgradedata.xml': UPGRADE_AIR + (UPGRADE if col else '')})
            if col:
                files.update({'weapondata.xml': WEAPON, 'effectdata.xml': EFFECT})
            for fn, block in files.items():
                raw = z.read(g + fn)
                ids_absent(raw, block)
                rep[g + fn] = insert_end(raw, block)
            rep[m + '.SC2Map/mapscript.galaxy'] = script(z.read(m + '.SC2Map/mapscript.galaxy'), col)
            if col:
                ko = m + '.SC2Map/kokr.sc2data/localizeddata/gamestrings.txt'
                k = set_strings(z.read(ko), {key: f'{a} /// {b}' for key, (a, b) in STRINGS.items()})
                V35.gate('kokr', k); rep[ko] = k
                for loc in V35.OTHER_LOCALES:
                    rep[f'{m}.SC2Map/{loc}.sc2data/localizeddata/gamestrings.txt'] = V35.other_locale(k)
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist():
                    w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__':
    build(*sys.argv[1:])
