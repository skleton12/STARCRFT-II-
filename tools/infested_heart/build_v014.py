#!/usr/bin/env python3
"""감염된 심장 0.1.4 — 감염된 건설로봇·감염된 병영·기술실(기술 반응로)·감염된 거주민/해병 생산.

사용자 지시 (2026-12-13):
  "6명 드론 대신 3 드론 3 감염된 건설로봇으로 해줘 대신 건설 가능한건 병영 병영은 2중 기술실 업글 가능
   기술실은 기술반응로와 같은 역활 병영에서 감염된 거주민과 해병이 나옴 거주민은 150미네랄에 나오는건 10마리 해병은 50에 1마리"

바꾼 것
  - 실험실 쥐의 '일벌레 6마리가 실험실에서 나오는' 장면: 4~6번째를 건설로봇(SCV)으로 바꾼다. 원본처럼 장면 끝에 플레이어 1로 넘긴다.
  - 건설로봇은 이 맵에서만 이름 '감염된 건설로봇', 초록빛. 원본 SCV 데이터를 그대로 쓴다 (채취·건설 동작 유지).
    건설 목록은 감염된 병영 하나만 (TerranBuild 4번 칸 → IH_InfestedBarracks, 나머지 명령은 플레이어 1에게 금지).
    원작 병영 요구조건(보급고)은 지움.
  - 감염된 병영 IH_InfestedBarracks: 원작 병영과 같은 크기·생명력 1000·건설비 150·건설 60초. 새 건물이라 원작 병영의 테란 생산·
    멩스크 메뉴가 섞이지 않는다. 외형은 병영 + 자날 '헤이븐의 몰락' 감염 덩어리(InfestationBarracks). 이륙 없음.
    생산 (IH_InfestedBarracksTrain):
      감염된 거주민 10마리 — 광물 150 (한 마리 15 × 10), 25초 (시험값)
      감염된 해병 1마리 — 광물 50, 18초 (시험값)
    인구수는 두 유닛 모두 원작대로 0.
  - 기술실 = 자날 캠페인 기술 반응로(BarracksTechReactor). 붙이면 원작 반응로처럼 두 개씩 동시 생산 (원작 ReactorQueue).
    이 맵에서 이름은 '기술실'. 비용 광물 100·가스 0 (실험실 쥐에 가스가 없음, 시험값), 25초. 테란 연구 버튼은 플레이어 1에게 금지.
    "2중 기술실"은 기술실+반응로 두 역할을 하는 기술 반응로로 읽었다 (사용자 확인 대기).

사용: python3 tools/infested_heart/build_v014.py <0.1.3 zip> <출력 zip>
"""
import os, re, shutil, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_v011 as v011

OLD, NEW = '0.1.3', '0.1.4'
MAP = v011.MAP
CIVILIAN_BATCH = 10          # 사용자
CIVILIAN_EACH_COST = 15      # 150 / 10 (사용자)
MARINE_COST = 50             # 사용자
CIVILIAN_TIME, MARINE_TIME = 25, 18          # 시험값
TECHLAB_MINERALS, TECHLAB_TIME = 100, 25     # 시험값 (가스 없음)
BARRACKS_BUILD_INDEX = 3                     # TerranBuild Build4 (0부터)

