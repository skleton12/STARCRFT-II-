#!/usr/bin/env python3
"""감염된 심장 0.1.1 — 실험실 쥐 원본 + 영웅 '불결한 존재' (감염충·파멸충 능력).

사용자 지시 (2026-12-13):
  - "컨셉 그대로 0.1.1부터 시작해 불결한존재에 파멸충 능력과 감염충 능력이 있으면 좋겠음"
  - "역병과 진균번식이 테란이 맞으면 감염 저그나 플토는 공생충 토해내는걸로"
  - 이전 확정 (2026-12-09~10): 영웅 불결한 존재(감염충), 돌연변이 계열 스킨, 일반 감염충보다 강하게,
    해병 → 감염된 해병, 그 밖의 테란 → 감염된 테란, 저그·프로토스 → 공생충.

이 판에 넣은 것 (한 판에 기능 하나 원칙: 영웅만)
  - 영웅 IH_DefiledOne '불결한 존재 /// The Unclean One'. 시작 일벌레 옆에 플레이어 1 소유로 생성.
    외형: 감염충 원시 수집 스킨(Infestor_CollectionSkin_Primal) + 크기 1.3배 (시험 적용, 스킨 후보 결정 대기).
    능력치 (시험값, 일반 군심 캠페인 감염충 = 생명력 150·에너지 200·재생 0.5625·속도 2.25):
      생명력 400, 방어력 2, 생명력 재생 0.5, 에너지 시작 150·최대 250·재생 0.9, 이동 속도 2.75.
  - 감염충 능력: 진균 번식(IH_FungalGrowth, 원작 효과 + 감염 표식), 신경 기생충(군심 캠페인 NPSwarm),
    감염된 테란(InfestedTerrans).
  - 파멸충 능력: 납치(Yoink), 실명 구름(BlindingCloud), 소모(군심 캠페인 ViperConsumption).
  - 새 능력 역병(IH_Plague): 반경 2.5 적에게 10초 동안 초당 7 피해 + 감염 표식. 에너지 75 (시험값).
  - 감염 표식(IH_SporeMark, 12초): 표식이 있는 적이 죽으면 스크립트가 플레이어 1 소유로 생성한다.
      해병(Marine) → 감염된 해병 (InfestedTerranCampaign: 자날 캠페인 감염된 해병 외형, 이 맵에서만 이름을 '감염된 해병'으로)
      그 밖의 테란 종족 유닛 → 감염된 테란 (InfestorTerran)
      저그·프로토스 → 공생충 2기 (Broodling)
    건물·영웅은 제외. 생성 유닛 수명: 감염된 해병·테란 InfestedTerranTimedLife(군심 30초), 공생충 BroodlingFate(8초).
  - 업적 끄기 AchievementsDisable(1).

넣지 않은 것 (다음 판): 건물 감염·감염된 사령부·감염된 SCV·애벌레(0.1.2), 기생 폭탄(공허 데이터라 군심 맵에 없음),
  영웅 부활, 적 방어 병력 추가. StarCoop 의존성 넣지 않음 (이전 판 메뉴바 사라짐 원인).

사용: python3 tools/infested_heart/build_v011.py <원본 zlab01.sc2map 폴더> <출력 zip>
원본 폴더: 사용자 드라이브 1wJa9D4-LvHm0PPnFDg8Whp1hgQaa0sZR (tools/drive_download.py 로 받음).
"""
import os, re, shutil, sys, tempfile, zipfile

VERSION = '0.1.1'
MAP = 'zlab01.SC2Map'
LOCALES = ['enus', 'dede', 'eses', 'esmx', 'frfr', 'itit', 'plpl', 'ptbr', 'ruru', 'zhcn', 'zhtw']
METADATA = [
    ('title', '감염된 심장 (Infested Heart)'),
    ('desc', '불결한 존재와 함께 다시 시작하는 군단의 심장 /// Heart of the Swarm with the Unclean One'),
    ('author', 'dy7043'),
    ('campaign', 'HotS'),
    ('version', VERSION),
]

