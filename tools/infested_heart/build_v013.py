#!/usr/bin/env python3
"""감염된 심장 0.1.3 — 테란 건물 감염, 영웅 에너지 재생 2배, 감염된 테란 이동 속도.

사용자 지시 (2026-12-13):
  - "건물 감염 가능하게 해줘 테란 건물"
  - "불결한존재 에너지 생산 2배로 더 늘려"  → 에너지 재생 0.9 → 1.8
  - "감염된 테란 이속 좀 빠르게 해줘"       → 감염된 테란(InfestorTerran) 0.9375 → 2.25,
                                              감염된 해병(InfestedTerranCampaign) 1.25 → 2.25 (해병 속도, 시험값)
  - 이전 확정 (2026-12-10): 건물 감염은 바이로파지 방식, 감염은 테란 건물만.

건물 감염 (IH_InfestStructure)
  - 자날 '헤이븐의 몰락' 바이로파지의 ColonyInfestation 능력·채널 효과를 부모로 쓴다 (포자 줄기 연출·소리를 그대로 받음).
    원작은 30초(0.2초 × 150회), 여기서는 10초(× 50회, 시험값). 에너지 소모 없음 (시험값). 사거리 6.
    채널이 끝나야(ExpireEffect) 감염된다. 영웅이 움직이거나 대상·영웅이 죽으면 취소.
  - 원작 대상 검증(정착지 오두막·돔만)은 지우고, 스크립트가 끝날 때 '테란 종족 건물'인지 확인한다. 아니면 오류 문구만.
  - 감염 완료: 원래 건물을 죽이고(UnitKill — 원본 미션의 파괴 트리거·목표가 그대로 진행되게) 같은 자리에 같은 종류의 건물을
    플레이어 1 소유로 만든다. 자날의 ColonyInfestation 행동을 걸어 테란 건물 액터에 이미 있는 감염 덩어리 연출을 띄운다.
    테란 생산·연구·건설·부착물·이륙 능력은 끈다 (공격·정지·집결은 남김: 감염된 포탑은 계속 싸움).
  - 감염된 건물의 생산(스투코프식 감염 유닛, 감염된 SCV·애벌레)은 다음 판.

사용: python3 tools/infested_heart/build_v013.py <0.1.2 zip> <출력 zip>
"""
import os, re, shutil, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_v011 as v011

OLD, NEW = '0.1.2', '0.1.3'
MAP = v011.MAP
INFEST_PERIODS = 50          # × 0.2초 = 10초 (시험값)
HERO_ENERGY_REGEN = '1.8'    # 0.1.1의 0.9 × 2 (사용자)
INFESTED_SPEED = '2.25'      # 해병 속도 (시험값)

ABILS = '''    <CAbilEffectTarget id="IH_InfestStructure" parent="ColonyInfestation">
        <EditorCategories value="Race:Zerg,AbilityorEffectType:Units"/>
        <Effect index="0" value="IH_InfestPersistent"/>
        <TargetFilters value="Structure,Visible;Self,Player,Ally,Missile,RawResource,HarvestableResource,Dead,Hallucination,Invulnerable"/>
        <Range value="6"/>
        <CmdButtonArray index="Execute" DefaultButtonFace="IH_InfestStructure"/>
    </CAbilEffectTarget>
'''
EFFECTS = f'''    <CEffectCreatePersistent id="IH_InfestPersistent" parent="ColonyInfestation">
        <ValidatorArray index="0" removed="1"/>
        <PeriodCount value="{INFEST_PERIODS}"/>
        <ExpireEffect value="IH_InfestDone"/>
    </CEffectCreatePersistent>
    <CEffectSet id="IH_InfestDone">
        <EditorCategories value="Race:Zerg"/>
    </CEffectSet>
'''
BUTTONS = '''    <CButton id="IH_InfestStructure">
        <Icon value="Assets\\Textures\\btn-ability-zerg-stukov-infeststructure.dds"/>
        <AlertIcon value="Assets\\Textures\\btn-ability-zerg-stukov-infeststructure.dds"/>
        <Name value="Button/Name/IH_InfestStructure"/>
        <Tooltip value="Button/Tooltip/IH_InfestStructure"/>
        <Hotkey value="Button/Hotkey/IH_InfestStructure"/>
    </CButton>
'''
UNIT_OVERRIDES = f'''    <CUnit id="InfestorTerran">
        <Speed value="{INFESTED_SPEED}"/>
    </CUnit>
    <CUnit id="InfestedTerranCampaign">
        <Speed value="{INFESTED_SPEED}"/>
    </CUnit>
'''
STRINGS = [
    ('Button/Name/IH_InfestStructure', '건물 감염', 'Infest Structure'),
    ('Button/Tooltip/IH_InfestStructure',
     '테란 건물에 바이로파지 포자를 10초 동안 퍼붓습니다. 끝까지 마치면 그 건물이 무너지고 같은 자리에 감염된 건물이 아군으로 일어납니다.<n/><n/><c val="#ColorAttackInfo">테란 건물만 감염할 수 있습니다. 움직이면 취소됩니다.</c>',
     'Channels virophage spores at a Terran structure for 10 seconds. When finished, the structure falls and rises in place as an infested structure under your control.<n/><n/><c val="#ColorAttackInfo">Only Terran structures can be infested. Moving cancels it.</c>'),
    ('Param/Value/IH_InfestTerranOnly', '테란 건물만 감염할 수 있습니다.', 'Only Terran structures can be infested.'),
]
HOTKEYS = [('Button/Hotkey/IH_InfestStructure', 'R')]