UNITS = '''    <CUnit id="IH_InfestedBarracks">
        <DeathRevealRadius value="3"/>
        <Facing value="315"/>
        <Race value="Zerg"/>
        <Mob value="Campaign"/>
        <FogVisibility value="Snapshot"/>
        <LifeStart value="1000"/>
        <LifeMax value="1000"/>
        <LifeArmor value="1"/>
        <LifeArmorName value="Unit/LifeArmorName/TerranBuildingPlating"/>
        <StationaryTurningRate value="719.4726"/>
        <TurningRate value="719.4726"/>
        <CostCategory value="Technology"/>
        <CostResource index="Minerals" value="150"/>
        <AttackTargetPriority value="11"/>
        <Radius value="1.75"/>
        <SeparationRadius value="1.75"/>
        <Footprint value="Footprint3x3Contour"/>
        <PlacementFootprint value="Footprint3x3"/>
        <ScoreMake value="150"/>
        <ScoreKill value="150"/>
        <ScoreResult value="BuildOrder"/>
        <SubgroupPriority value="3"/>
        <MinimapRadius value="1.75"/>
        <EditorCategories value="ObjectType:Structure,ObjectFamily:Campaign"/>
        <FlagArray index="Turnable" value="0"/>
        <FlagArray index="PreventDefeat" value="1"/>
        <FlagArray index="PreventDestroy" value="1"/>
        <FlagArray index="UseLineOfSight" value="1"/>
        <FlagArray index="TownAlert" value="1"/>
        <FlagArray index="NoPortraitTalk" value="1"/>
        <FlagArray index="ArmorDisabledWhileConstructing" value="1"/>
        <Attributes index="Armored" value="1"/>
        <Attributes index="Biological" value="1"/>
        <Attributes index="Structure" value="1"/>
        <PlaneArray index="Ground" value="1"/>
        <Collide index="Burrow" value="1"/>
        <Collide index="Ground" value="1"/>
        <Collide index="Structure" value="1"/>
        <Collide index="RoachBurrow" value="1"/>
        <Collide index="ForceField" value="1"/>
        <Collide index="Small" value="1"/>
        <Sight value="9"/>
        <AbilArray Link="BuildInProgress"/>
        <AbilArray Link="que5"/>
        <AbilArray Link="IH_InfestedBarracksTrain"/>
        <AbilArray Link="Rally"/>
        <AbilArray Link="IH_InfestedAddOn"/>
        <BehaviorArray Link="ReactorQueue"/>
        <CardLayouts>
            <LayoutButtons Face="IH_TrainInfestedCivilians" Type="AbilCmd" AbilCmd="IH_InfestedBarracksTrain,Train1" Row="0" Column="0"/>
            <LayoutButtons Face="IH_TrainInfestedMarine" Type="AbilCmd" AbilCmd="IH_InfestedBarracksTrain,Train2" Row="0" Column="1"/>
            <LayoutButtons Face="Rally" Type="AbilCmd" AbilCmd="Rally,Rally1" Row="1" Column="4"/>
            <LayoutButtons Face="SelectBuilder" Type="SelectBuilder" Row="1" Column="3"/>
            <LayoutButtons Face="IH_TechLab" Type="AbilCmd" AbilCmd="IH_InfestedAddOn,Build1" Row="2" Column="0"/>
            <LayoutButtons Face="Halt" Type="AbilCmd" AbilCmd="BuildInProgress,Halt" Row="2" Column="3"/>
            <LayoutButtons Face="Cancel" Type="AbilCmd" AbilCmd="que5,CancelLast" Row="2" Column="4"/>
            <LayoutButtons Face="Cancel" Type="AbilCmd" AbilCmd="IH_InfestedAddOn,Halt" Row="2" Column="4"/>
            <LayoutButtons Face="CancelBuilding" Type="AbilCmd" AbilCmd="BuildInProgress,Cancel" Row="2" Column="4"/>
        </CardLayouts>
        <TechTreeProducedUnitArray value="InfestedCivilian"/>
        <TechTreeProducedUnitArray value="InfestedTerranCampaign"/>
    </CUnit>
    <CUnit id="InfestedCivilian">
        <CostResource index="Minerals" value="%d"/>
    </CUnit>
    <CUnit id="InfestedTerranCampaign">
        <CostResource index="Minerals" value="%d"/>
    </CUnit>
    <CUnit id="BarracksTechReactor">
        <CostResource index="Minerals" value="%d"/>
        <CostResource index="Vespene" value="0"/>
        <AddedOnArray UnitLink="IH_InfestedBarracks" BehaviorLink="BarracksReactor"/>
    </CUnit>
''' % (CIVILIAN_EACH_COST, MARINE_COST, TECHLAB_MINERALS)

