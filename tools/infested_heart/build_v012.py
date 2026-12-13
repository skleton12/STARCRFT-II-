#!/usr/bin/env python3
"""감염된 심장 0.1.2 — 불결한 존재에 기생 폭탄과 포자 공격(지상·공중).

사용자 지시 (2026-12-13): "기생폭탄 넣을거면 넣어 공격 포자 공격(지상,공중) 필요"

바꾼 것
  - 기생 폭탄(ParasiticBomb): 공허 모드·공허 멀티 데이터를 port_units.py --hots-base 로 옮김.
    모델(ParasiticBomb, ParasiticBombMissile 등)은 군심 맵이 이미 불러오는 자날 모드(liberty.sc2mod)에 있어 에셋 복사 없음.
    원작 값: 에너지 125, 사거리 8, 공중 유닛 대상, 10초 동안 피해 90 (주변 공중 적도).
    전투순양함 차원 도약·대군주 비행 공생충·모선 귀환을 확인하는 검증기 3개는 군심에 없는 능력·행동을 가리켜 지웠다
    (ParasiticBombFlyingLocustNotMorphing, ParasiticBombNotMassRecalling, ParasiticBombBattlecruiserHyperjumping).
  - 포자 공격(IH_SporeAttack): 지상·공중, 사거리 6, 1초마다 피해 20 (시험값). 연출은 포자 촉수 투사체(SporeCrawlerWeapon)·소리.
  - 영웅 명령 카드: 공격(0,4), 기생 폭탄(2,3).

사용: python3 tools/infested_heart/build_v012.py <0.1.1 zip> <출력 zip>
필요: source/ 에 게임 데이터 층 (python3 tools/infested_heart/link_mirror.py <SC2GameData 체크아웃>).
"""
import os, re, shutil, subprocess, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import build_v011 as v011  # 문자열·카탈로그 도우미 재사용

OLD, NEW = '0.1.1', '0.1.2'
MAP = v011.MAP
DROP = r'^(Hyperjump|LocustMPFlying\w*|BattlecruiserTacticalJump\w*|MothershipRecalling|ParasiticBombBattlecruiserHyperjumping)$'
DEAD_VALIDATORS = ['ParasiticBombFlyingLocustNotMorphing', 'ParasiticBombNotMassRecalling', 'ParasiticBombBattlecruiserHyperjumping']

WEAPON = '''    <CWeaponLegacy id="IH_SporeAttack">
        <EditorCategories value="Race:Zerg"/>
        <Icon value="Assets\\Textures\\btn-upgrade-zerg-missileattacks-level0.dds"/>
        <DisplayEffect value="IH_SporeAttackDamage"/>
        <TargetFilters value="Visible;Missile,Stasis,Dead,Hidden,Invulnerable"/>
        <Range value="6"/>
        <Period value="1"/>
        <Effect value="IH_SporeAttackLM"/>
    </CWeaponLegacy>
'''
EFFECTS = '''    <CEffectLaunchMissile id="IH_SporeAttackLM">
        <EditorCategories value="Race:Zerg"/>
        <AmmoUnit value="SporeCrawlerWeapon"/>
        <ImpactEffect value="IH_SporeAttackDamage"/>
    </CEffectLaunchMissile>
    <CEffectDamage id="IH_SporeAttackDamage" parent="DU_WEAP_MISSILE">
        <EditorCategories value="Race:Zerg"/>
        <Amount value="20"/>
    </CEffectDamage>
'''
ACTORS = '''    <CActorAction id="IH_SporeAttack" parent="GenericAttack" effectImpact="IH_SporeAttackDamage" effectLaunch="IH_SporeAttackLM">
        <LaunchAssets Sound="SporeCrawler_AttackLaunch"/>
        <ImpactMap index="None" Sound="SporeCrawler_AttackImpact"/>
    </CActorAction>
'''
STRINGS = [
    ('Weapon/Name/IH_SporeAttack', '포자', 'Spores'),
    ('Abil/Name/ParasiticBomb', '기생 폭탄', 'Parasitic Bomb'),
    ('Button/Name/ParasiticBomb', '기생 폭탄', 'Parasitic Bomb'),
    ('Button/Tooltip/ParasiticBomb',
     '대상 공중 유닛에 기생 구름을 붙여 10초 동안 대상과 주변 공중 적에게 피해 90을 줍니다. 대상이 죽어도 구름은 끝날 때까지 그 자리에 남습니다.<n/><n/><c val="#ColorAttackInfo">지상 유닛이나 건물은 대상으로 삼을 수 없습니다.</c>',
     'Creates a parasitic cloud that deals 90 damage over 10 seconds to the target and enemy air units nearby. If the target dies, the cloud remains in the air where the enemy died until it expires.<n/><n/><c val="#ColorAttackInfo">Cannot target ground units or structures.</c>'),
    ('Behavior/Name/ParasiticBomb', '기생 폭탄', 'Parasitic Bomb'),
    ('Behavior/Tooltip/ParasiticBomb', '지속 피해를 받고 있습니다.', 'This unit is taking damage over time.'),
]


