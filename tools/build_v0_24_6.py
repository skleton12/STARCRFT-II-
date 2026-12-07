#!/usr/bin/env python3
"""0.24.5 -> 0.24.6: 아우구스트그라드의 자랑 공격 때 멈춤 (사용자 2026-12-07 "공격할때 멈춤").
원인: 레이저 포대 발사 효과(ATA/ATSLaserBatteryMengskLM)가 기본 AmmoUnit(##id##Weapon)으로 찾는 탄환 유닛
ATA/ATSLaserBatteryMengskLMWeapon과 그 모델·미사일 액터·착탄 모델이 이식에서 빠짐 (0.4.67 이지스와 같은 유형).
협동전 멩스크 원본 그대로 추가. Game not run.
Usage: python3 tools/build_v0_24_6.py <0.24.5 zip> <new output zip>
"""
import argparse, zipfile
OLD, NEW = b'version=0.24.5', b'version=0.24.6'
ADD = {
 'unitdata.xml': '''    <CUnit id="ATALaserBatteryMengskLMWeapon" parent="MISSILE">
        <Race value="Terr"/>
        <Mover value="ATALaserBatteryLMWeapon"/>
        <EditorCategories value="ObjectType:Projectile,ObjectFamily:Melee"/>
    </CUnit>
    <CUnit id="ATSLaserBatteryMengskLMWeapon" parent="MISSILE">
        <Race value="Terr"/>
        <Mover value="ATSLaserBatteryLMWeapon"/>
        <EditorCategories value="ObjectType:Projectile,ObjectFamily:Melee"/>
    </CUnit>
''',
 'modeldata.xml': '''    <CModel id="ATALaserBatteryMengskLMWeapon" parent="MissileFX">
        <Model value="Assets\\Effects\\Terran\\BattleCruiserMissile\\BattleCruiserMissile.m3"/>
        <EditorCategories value="Race:Terran"/>
    </CModel>
    <CModel id="ATSLaserBatteryMengskLMWeapon" parent="MissileFX">
        <Model value="Assets\\Effects\\Terran\\BattleCruiserMissile\\BattleCruiserMissile.m3"/>
        <EditorCategories value="Race:Terran"/>
    </CModel>
    <CModel id="BattlecruiserMengskAirAttackImpact" parent="ImpactFX">
        <Model value="Assets\\Effects\\Terran\\BattlecruiserMissileImpact\\BattleCruiserMissileImpact.m3"/>
        <EditorCategories value="Race:Terran"/>
    </CModel>
    <CModel id="BattlecruiserMengskGroundAttackImpact" parent="BattlecruiserAirAttackImpact"/>
''',
 'actordata.xml': '''    <CActorMissile id="BattlecruiserMengskAirAttackMissile" parent="GenericAttackMissile" unitName="ATALaserBatteryMengskLMWeapon"/>
    <CActorMissile id="BattlecruiserMengskGroundAttackMissile" parent="GenericAttackMissile" unitName="ATSLaserBatteryMengskLMWeapon"/>
''',
}
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('dst'); a = ap.parse_args()
    zi = zipfile.ZipFile(a.src); names = zi.namelist()
    maps = sorted({n.split('/base.sc2data/')[0] for n in names
                   if n.endswith('/gamedata/unitdata.xml') and b'<CUnit id="BattlecruiserMengsk">' in zi.read(n)})
    assert len(maps) == 15, maps
    done = 0
    with zipfile.ZipFile(a.dst, 'w', zipfile.ZIP_DEFLATED) as zo:
        for info in zi.infolist():
            d = zi.read(info.filename)
            if info.filename.endswith('metadata.txt'):
                assert OLD in d; d = d.replace(OLD, NEW)
            for m in maps:
                for f, rec in ADD.items():
                    if info.filename == f'{m}/base.sc2data/gamedata/{f}':
                        t = d.decode('utf-8'); first = rec.split('id="')[1].split('"')[0]
                        assert f'id="{first}"' not in t
                        t = t.replace('</Catalog>', rec + '</Catalog>', 1); d = t.encode('utf-8'); done += 1
            ni = zipfile.ZipInfo(info.filename, info.date_time); ni.compress_type = zipfile.ZIP_DEFLATED
            ni.external_attr = 0o644 << 16; zo.writestr(ni, d)
    assert done == 15 * 3, done
    print('ok', len(maps), done)
main()
