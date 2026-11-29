#!/usr/bin/env python3
"""0.16.3 -> 0.16.4 (TZeratul01): 제라툴 그림자 베기·순수한 의지 (사용자 2026-11-29 "그림자 베기 랑 순수한의지를 비전투시 보호막 재생과 체력 재생",
군단 소환은 다음 미션, 유물 없음).
- 그림자 베기(RM16_ShadowCleave, C): 협동전 제라툴 기본 광역 베기를 모드에서 재설계 — 협동전 제라툴 데이터가 공개 사본에 없어
  주변 반경 3 적 지상 유닛에 피해 150, 재사용 10초 (시험값). 시전 때 원작 제라툴 공격 동작·소리.
- 순수한 의지(RM16_PureWill, 패시브): 비전투 재생 — 피해 없이 5초 뒤 생명력 초당 5, 보호막 재생 대기 10→5초·초당 2→10 (시험값).
아이콘은 협동전 제라툴 아이콘 경로만 연결. Usage: build_v0164.py <0.16.3 zip> <out>"""
import copy, sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.16.3', b'version=0.16.4'
M = 'TZeratul01.SC2Map/'
G = M + 'base.sc2data/gamedata/'
LOC = ['kokr', 'enus', 'dede', 'eses', 'esmx', 'frfr', 'itit', 'plpl', 'ptbr', 'ruru', 'zhcn', 'zhtw']
ADD = {
 'unitdata.xml': '''    <CUnit id="Zeratul">
        <LifeRegenRate value="5" />
        <LifeRegenDelay value="5" />
        <ShieldRegenRate value="10" />
        <ShieldRegenDelay value="5" />
        <AbilArray index="5" Link="RM16_ShadowCleave" />
        <CardLayouts index="0">
            <LayoutButtons Face="RM16_ShadowCleave" Type="AbilCmd" AbilCmd="RM16_ShadowCleave,Execute" Row="2" Column="3" />
            <LayoutButtons Face="RM16_PureWill" Type="Passive" Row="2" Column="4" />
        </CardLayouts>
    </CUnit>
''',
 'abildata.xml': '''    <CAbilEffectInstant id="RM16_ShadowCleave">
        <EditorCategories value="Race:Protoss,AbilityorEffectType:Units" />
        <Effect value="RM16_CleaveSearch" />
        <Flags index="Transient" value="1" />
        <CmdButtonArray index="Execute" DefaultButtonFace="RM16_ShadowCleave" />
        <Cost>
            <Cooldown Link="RM16_ShadowCleave" TimeUse="10" />
        </Cost>
    </CAbilEffectInstant>
''',
 'effectdata.xml': '''    <CEffectEnumArea id="RM16_CleaveSearch">
        <EditorCategories value="Race:Protoss" />
        <SearchFilters value="Ground,Visible;Player,Ally,Neutral,Missile,Stasis,Dead,Hidden,Invulnerable" />
        <AreaArray Radius="3" Effect="RM16_CleaveDamage" />
    </CEffectEnumArea>
    <CEffectDamage id="RM16_CleaveDamage">
        <EditorCategories value="Race:Protoss" />
        <Amount value="150" />
        <Kind value="Melee" />
        <ResponseFlags index="Acquire" value="1" />
    </CEffectDamage>
''',
 'buttondata.xml': '''    <CButton id="RM16_ShadowCleave">
        <Icon value="Assets\\Textures\\btn-ability-zeratul-hero-shadowcleave.dds" />
        <Name value="Button/Name/RM16_ShadowCleave" />
        <Tooltip value="Button/Tooltip/RM16_ShadowCleave" />
    </CButton>
    <CButton id="RM16_PureWill">
        <Icon value="Assets\\Textures\\btn-progression-zeratul-15-purityofwill.dds" />
        <Name value="Button/Name/RM16_PureWill" />
        <Tooltip value="Button/Tooltip/RM16_PureWill" />
    </CButton>
''',
 'actordata.xml': '''    <CActorUnit id="Zeratul">
        <On Terms="Abil.RM16_ShadowCleave.SourceCastStart" Send="AnimPlay Spell Attack,03 NonLooping" />
    </CActorUnit>
    <CActorSound id="RM16_CleaveSound" parent="SoundOneShot">
        <Sound value="Zeratul_AttackLaunch" />
        <On Terms="Abil.RM16_ShadowCleave.SourceCastStart" Send="Create" />
    </CActorSound>
''',
}
STR = {
 'Abil/Name/RM16_ShadowCleave': '그림자 베기 /// Shadow Cleave',
 'Button/Name/RM16_ShadowCleave': '그림자 베기 /// Shadow Cleave',
 'Button/Tooltip/RM16_ShadowCleave': '칼날을 휘둘러 주변 3 범위의 적 지상 유닛에게 피해를 150 줍니다.<n/>재사용 대기 시간 10초 /// Sweeps his blade, dealing 150 damage to enemy ground units within 3 range.<n/>Cooldown: 10 seconds.',
 'Button/Name/RM16_PureWill': '순수한 의지 /// Purity of Will',
 'Button/Tooltip/RM16_PureWill': '피해를 받지 않고 5초가 지나면 생명력을 초당 5씩 회복하고, 보호막이 초당 10씩 회복됩니다. /// After 5 seconds without taking damage, regenerates 5 life per second and 10 shields per second.',
}
HOT = {'RM16_ShadowCleave': 'C', 'RM16_PureWill': 'W'}


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        for f, x in ADD.items():
            t = z.read(G + f).decode('utf-8')
            for i in ('RM16_ShadowCleave', 'RM16_PureWill', 'RM16_Cleave'): assert f'id="{i}' not in t, (f, i)
            if f in ('unitdata.xml', 'actordata.xml'): assert 'id="Zeratul"' not in t, f
            k = t.rindex('</Catalog>'); rep[G + f] = (t[:k] + x + t[k:]).encode('utf-8')
        for loc in LOC:
            p = M + f'{loc}.sc2data/localizeddata/'
            s = z.read(p + 'gamestrings.txt').decode('utf-8').rstrip('\n') + '\n'
            for k, v in STR.items():
                assert f'\n{k}=' not in s; s += f'{k}={v if loc == "kokr" else v.split(" /// ", 1)[1]}\n'
            rep[p + 'gamestrings.txt'] = s.encode('utf-8')
            h = z.read(p + 'gamehotkeys.txt').decode('utf-8').rstrip('\n') + '\n'
            rep[p + 'gamehotkeys.txt'] = (h + ''.join(f'Button/Hotkey/{b}={v}\n' for b, v in HOT.items())).encode('utf-8')
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist(): w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__': build(*sys.argv[1:])
