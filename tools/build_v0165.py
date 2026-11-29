#!/usr/bin/env python3
"""0.16.4 -> 0.16.5 (TZeratul01): 그림자 베기를 협동전 원본 데이터로 (사용자 2026-11-29 "협동전 제라툴 그거 없어?", "내 드라이브 그쪽에도 없어?").
사용자 드라이브의 futurecommanders.xml(협동전 사령관 데이터)에서 원본 ZeratulShadowCleave 확인:
피해 100, 반경 3, 대상 적 지상·공중(필터 원본 그대로), 재사용 12초, 칼날 모델 Zeratul_ShadowBlade·착탄 모델·소리(Zeratul_CleaveSwipe/Impact).
0.16.4의 시험값(피해 150·지상만·10초)을 원본 값으로 바꾸고 원본 연출을 붙인다. 순수한 의지(비전투 재생)는 그대로.
Usage: build_v0165.py <0.16.4 zip> <out>"""
import copy, sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.16.4', b'version=0.16.5'
M = 'TZeratul01.SC2Map/'
G = M + 'base.sc2data/gamedata/'
LOC = ['kokr', 'enus', 'dede', 'eses', 'esmx', 'frfr', 'itit', 'plpl', 'ptbr', 'ruru', 'zhcn', 'zhtw']
REPL = {
 'effectdata.xml': [
  ('<SearchFilters value="Ground,Visible;Player,Ally,Neutral,Missile,Stasis,Dead,Hidden,Invulnerable" />',
   '<SearchFilters value="-;Self,Player,Ally,Neutral,RawResource,HarvestableResource,Missile,Item,Stasis,Dead,Hidden,Invulnerable" />'),
  ('<Amount value="150" />\n        <Kind value="Melee" />\n', '<Amount value="100" />\n')],
 'abildata.xml': [('<Cooldown Link="RM16_ShadowCleave" TimeUse="10" />', '<Cooldown Link="RM16_ShadowCleave" TimeUse="12" />')],
 'actordata.xml': [('''    <CActorSound id="RM16_CleaveSound" parent="SoundOneShot">
        <Sound value="Zeratul_AttackLaunch" />
        <On Terms="Abil.RM16_ShadowCleave.SourceCastStart" Send="Create" />
    </CActorSound>
''', '''    <CActorSound id="RM16_CleaveSound" parent="SoundOneShot">
        <On Terms="Effect.RM16_CleaveSearch.Start" Send="Create" />
        <Sound value="Zeratul_CleaveSwipe" />
    </CActorSound>
    <CActorModel id="RM16_CleaveFX" parent="ModelAnimationStyleOneShot">
        <Model value="ZeratulShadowCleave" />
        <Flags index="SuppressSaveLoad" value="0" />
        <On Terms="Effect.RM16_CleaveSearch.Start" Send="Create" />
        <HostForProps Subject="_Selectable" />
    </CActorModel>
    <CActorSound id="RM16_CleaveImpactSound" parent="SoundOneShot">
        <On Terms="Effect.RM16_CleaveDamage.Start" Send="Create" />
        <Sound value="Zeratul_CleaveImpact" />
    </CActorSound>
    <CActorModel id="RM16_CleaveImpact" parent="ModelAnimationStyleOneShot">
        <Model value="ZeratulShadowCleaveImpact" />
        <Flags index="SuppressCreationErrors" value="1" />
        <Inherits index="CloakEffect" value="1" />
        <Inherits index="Visibility" value="1" />
        <On Terms="Effect.RM16_CleaveDamage.Start; At Target" Send="Create" />
        <Host Subject="_Unit" />
        <HostSiteOps Ops="SOpAttachCenter" HoldPosition="1" HoldRotation="1" />
    </CActorModel>
''')],
}
ADD = {
 'modeldata.xml': '''    <CModel id="ZeratulShadowCleave" parent="PersistentSpellFX">
        <Model value="Assets\\Effects\\Protoss\\Zeratul_ShadowBlade\\Zeratul_ShadowBlade.m3" />
    </CModel>
    <CModel id="ZeratulShadowCleaveImpact" parent="ImpactFX">
        <Model value="Assets\\Effects\\Protoss\\Zeratul_ShadowBlade_Impact\\Zeratul_ShadowBlade_Impact.m3" />
        <ScaleMax value="0.300000,0.300000,0.300000" />
        <ScaleMin value="0.300000,0.300000,0.300000" />
    </CModel>
''',
 'sounddata.xml': '''    <CSound id="Zeratul_CleaveSwipe" parent="Combat">
        <AssetArray File="Assets\\Sounds\\Protoss\\Zeratul\\Zeratul_AC_Cleave_01.wav" FacialGroup="" />
        <AssetArray File="Assets\\Sounds\\Protoss\\Zeratul\\Zeratul_AC_Cleave_02.wav" FacialGroup="" />
        <AssetArray File="Assets\\Sounds\\Protoss\\Zeratul\\Zeratul_AC_Cleave_03.wav" FacialGroup="" />
        <AssetArray File="Assets\\Sounds\\Protoss\\Zeratul\\Zeratul_AC_Cleave_04.wav" FacialGroup="" />
        <AssetArray File="Assets\\Sounds\\Protoss\\Zeratul\\Zeratul_AC_Cleave_06.wav" FacialGroup="" />
        <Pitch value="-1.000000,2.000000" />
        <Volume value="-6.000000,-4.000000" />
    </CSound>
    <CSound id="Zeratul_CleaveImpact" parent="Combat">
        <AssetArray File="Assets\\Sounds\\Alarak_E_DeathCharge_01.wav" FacialGroup="" />
        <AssetArray File="Assets\\Sounds\\Alarak_E_DeathCharge_02.wav" FacialGroup="" />
        <AssetArray File="Assets\\Sounds\\Alarak_E_DeathCharge_03.wav" FacialGroup="" />
        <AssetArray File="Assets\\Sounds\\Alarak_E_DeathCharge_04.wav" FacialGroup="" />
        <AssetArray File="Assets\\Sounds\\Alarak_E_DeathCharge_05.wav" FacialGroup="" />
        <Pitch value="0.000000,2.000000" />
        <Volume value="-2.000000,0.000000" />
    </CSound>
''',
}
TIP_OLD = '칼날을 휘둘러 주변 3 범위의 적 지상 유닛에게 피해를 150 줍니다.<n/>재사용 대기 시간 10초 /// Sweeps his blade, dealing 150 damage to enemy ground units within 3 range.<n/>Cooldown: 10 seconds.'
TIP_NEW = '칼날을 휘둘러 주변 3 범위의 적에게 피해를 100 줍니다.<n/>재사용 대기 시간 12초 /// Sweeps his blade, dealing 100 damage to nearby enemies within 3 range.<n/>Cooldown: 12 seconds.'


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        for f, pairs in REPL.items():
            t = z.read(G + f).decode('utf-8')
            for a, b in pairs:
                assert t.count(a) == 1, (f, a[:60]); t = t.replace(a, b)
            rep[G + f] = t.encode('utf-8')
        for f, x in ADD.items():
            t = z.read(G + f).decode('utf-8')
            for i in ('ZeratulShadowCleave', 'Zeratul_Cleave'): assert f'id="{i}' not in t, (f, i)
            k = t.rindex('</Catalog>'); rep[G + f] = (t[:k] + x + t[k:]).encode('utf-8')
        for loc in LOC:
            p = M + f'{loc}.sc2data/localizeddata/gamestrings.txt'
            s = z.read(p).decode('utf-8')
            a, b = (TIP_OLD, TIP_NEW) if loc == 'kokr' else (TIP_OLD.split(' /// ', 1)[1], TIP_NEW.split(' /// ', 1)[1])
            assert s.count(a) == 1, loc; rep[p] = s.replace(a, b).encode('utf-8')
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist(): w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__': build(*sys.argv[1:])