# 영웅이 쓰는 능력 (명령 0번 = Execute)
HERO_ABILS = ['IH_FungalGrowth', 'NPSwarm', 'InfestedTerrans', 'IH_Plague', 'Yoink', 'BlindingCloud', 'ViperConsumption']

UNIT = '''    <CUnit id="IH_DefiledOne">
        <Race value="Zerg"/>
        <Mob value="Campaign"/>
        <DeathRevealRadius value="3"/>
        <LifeStart value="400"/>
        <LifeMax value="400"/>
        <LifeRegenRate value="0.5"/>
        <LifeArmor value="2"/>
        <LifeArmorName value="Unit/LifeArmorName/ZergGroundArmor"/>
        <EnergyStart value="150"/>
        <EnergyMax value="250"/>
        <EnergyRegenRate value="0.9"/>
        <Speed value="2.75"/>
        <SpeedMultiplierCreep value="1.3"/>
        <Acceleration value="1000"/>
        <LateralAcceleration value="46"/>
        <StationaryTurningRate value="999.8437"/>
        <TurningRate value="999.8437"/>
        <AttackTargetPriority value="20"/>
        <InnerRadius value="0.5"/>
        <Radius value="0.75"/>
        <SeparationRadius value="0.75"/>
        <MinimapRadius value="0.75"/>
        <Sight value="11"/>
        <SubgroupPriority value="30"/>
        <FlagArray index="PreventDestroy" value="1"/>
        <FlagArray index="UseLineOfSight" value="1"/>
        <FlagArray index="AlwaysThreatens" value="1"/>
        <FlagArray index="AICaster" value="1"/>
        <FlagArray index="ArmySelect" value="1"/>
        <PlaneArray index="Ground" value="1"/>
        <Collide index="Ground" value="1"/>
        <Collide index="ForceField" value="1"/>
        <Collide index="Small" value="1"/>
        <Attributes index="Armored" value="1"/>
        <Attributes index="Biological" value="1"/>
        <Attributes index="Psionic" value="1"/>
        <Attributes index="Heroic" value="1"/>
        <AbilArray Link="stop"/>
        <AbilArray Link="move"/>
        <AbilArray Link="IH_FungalGrowth"/>
        <AbilArray Link="NPSwarm"/>
        <AbilArray Link="InfestedTerrans"/>
        <AbilArray Link="IH_Plague"/>
        <AbilArray Link="Yoink"/>
        <AbilArray Link="BlindingCloud"/>
        <AbilArray Link="ViperConsumption"/>
        <CardLayouts>
            <LayoutButtons Face="Move" Type="AbilCmd" AbilCmd="move,Move" Row="0" Column="0"/>
            <LayoutButtons Face="Stop" Type="AbilCmd" AbilCmd="stop,Stop" Row="0" Column="1"/>
            <LayoutButtons Face="MoveHoldPosition" Type="AbilCmd" AbilCmd="move,HoldPos" Row="0" Column="2"/>
            <LayoutButtons Face="MovePatrol" Type="AbilCmd" AbilCmd="move,Patrol" Row="0" Column="3"/>
            <LayoutButtons Face="IH_FungalGrowth" Type="AbilCmd" AbilCmd="IH_FungalGrowth,Execute" Row="1" Column="0"/>
            <LayoutButtons Face="NPSwarm" Type="AbilCmd" AbilCmd="NPSwarm,Execute" Row="1" Column="1"/>
            <LayoutButtons Face="InfestedTerrans" Type="AbilCmd" AbilCmd="InfestedTerrans,Execute" Row="1" Column="2"/>
            <LayoutButtons Face="IH_Plague" Type="AbilCmd" AbilCmd="IH_Plague,Execute" Row="1" Column="3"/>
            <LayoutButtons Face="FaceEmbrace" Type="AbilCmd" AbilCmd="Yoink,Execute" Row="2" Column="0"/>
            <LayoutButtons Face="BlindingCloud" Type="AbilCmd" AbilCmd="BlindingCloud,Execute" Row="2" Column="1"/>
            <LayoutButtons Face="ViperConsumption" Type="AbilCmd" AbilCmd="ViperConsumption,Execute" Row="2" Column="2"/>
            <LayoutButtons Face="Cancel" Type="AbilCmd" AbilCmd="NPSwarm,Cancel" Row="2" Column="4"/>
        </CardLayouts>
        <EditorCategories value="ObjectType:Unit,ObjectFamily:Campaign"/>
        <KillDisplay value="Always"/>
        <RankDisplay value="Always"/>
    </CUnit>
'''