def once(text, old, new):
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)


def fix_validators(path):
    t = open(path, encoding='utf-8').read()
    for v in DEAD_VALIDATORS:
        t, n = re.subn(r'\s*<CombineArray value="%s"\s*/>' % v, '', t)
        t = re.sub(r'\s*<C\w+ id="%s">.*?</C\w+>' % v, '', t, flags=re.S)
        assert f'"{v}"' not in t, v
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)


def patch_hero(path):
    t = open(path, encoding='utf-8').read()
    t = once(t, '        <AbilArray Link="ViperConsumption"/>\n',
             '        <AbilArray Link="ViperConsumption"/>\n        <AbilArray Link="ParasiticBomb"/>\n        <AbilArray Link="attack"/>\n'
             '        <WeaponArray Link="IH_SporeAttack"/>\n')
    t = once(t, '            <LayoutButtons Face="Cancel" Type="AbilCmd" AbilCmd="NPSwarm,Cancel" Row="2" Column="4"/>\n',
             '            <LayoutButtons Face="Cancel" Type="AbilCmd" AbilCmd="NPSwarm,Cancel" Row="2" Column="4"/>\n'
             '            <LayoutButtons Face="ParasiticBomb" Type="AbilCmd" AbilCmd="ParasiticBomb,Execute" Row="2" Column="3"/>\n'
             '            <LayoutButtons Face="Attack" Type="AbilCmd" AbilCmd="attack,Execute" Row="0" Column="4"/>\n')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)


def patch_script(path):
    t = open(path, encoding='utf-8').read()
    t = once(t, '    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("ViperConsumption", 0), true);\n',
             '    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("ViperConsumption", 0), true);\n'
             '    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("ParasiticBomb", 0), true);\n')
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
    m = open(meta, encoding='utf-8').read()
    m = once(m, f'version={OLD}\n', f'version={NEW}\n')
    with open(meta, 'w', encoding='utf-8', newline='\n') as f:
        f.write(m)
    mapdir = os.path.join(stage, MAP)
    gd = os.path.join(mapdir, 'base.sc2data', 'gamedata')
    # 글자 그대로 고치는 것을 먼저 한다 (port_units가 XML 파일을 다시 써서 줄 모양이 바뀜)
    patch_hero(os.path.join(gd, 'unitdata.xml'))
    patch_script(os.path.join(mapdir, 'mapscript.galaxy'))
    v011.add_catalog(os.path.join(gd, 'weapondata.xml'), WEAPON)
    v011.add_catalog(os.path.join(gd, 'effectdata.xml'), EFFECTS)
    v011.add_catalog(os.path.join(gd, 'actordata.xml'), ACTORS)
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'port_units.py'), '--hots-base', f'--drop={DROP}',
                    mapdir, 'ParasiticBomb'], check=True)
    os.remove(os.path.join(mapdir, 'ported_shared_refs.txt'))
    fix_validators(os.path.join(gd, 'validatordata.xml'))
    # 문자열: kokr에 더하고 다른 11개 언어를 다시 만든다 (단축키는 0.1.1에서 이미 넣음)
    v011.STRINGS[:] = STRINGS
    v011.HOTKEYS[:] = []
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