SCRIPT = '''bool gt_IH_InfestDone_Func (bool testConds, bool runActions) {
    unit lv_b;
    unit lv_c;
    unit lv_n;
    string lv_t;
    string lv_a;
    point lv_p;
    fixed lv_f;
    int lv_i;
    int lv_cnt;
    if (!runActions) {
        return true;
    }
    lv_b = EventPlayerEffectUsedUnit(c_effectUnitTarget);
    lv_c = EventPlayerEffectUsedUnit(c_effectUnitCaster);
    if ((lv_b == null) || (UnitIsAlive(lv_b) == false)) {
        return true;
    }
    lv_t = UnitGetType(lv_b);
    if ((UnitTypeTestAttribute(lv_t, c_unitAttributeStructure) == false) || (CatalogFieldValueGet(c_gameCatalogUnit, lv_t, "Race", c_playerAny) != "Terr")) {
        UIDisplayMessage(PlayerGroupSingle(gv_pLAYER_01_USER), c_messageAreaError, StringExternal("Param/Value/IH_InfestTerranOnly"));
        return true;
    }
    lv_p = UnitGetPosition(lv_b);
    lv_f = UnitGetFacing(lv_b);
    UnitKill(lv_b);
    UnitCreate(1, lv_t, c_unitCreateIgnorePlacement, gv_pLAYER_01_USER, lv_p, lv_f);
    lv_n = UnitLastCreated();
    if (lv_n == null) {
        return true;
    }
    UnitBehaviorAdd(lv_n, "ColonyInfestation", lv_c, 1);
    lv_cnt = UnitAbilityCount(lv_n);
    lv_i = 0;
    while (lv_i <= lv_cnt) {
        lv_a = UnitAbilityGet(lv_n, lv_i);
        if ((lv_a != "") && ((StringFind(lv_a, "Train", false) != c_stringNotFound) || (StringFind(lv_a, "Research", false) != c_stringNotFound) || (StringFind(lv_a, "Build", false) != c_stringNotFound) || (StringFind(lv_a, "AddOn", false) != c_stringNotFound) || (StringFind(lv_a, "LiftOff", false) != c_stringNotFound) || (StringFind(lv_a, "Upgrade", false) != c_stringNotFound) || (StringFind(lv_a, "Arm", false) != c_stringNotFound))) {
            UnitAbilityEnable(lv_n, lv_a, false);
            UnitAbilityShow(lv_n, lv_a, false);
        }
        lv_i = lv_i + 1;
    }
    return true;
}

'''


def once(text, old, new):
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)


def patch_units(path):
    t = open(path, encoding='utf-8').read()
    hero = re.search(r'<CUnit id="IH_DefiledOne">.*?</CUnit>', t, re.S)
    h = hero.group(0)
    h2, n = re.subn(r'<EnergyRegenRate value="0\.9"\s*/>', f'<EnergyRegenRate value="{HERO_ENERGY_REGEN}" />', h)
    assert n == 1
    h2, n = re.subn(r'(<AbilArray Link="ParasiticBomb"\s*/>)', r'\1\n        <AbilArray Link="IH_InfestStructure" />', h2)
    assert n == 1
    h2, n = re.subn(r'(\n(\s*)<LayoutButtons Face="Attack"[^>]*/>)',
                    r'\1\n\2<LayoutButtons Face="IH_InfestStructure" Type="AbilCmd" AbilCmd="IH_InfestStructure,Execute" Row="1" Column="4" />', h2)
    assert n == 1
    t = t.replace(h, h2)
    t = once(t, '</Catalog>', UNIT_OVERRIDES + '</Catalog>')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)


def patch_actor(path):
    t = open(path, encoding='utf-8').read()
    t, n = re.subn(r'(<On Terms="Abil\.IH_Plague\.SourceCastStart" Send="AnimPlay Spell Spell,A"\s*/>)',
                   r'\1\n        <On Terms="Abil.IH_InfestStructure.SourceCastStart" Send="AnimPlay Spell Spell,A" />', t)
    assert n == 1
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)


def patch_script(path):
    t = open(path, encoding='utf-8').read()
    t = once(t, 'trigger gt_IH_SporeDeath;\n', 'trigger gt_IH_SporeDeath;\ntrigger gt_IH_InfestDone;\n')
    t = once(t, 'bool gt_IH_Init_Func (bool testConds, bool runActions) {', SCRIPT + 'bool gt_IH_Init_Func (bool testConds, bool runActions) {')
    t = once(t, '    TriggerAddEventPlayerEffectUsed(gt_IH_SporeDeath, c_playerAny, "IH_SporeDeath");\n',
             '    TriggerAddEventPlayerEffectUsed(gt_IH_SporeDeath, c_playerAny, "IH_SporeDeath");\n'
             '    gt_IH_InfestDone = TriggerCreate("gt_IH_InfestDone_Func");\n'
             '    TriggerAddEventPlayerEffectUsed(gt_IH_InfestDone, c_playerAny, "IH_InfestDone");\n')
    t = once(t, '    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("ParasiticBomb", 0), true);\n',
             '    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("ParasiticBomb", 0), true);\n'
             '    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("IH_InfestStructure", 0), true);\n')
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
    patch_units(os.path.join(gd, 'unitdata.xml'))
    patch_actor(os.path.join(gd, 'actordata.xml'))
    v011.add_catalog(os.path.join(gd, 'abildata.xml'), ABILS)
    v011.add_catalog(os.path.join(gd, 'effectdata.xml'), EFFECTS)
    v011.add_catalog(os.path.join(gd, 'buttondata.xml'), BUTTONS)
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