ABILS = '''    <CAbilEffectTarget id="IH_FungalGrowth" parent="FungalGrowth">
        <Effect index="0" value="IH_FungalSet"/>
        <CmdButtonArray index="Execute" DefaultButtonFace="IH_FungalGrowth"/>
    </CAbilEffectTarget>
    <CAbilEffectTarget id="IH_Plague">
        <EditorCategories value="Race:Zerg,AbilityorEffectType:Units"/>
        <Alignment value="Negative"/>
        <Effect index="0" value="IH_PlagueInitialSet"/>
        <Cost>
            <Vital index="Energy" value="75"/>
        </Cost>
        <Range value="9"/>
        <CursorEffect value="IH_PlagueSearch"/>
        <CmdButtonArray index="Execute" DefaultButtonFace="IH_Plague"/>
    </CAbilEffectTarget>
'''

EFFECTS = '''    <CEffectSet id="IH_FungalSet">
        <EditorCategories value="Race:Zerg"/>
        <TargetLocationType value="Point"/>
        <EffectArray value="FungalGrowthInitialSet"/>
        <EffectArray value="IH_SporeSearch"/>
    </CEffectSet>
    <CEffectEnumArea id="IH_SporeSearch">
        <EditorCategories value="Race:Zerg"/>
        <ImpactLocation Value="TargetPoint"/>
        <SearchFilters value="-;Player,Ally,Neutral,Structure,Missile,Stasis,Dead,Hidden,Invulnerable"/>
        <AreaArray Radius="2.25" Effect="IH_SporeApply"/>
    </CEffectEnumArea>
    <CEffectApplyBehavior id="IH_SporeApply">
        <EditorCategories value="Race:Zerg"/>
        <Behavior value="IH_SporeMark"/>
    </CEffectApplyBehavior>
    <CEffectSet id="IH_SporeDeath">
        <EditorCategories value="Race:Zerg"/>
    </CEffectSet>
    <CEffectSet id="IH_PlagueInitialSet">
        <EditorCategories value="Race:Zerg"/>
        <TargetLocationType value="Point"/>
        <EffectArray value="IH_PlagueSearch"/>
    </CEffectSet>
    <CEffectEnumArea id="IH_PlagueSearch">
        <EditorCategories value="Race:Zerg"/>
        <ImpactLocation Value="TargetPoint"/>
        <SearchFilters value="-;Player,Ally,Neutral,Structure,Missile,Stasis,Dead,Hidden,Invulnerable"/>
        <AreaArray Radius="2.5" Effect="IH_PlagueSet"/>
        <ResponseFlags index="Acquire" value="1"/>
        <SearchFlags index="CallForHelp" value="1"/>
    </CEffectEnumArea>
    <CEffectSet id="IH_PlagueSet">
        <EditorCategories value="Race:Zerg"/>
        <EffectArray value="IH_PlagueApply"/>
        <EffectArray value="IH_SporeApply"/>
    </CEffectSet>
    <CEffectApplyBehavior id="IH_PlagueApply">
        <EditorCategories value="Race:Zerg"/>
        <Behavior value="IH_PlagueDot"/>
    </CEffectApplyBehavior>
    <CEffectDamage id="IH_PlagueDamage">
        <EditorCategories value="Race:Zerg"/>
        <Amount value="7"/>
        <Kind value="Spell"/>
        <ResponseFlags index="Acquire" value="1"/>
    </CEffectDamage>
'''