ABILS = '''    <CAbilTrain id="IH_InfestedBarracksTrain">
        <EditorCategories value="Race:Zerg,AbilityorEffectType:Units"/>
        <InfoArray index="Train1" Time="%d">
            <Button DefaultButtonFace="IH_TrainInfestedCivilians"/>
%s        </InfoArray>
        <InfoArray index="Train2" Time="%d">
            <Button DefaultButtonFace="IH_TrainInfestedMarine"/>
            <Unit value="InfestedTerranCampaign"/>
        </InfoArray>
    </CAbilTrain>
    <CAbilBuild id="IH_InfestedAddOn" parent="TerranAddOns">
        <InfoArray index="Build1" Unit="BarracksTechReactor" Time="%d">
            <Button DefaultButtonFace="IH_TechLab" State="Available" Requirements=""/>
        </InfoArray>
        <InfoArray index="Build2" Unit=""/>
    </CAbilBuild>
    <CAbilBuild id="TerranBuild">
        <InfoArray index="Build4" Unit="IH_InfestedBarracks">
            <Button Requirements=""/>
        </InfoArray>
    </CAbilBuild>
''' % (CIVILIAN_TIME, ''.join('            <Unit value="InfestedCivilian"/>\n' for _ in range(CIVILIAN_BATCH)), MARINE_TIME, TECHLAB_TIME)

BUTTONS = '''    <CButton id="IH_TrainInfestedCivilians">
        <Icon value="Assets\\Textures\\btn-ability-zerg-neuralparasite-color.dds"/>
        <AlertIcon value="Assets\\Textures\\btn-ability-zerg-neuralparasite-color.dds"/>
        <Name value="Button/Name/IH_TrainInfestedCivilians"/>
        <Tooltip value="Button/Tooltip/IH_TrainInfestedCivilians"/>
        <Hotkey value="Button/Hotkey/IH_TrainInfestedCivilians"/>
    </CButton>
    <CButton id="IH_TrainInfestedMarine">
        <Icon value="Assets\\Textures\\btn-unit-zerg-infestedmarine.dds"/>
        <AlertIcon value="Assets\\Textures\\btn-unit-zerg-infestedmarine.dds"/>
        <Name value="Button/Name/IH_TrainInfestedMarine"/>
        <Tooltip value="Button/Tooltip/IH_TrainInfestedMarine"/>
        <Hotkey value="Button/Hotkey/IH_TrainInfestedMarine"/>
    </CButton>
    <CButton id="IH_TechLab">
        <Icon value="Assets\\Textures\\btn-building-terran-techreactor.dds"/>
        <AlertIcon value="Assets\\Textures\\btn-building-terran-techreactor.dds"/>
        <Name value="Button/Name/IH_TechLab"/>
        <Tooltip value="Button/Tooltip/IH_TechLab"/>
        <Hotkey value="Button/Hotkey/IH_TechLab"/>
    </CButton>
'''

# 실제 유닛 액터를 부모로 쓰지 않는다 (템플릿 TerranBuilding). 템플릿이 찾는 ##unitName## 모델·액터는 병영 것으로 직접 지정.
ACTORS = '''    <CActorUnit id="IH_InfestedBarracks" parent="TerranBuilding" unitName="IH_InfestedBarracks">
        <Model value="Barracks"/>
        <BuildModel value="Barracks"/>
        <PlacementModel value="BarracksPlacement"/>
        <PortraitModel value="BarracksPortrait"/>
        <DeathArray index="Normal" ModelLink="BarracksDeath" SoundLink="Barracks_Explode"/>
        <DeathArray index="UnderConstruction" ModelLink="TerranLargeBuildingDeath" SoundLink="Barracks_Explode"/>
        <EventDataFootprint Actor="UnitFootprint" Model="BarracksFootprint"/>
        <UnitIcon value="Assets\\Textures\\btn-building-terran-barracks.dds"/>
        <HeroIcon value="Assets\\Textures\\btn-building-terran-barracks.dds"/>
        <GroupIcon>
            <Image value="Assets\\Textures\\Wireframe-Terran-Barracks.dds"/>
        </GroupIcon>
        <Wireframe>
            <Image value="Assets\\Textures\\Wireframe-Terran-Barracks.dds"/>
        </Wireframe>
        <BarOffset value="155"/>
        <BarWidth value="160"/>
        <NameOffset value="110"/>
        <SoundArray index="Birth" value=""/>
        <SoundArray index="Ready" value="Barracks_Ready"/>
        <SoundArray index="Help" value=""/>
        <SoundArray index="What" value="Barracks_What"/>
        <SoundArray index="Yes" value=""/>
        <SoundArray index="Attack" value=""/>
        <SoundArray index="Pissed" value=""/>
        <On Terms="UnitBirth.IH_InfestedBarracks" Send="Create InfestationBarracks"/>
    </CActorUnit>
    <CActorModel id="IH_InfestedBarracksBuild" parent="TerranBuildingBuild">
        <Model value="BarracksBuild"/>
    </CActorModel>
    <CActorUnit id="SCV">
        <On Terms="ActorCreation" Send="SetTintColor 130,255,110"/>
    </CActorUnit>
'''

STRINGS = [
    ('Unit/Name/SCV', '감염된 건설로봇', 'Infested SCV'),
    ('Unit/Name/IH_InfestedBarracks', '감염된 병영', 'Infested Barracks'),
    ('Unit/Name/InfestedCivilian', '감염된 거주민', 'Infested Civilian'),
    ('Unit/Name/BarracksTechReactor', '기술실', 'Tech Lab'),
    ('Button/Name/Barracks', '감염된 병영', 'Infested Barracks'),
    ('Button/Tooltip/Barracks', '감염된 거주민과 감염된 해병을 생산합니다. 기술실을 붙이면 두 개씩 동시에 생산합니다.',
     'Produces Infested Civilians and Infested Marines. With a Tech Lab attached, it produces two at a time.'),
    ('Button/Name/IH_TrainInfestedCivilians', '감염된 거주민 10마리', '10 Infested Civilians'),
    ('Button/Tooltip/IH_TrainInfestedCivilians', '감염된 거주민 10마리를 한꺼번에 내보냅니다. 약하지만 수로 밀어붙입니다.',
     'Releases 10 Infested Civilians at once. Weak alone, overwhelming in numbers.'),
    ('Button/Name/IH_TrainInfestedMarine', '감염된 해병', 'Infested Marine'),
    ('Button/Tooltip/IH_TrainInfestedMarine', '감염된 해병 1마리를 생산합니다. 지상·공중을 공격합니다.',
     'Trains 1 Infested Marine. Attacks ground and air.'),
    ('Button/Name/IH_TechLab', '기술실', 'Tech Lab'),
    ('Button/Tooltip/IH_TechLab', '병영에 기술실을 붙입니다. 기술 반응로처럼 감염 유닛을 두 개씩 동시에 생산할 수 있게 됩니다.',
     'Attaches a Tech Lab. Like a Tech Reactor, it lets the Barracks produce two infested units at a time.'),
]
HOTKEYS = [('Button/Hotkey/IH_TrainInfestedCivilians', 'C'), ('Button/Hotkey/IH_TrainInfestedMarine', 'A'),
           ('Button/Hotkey/IH_TechLab', 'X')]