BEHAVIORS = '''    <CBehaviorBuff id="IH_SporeMark">
        <EditorCategories value="Race:Zerg,AbilityorEffectType:Units"/>
        <InfoIcon value="Assets\\Textures\\btn-ability-zerg-fungalgrowth-color.dds"/>
        <Duration value="12"/>
        <MaxStackCount value="1"/>
        <Modification>
            <DeathResponse Chance="1" Effect="IH_SporeDeath"/>
        </Modification>
        <BehaviorFlags index="Permanent" value="1"/>
        <BehaviorFlags index="EnabledWhileDead" value="1"/>
    </CBehaviorBuff>
    <CBehaviorBuff id="IH_PlagueDot">
        <EditorCategories value="Race:Zerg,AbilityorEffectType:Units"/>
        <InfoIcon value="Assets\\Textures\\btn-ability-zerg-noxiouscloud.dds"/>
        <Duration value="10"/>
        <Period value="1"/>
        <PeriodicEffect value="IH_PlagueDamage"/>
        <MaxStackCount value="1"/>
    </CBehaviorBuff>
'''

BUTTONS = '''    <CButton id="IH_FungalGrowth" parent="FungalGrowth">
        <Name value="Button/Name/IH_FungalGrowth"/>
        <Tooltip value="Button/Tooltip/IH_FungalGrowth"/>
    </CButton>
    <CButton id="IH_Plague">
        <Icon value="Assets\\Textures\\btn-ability-zerg-noxiouscloud.dds"/>
        <AlertIcon value="Assets\\Textures\\btn-ability-zerg-noxiouscloud.dds"/>
        <Name value="Button/Name/IH_Plague"/>
        <Tooltip value="Button/Tooltip/IH_Plague"/>
        <Hotkey value="Button/Hotkey/IH_Plague"/>
    </CButton>
'''

# 영웅 액터는 실제 유닛 액터(Infestor)를 부모로 쓰지 않는다 (자날 0.4.24 교훈: UnitBirth.<부모> 이벤트를 물려받음)
ACTORS = '''    <CActorUnit id="IH_DefiledOne" parent="GenericUnitStandard" unitName="IH_DefiledOne">
        <Model value="Infestor_CollectionSkin_Primal"/>
        <PortraitModel value="InfestorPortrait"/>
        <DeathArray index="Normal" ModelLink="Infestor_CollectionSkin_Primal_Death" SoundLink="Infestor_Death"/>
        <DeathArray index="Disintegrate" ModelLink="Infestor_CollectionSkin_Primal_DeathAcid" SoundLink="Uni_DeathFXAcid"/>
        <DeathArray index="Fire" ModelLink="Infestor_CollectionSkin_Primal_DeathFire" SoundLink="Uni_DeathFXFire"/>
        <SoundArray index="Ready" value="Infestor_Ready"/>
        <SoundArray index="What" value="Infestor_What"/>
        <SoundArray index="Yes" value="Infestor_Yes"/>
        <SoundArray index="Attack" value="Infestor_Yes"/>
        <SoundArray index="Pissed" value="Infestor_Pissed"/>
        <SoundArray index="Help" value=""/>
        <SoundArray index="Birth" value=""/>
        <GroupSoundArray index="Ready" value="Infestor_Ready"/>
        <GroupSoundArray index="What" value="Infestor_What"/>
        <GroupSoundArray index="Yes" value="Infestor_Yes"/>
        <GroupSoundArray index="Attack" value="Infestor_Yes"/>
        <GroupSoundArray index="Pissed" value="Infestor_Pissed"/>
        <GroupSoundArray index="Help" value=""/>
        <GroupSoundArray index="Birth" value=""/>
        <WalkAnimMoveSpeed value="1.875"/>
        <BarOffset value="85"/>
        <UnitIcon value="Assets\\Textures\\btn-unit-zerg-infestor.dds"/>
        <HeroIcon value="Assets\\Textures\\btn-unit-zerg-infestor.dds"/>
        <GroupIcon>
            <Image value="Assets\\Textures\\Wireframe-Zerg-Infestor.dds"/>
        </GroupIcon>
        <Wireframe>
            <Image value="Assets\\Textures\\Wireframe-Zerg-Infestor.dds"/>
        </Wireframe>
        <LifeArmorIcon value="Assets\\Textures\\btn-upgrade-zerg-groundcarapace-level0.dds"/>
        <SelectAbilCmd value="IH_FungalGrowth,Execute"/>
        <Aliases value="_UnitLarge"/>
        <On Terms="ActorCreation" Send="SetScale 1.300000"/>
        <On Terms="Abil.IH_FungalGrowth.SourceCastStart" Send="AnimPlay Spell Spell,A"/>
        <On Terms="Abil.IH_Plague.SourceCastStart" Send="AnimPlay Spell Spell,A"/>
        <On Terms="Abil.InfestedTerrans.SourceCastStart" Send="AnimPlay Spell Spell,A"/>
        <On Terms="Abil.BlindingCloud.SourceCastStart" Send="AnimPlay Spell Spell,A"/>
        <On Terms="Abil.Yoink.SourceCastStart" Send="AnimPlay Spell Spell,A"/>
        <On Terms="Abil.ViperConsumption.SourceCastStart" Send="AnimPlay Spell Spell,A"/>
        <On Terms="Abil.NPSwarm.SourceCastStart" Send="AnimPlay NeuralParasite Attack PlayForever"/>
        <On Terms="Abil.NPSwarm.SourceChannelStop" Send="AnimClear NeuralParasite"/>
        <On Terms="UnitMovementUpdate.*.Walk" Send="AnimClear Spell"/>
    </CActorUnit>
    <CActorModel id="IH_PlagueFX" parent="ModelAddition">
        <Model value="ContaminateModel"/>
        <AutoScaleFactor value="0.500000"/>
        <Inherits index="TintColor" value="0"/>
        <AcceptedHostedPropTransfers index="BaseModelScale" value="0"/>
        <HostSiteOps Ops="SOpAttachCenterSoft"/>
        <On Terms="Behavior.IH_PlagueDot.On" Send="Create"/>
        <On Terms="Behavior.IH_PlagueDot.Off" Send="AnimBracketStop BSD"/>
        <On Terms="ActorOrphan" Send="AnimBracketStop BSD"/>
        <On Terms="UnitDeath" Send="Destroy"/>
        <Remove Terms="ActorOrphan" Send="Destroy"/>
    </CActorModel>
    <CActorSound id="IH_PlagueSound" parent="SoundOneShot">
        <Sound value="Infestor_PlagueAttackImpact"/>
        <On Terms="Behavior.IH_PlagueDot.On" Send="Create"/>
    </CActorSound>
'''