SCRIPT = '''void gf_IH_RescueSCVs () {
    unitgroup lv_g;
    unit lv_u;
    int lv_i;
    lv_g = UnitGroup("SCV", gv_pLAYER_02_DOMINION2, RegionEntireMap(), UnitFilter(0, 0, (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))), 0);
    lv_i = UnitGroupCount(lv_g, c_unitCountAll);
    while (lv_i >= 1) {
        lv_u = UnitGroupUnit(lv_g, lv_i);
        libNtve_gf_RescueUnit(lv_u, gv_pLAYER_01_USER, true);
        lv_i = lv_i - 1;
    }
}

void gf_IH_TechSetup () {
    int lv_i;
    lv_i = 0;
    while (lv_i <= 29) {
        TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("TerranBuild", lv_i), (lv_i == %d));
        lv_i = lv_i + 1;
    }
    lv_i = 0;
    while (lv_i <= 9) {
        TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("BarracksTechLabResearch", lv_i), false);
        TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("MercCompoundResearch", lv_i), false);
        lv_i = lv_i + 1;
    }
    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("IH_InfestedBarracksTrain", 0), true);
    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("IH_InfestedBarracksTrain", 1), true);
    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("IH_InfestedAddOn", 0), true);
    TechTreeUnitAllow(gv_pLAYER_01_USER, "SCV", true);
    TechTreeUnitAllow(gv_pLAYER_01_USER, "IH_InfestedBarracks", true);
    TechTreeUnitAllow(gv_pLAYER_01_USER, "BarracksTechReactor", true);
    TechTreeUnitAllow(gv_pLAYER_01_USER, "InfestedCivilian", true);
}

''' % BARRACKS_BUILD_INDEX


def once(text, old, new):
    assert text.count(old) == 1, (old[:80], text.count(old))
    return text.replace(old, new)


def patch_script(path):
    t = open(path, encoding='utf-8').read()
    t = once(t, 'void gf_IH_SpawnHero () {', SCRIPT + 'void gf_IH_SpawnHero () {')
    t = once(t, '    if (gv_IH_hero != null) {\n        return;\n    }\n',
             '    if (gv_IH_hero != null) {\n        return;\n    }\n    gf_IH_TechSetup();\n')
    # 실험실에서 나오는 일벌레 4~6번째 → 건설로봇
    for n in ('04', '05', '06'):
        t = once(t, f'libNtve_gf_CreateUnitsWithDefaultFacing(1, "Drone", 0, gv_pLAYER_02_DOMINION2, PointFromId(108));\n        gv_extraDroneUnit{n} = UnitLastCreated();',
                 f'libNtve_gf_CreateUnitsWithDefaultFacing(1, "SCV", 0, gv_pLAYER_02_DOMINION2, PointFromId(108));\n        gv_extraDroneUnit{n} = UnitLastCreated();')
    t = once(t, '    libNtve_gf_ShowHideUnit(UnitFromId(973), true);\n    auto28D43D28_g = ',
             '    libNtve_gf_ShowHideUnit(UnitFromId(973), true);\n    gf_IH_RescueSCVs();\n    auto28D43D28_g = ')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = sys.argv[1], sys.argv[2]
    stage = tempfile.mkdtemp()
    with zipfile.ZipFile(src) as z:
        z.extractall(stage)
    meta = os.path.join(stage, 'metadata.txt')
    m = once(open(meta, encoding='utf-8').read(), f'version={OLD}\n', f'version={NEW}\n')
    with open(meta, 'w', encoding='utf-8', newline='\n') as f:
        f.write(m)
    mapdir = os.path.join(stage, MAP)
    gd = os.path.join(mapdir, 'base.sc2data', 'gamedata')
    v011.add_catalog(os.path.join(gd, 'unitdata.xml'), UNITS)
    v011.add_catalog(os.path.join(gd, 'abildata.xml'), ABILS)
    v011.add_catalog(os.path.join(gd, 'buttondata.xml'), BUTTONS)
    v011.add_catalog(os.path.join(gd, 'actordata.xml'), ACTORS)
    patch_script(os.path.join(mapdir, 'mapscript.galaxy'))
    v011.STRINGS[:] = STRINGS
    v011.HOTKEYS[:] = HOTKEYS
    v011.patch_strings(mapdir)
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(meta, 'metadata.txt')
        for base, _, files in os.walk(mapdir):
            for fn in sorted(files):
                p = os.path.join(base, fn)
                z.write(p, os.path.relpath(p, stage))
    shutil.rmtree(stage)
    print(out)


if __name__ == '__main__':
    main()