# 한국어 /// English (3-1 규칙). 다른 11개 언어는 영어 부분만.
STRINGS = [
    ('Unit/Name/IH_DefiledOne', '불결한 존재', 'The Unclean One'),
    ('Unit/Name/InfestedTerranCampaign', '감염된 해병', 'Infested Marine'),
    ('Button/Name/IH_FungalGrowth', '진균 번식', 'Fungal Growth'),
    ('Button/Tooltip/IH_FungalGrowth',
     '대상 지역의 적을 제자리에 묶고 피해를 줍니다. 12초 안에 죽은 적은 깨어납니다: 해병은 감염된 해병, 그 밖의 테란은 감염된 테란, 저그·프로토스는 공생충 2기.',
     'Roots and damages enemies in the target area. Enemies that die within 12 seconds rise again: Marines as Infested Marines, other Terrans as Infested Terrans, Zerg and Protoss as 2 Broodlings.'),
    ('Button/Name/IH_Plague', '역병', 'Plague'),
    ('Button/Tooltip/IH_Plague',
     '대상 지역의 적에게 역병을 퍼뜨려 10초 동안 피해 70을 줍니다. 12초 안에 죽은 적은 진균 번식과 같이 깨어납니다.',
     'Spreads a plague that deals 70 damage over 10 seconds to enemies in the target area. Enemies that die within 12 seconds rise again as with Fungal Growth.'),
    ('Behavior/Name/IH_SporeMark', '감염 포자', 'Infection Spores'),
    ('Behavior/Tooltip/IH_SporeMark', '이 유닛이 죽으면 감염 유닛이나 공생충으로 깨어납니다.', 'This unit rises as an infested unit or Broodlings when it dies.'),
    ('Behavior/Name/IH_PlagueDot', '역병', 'Plague'),
    ('Behavior/Tooltip/IH_PlagueDot', '역병에 걸려 계속 피해를 받습니다.', 'This unit is taking damage over time.'),
]
HOTKEYS = [('Button/Hotkey/IH_Plague', 'D')]

SCRIPT = '''//--------------------------------------------------------------------------------------------------
// 감염된 심장 (IH) 0.1.1 — 영웅 불결한 존재, 감염 표식 사망 시 생성
//--------------------------------------------------------------------------------------------------
unit gv_IH_hero;
trigger gt_IH_Init;
trigger gt_IH_SporeDeath;

void gf_IH_Spawn (string lp_type, int lp_count, point lp_pos, string lp_life) {
    int lv_i;
    lv_i = 1;
    while (lv_i <= lp_count) {
        UnitCreate(1, lp_type, 0, gv_pLAYER_01_USER, PointWithOffsetPolar(lp_pos, RandomFixed(0.0, 0.75), RandomFixed(0.0, 360.0)), RandomFixed(0.0, 360.0));
        if (lp_life != "") {
            UnitBehaviorAdd(UnitLastCreated(), lp_life, UnitLastCreated(), 1);
        }
        lv_i = lv_i + 1;
    }
}

bool gt_IH_SporeDeath_Func (bool testConds, bool runActions) {
    unit lv_u;
    string lv_t;
    string lv_r;
    point lv_p;
    if (!runActions) {
        return true;
    }
    lv_u = EventPlayerEffectUsedUnit(c_effectUnitTarget);
    if (lv_u == null) {
        return true;
    }
    lv_t = UnitGetType(lv_u);
    if (UnitGetOwner(lv_u) == gv_pLAYER_01_USER) {
        return true;
    }
    if (UnitTypeTestAttribute(lv_t, c_unitAttributeStructure) || UnitTypeTestAttribute(lv_t, c_unitAttributeHeroic)) {
        return true;
    }
    lv_p = UnitGetPosition(lv_u);
    if (lv_t == "Marine") {
        gf_IH_Spawn("InfestedTerranCampaign", 1, lv_p, "InfestedTerranTimedLife");
        return true;
    }
    lv_r = CatalogFieldValueGet(c_gameCatalogUnit, lv_t, "Race", c_playerAny);
    if (lv_r == "Terr") {
        gf_IH_Spawn("InfestorTerran", 1, lv_p, "InfestedTerranTimedLife");
        return true;
    }
    if ((lv_r == "Zerg") || (lv_r == "Prot")) {
        gf_IH_Spawn("Broodling", 2, lv_p, "BroodlingFate");
    }
    return true;
}

bool gt_IH_Init_Func (bool testConds, bool runActions) {
    if (!runActions) {
        return true;
    }
    AchievementsDisable(gv_pLAYER_01_USER);
    return true;
}

void gf_IH_InitTriggers () {
    gt_IH_Init = TriggerCreate("gt_IH_Init_Func");
    TriggerAddEventMapInit(gt_IH_Init);
    gt_IH_SporeDeath = TriggerCreate("gt_IH_SporeDeath_Func");
    TriggerAddEventPlayerEffectUsed(gt_IH_SporeDeath, c_playerAny, "IH_SporeDeath");
}

void gf_IH_SpawnHero () {
    if (gv_IH_hero != null) {
        return;
    }
%ALLOW%
    TechTreeUnitAllow(gv_pLAYER_01_USER, "InfestorTerran", true);
    TechTreeUnitAllow(gv_pLAYER_01_USER, "Broodling", true);
    TechTreeUnitAllow(gv_pLAYER_01_USER, "InfestedTerranCampaign", true);
    UnitCreate(1, "IH_DefiledOne", 0, gv_pLAYER_01_USER, PointWithOffsetPolar(UnitGetPosition(gv_startingDrone), 3.0, 0.0), 270.0);
    gv_IH_hero = UnitLastCreated();
}

'''


def fill_script():
    allow = '\n'.join(f'    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("{a}", 0), true);' for a in HERO_ABILS)
    return SCRIPT.replace('%ALLOW%', allow)


def once(text, old, new):
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)


def add_catalog(path, block, encoding='utf-8'):
    if os.path.exists(path):
        t = open(path, encoding='utf-8').read()
        t = once(t, '</Catalog>', block + '</Catalog>')
    else:
        t = '<?xml version="1.0" encoding="utf-8"?>\n<Catalog>\n' + block + '</Catalog>\n'
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)


def patch_script(path):
    t = open(path, encoding='utf-8').read()
    t = once(t, 'void InitGlobals () {', fill_script() + 'void InitGlobals () {')
    t = once(t, 'void InitTriggers () {\n', 'void InitTriggers () {\n    gf_IH_InitTriggers();\n')
    t = once(t, '    libSwaC_gf_EnableDisableNeedOverlordInfo(false);\n    UnitSetState(gv_startingDrone, c_unitStateSelectable, true);\n',
             '    libSwaC_gf_EnableDisableNeedOverlordInfo(false);\n    gf_IH_SpawnHero();\n    UnitSetState(gv_startingDrone, c_unitStateSelectable, true);\n')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)


def read_lines(path):
    if not os.path.exists(path):
        return []
    return open(path, encoding='utf-8-sig').read().splitlines()


def write_lines(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')


def english(value):
    return value.split('///', 1)[1].strip() if '///' in value else value


def patch_strings(mapdir):
    kok = os.path.join(mapdir, 'kokr.sc2data', 'localizeddata')
    gs = os.path.join(kok, 'gamestrings.txt')
    lines = read_lines(gs)
    keys = {l.split('=', 1)[0] for l in lines if '=' in l}
    for k, ko, en in STRINGS:
        line = f'{k}={ko} /// {en}'
        if k in keys:  # 원본에 같은 키가 있으면 바꾼다
            lines = [line if l.split('=', 1)[0] == k else l for l in lines]
        else:
            lines.append(line)
    write_lines(gs, lines)
    hk = os.path.join(kok, 'gamehotkeys.txt')
    write_lines(hk, read_lines(hk) + [f'{k}={v}' for k, v in HOTKEYS])
    # 다른 11개 언어: kokr의 영어 부분 (게임·대화·오브젝트 문자열), 단축키는 그대로
    for loc in LOCALES:
        dst = os.path.join(mapdir, f'{loc}.sc2data', 'localizeddata')
        for fn in ('gamestrings.txt', 'conversationstrings.txt', 'objectstrings.txt', 'gamehotkeys.txt'):
            src = read_lines(os.path.join(kok, fn))
            if not src:
                continue
            out = []
            for l in src:
                if '=' in l and fn != 'gamehotkeys.txt':
                    k, v = l.split('=', 1)
                    l = f'{k}={english(v)}'
                out.append(l)
            write_lines(os.path.join(dst, fn), out)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = sys.argv[1], sys.argv[2]
    stage = tempfile.mkdtemp()
    mapdir = os.path.join(stage, MAP)
    shutil.copytree(src, mapdir)
    gd = os.path.join(mapdir, 'base.sc2data', 'gamedata')
    add_catalog(os.path.join(gd, 'unitdata.xml'), UNIT)
    add_catalog(os.path.join(gd, 'abildata.xml'), ABILS)
    add_catalog(os.path.join(gd, 'effectdata.xml'), EFFECTS)
    add_catalog(os.path.join(gd, 'behaviordata.xml'), BEHAVIORS)
    add_catalog(os.path.join(gd, 'buttondata.xml'), BUTTONS)
    add_catalog(os.path.join(gd, 'actordata.xml'), ACTORS)
    patch_script(os.path.join(mapdir, 'mapscript.galaxy'))
    patch_strings(mapdir)
    with open(os.path.join(stage, 'metadata.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(''.join(f'{k}={v}\n' for k, v in METADATA))
    v = VERSION.split('.')
    assert v[0] == '0', '완성 전까지 버전 1 이상 금지'
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(stage, 'metadata.txt'), 'metadata.txt')
        for base, _, files in os.walk(mapdir):
            for fn in sorted(files):
                p = os.path.join(base, fn)
                z.write(p, os.path.relpath(p, stage))
    shutil.rmtree(stage)
    print(out)


if __name__ == '__main__':
    main()
