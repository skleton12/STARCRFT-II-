#!/usr/bin/env python3
"""0.18.3 -> 0.18.4 (TZeratul03): 정수의 화신 대신 이한리 정화자 거신 (사용자 2026-11-30 "거신 정수의 화신 말고 이한리 거신으로 바꿔주고 정화자 거신 능력을 추가해줘").
- 시작 거신 2기(오브젝트 154·455)를 공허 캠페인 정화자 거신(ColossusPurifier: 열 창 + 화염 광선 = 지나간 자리를 태움, 공허 의존성 데이터)으로.
- 로봇공학 시설 거신 칸(Train3)도 플레이어 1만 정화자 거신, 넘겨받은·만든 일반 거신도 정화자 거신으로(8초·명령 없을 때), 원작 정화자 거신 업그레이드
  VoidColossusFireBeam 지급(버튼 이름·아이콘이 정화자 거신으로).
- 외형: 플레이어 1 정화자 거신에 RM17_Skin -> 이한리 거신(Colossus_Ihanrii, 자날 전쟁 상자 모델, 경로 직접 적음 — 다른 이한리 건물과 같은 규칙, 실제 로딩은 게임 확인).
- 맵이 시작 때 주는 열 창 확장(ExtendedThermalLance, 일반 거신 사거리 +3)을 정화자 거신 무기에도 같은 값으로 붙임 (코덱스 검토).
- 정수의 화신 데이터는 맵에 남김(안 쓰임).
Usage: build_v0184.py <0.18.3 zip> <out>"""
import re, sys, zipfile
OLD, NEW = b'version=0.18.3', b'version=0.18.4'
M = 'TZeratul03.SC2Map/'
SC = M + 'mapscript.galaxy'
OBJ = M + 'objects'
ACT = M + 'base.sc2data/gamedata/actordata.xml'
MOD = M + 'base.sc2data/gamedata/modeldata.xml'
UPG = M + 'base.sc2data/gamedata/upgradedata.xml'
LANCE = '''    <CUpgrade id="ExtendedThermalLance">
        <AffectedUnitArray value="ColossusPurifier" />
        <EffectArray Reference="Weapon,ColossusPurifierThermalLances,Range" Value="3" />
    </CUpgrade>
'''
ACTOR = '''    <CActorUnit id="ColossusPurifier">
        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap Colossus_Ihanrii" />
    </CActorUnit>
'''
MODEL = '''    <CModel id="Colossus_Ihanrii" parent="ColossusBase">
        <Model value="Assets\\Units\\Protoss\\Colossus_Ihanrii\\Colossus_Ihanrii.m3" />
    </CModel>
'''
R = [
('''    TechTreeUnitAllow(1, "ZeratulImmortal", TechTreeUnitIsAllowed(1, "Immortal"));''',
 '''    TechTreeUnitAllow(1, "ZeratulImmortal", TechTreeUnitIsAllowed(1, "Immortal"));
    TechTreeUnitAllow(1, "ColossusPurifier", TechTreeUnitIsAllowed(1, "Colossus"));'''),
('''        else if (ty == "Immortal") {''',
 '''        else if (ty == "Colossus") { if (gf_rm18Aged(u)) { libNtve_gf_ReplaceUnit(u, "ColossusPurifier", libNtve_ge_ReplaceUnitOptions_OldUnitsRelative); } continue; }
        else if (ty == "Immortal") {'''),
('''ty == "VoidRay" || ty == "Probe" ||''', '''ty == "VoidRay" || ty == "ColossusPurifier" || ty == "Probe" ||'''),
('''    CatalogFieldValueSet(c_gameCatalogAbil, "RoboticsFacilityTrain", "InfoArray[Train4].Unit[0]", 1, "ZeratulImmortal");''',
 '''    CatalogFieldValueSet(c_gameCatalogAbil, "RoboticsFacilityTrain", "InfoArray[Train4].Unit[0]", 1, "ZeratulImmortal");
    CatalogFieldValueSet(c_gameCatalogAbil, "RoboticsFacilityTrain", "InfoArray[Train3].Unit[0]", 1, "ColossusPurifier");'''),
('''    gf_rmUnitUpgAdd(1, "ZeratulImmortalRange");''', '''    gf_rmUnitUpgAdd(1, "ZeratulImmortalRange");
    gf_rmUnitUpgAdd(1, "VoidColossusFireBeam");'''),
('''libCamp_gf_AddUnitTypeToUnitHelpPanel("ZeratulXelNagaConstruct", false, gv_p01_USER);''',
 '''libCamp_gf_AddUnitTypeToUnitHelpPanel("ColossusPurifier", false, gv_p01_USER);'''),
]
def r1(t, a, b):
    if '\r\n' in t: a, b = a.replace('\n', '\r\n'), b.replace('\n', '\r\n')
    assert t.count(a) == 1, a[:70]
    return t.replace(a, b)
def app(t, x):
    if '\r\n' in t: x = x.replace('\n', '\r\n')
    i = t.rindex('</Catalog>'); return t[:i] + x + t[i:]
def build(src, out):
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        s = z.read(SC).decode('utf-8')
        for a, b in R: s = r1(s, a, b)
        o = z.read(OBJ).decode('utf-8')
        o, k = re.subn(r'(<ObjectUnit Id="(?:154|455)"[^>]*UnitType=")ZeratulXelNagaConstruct(")', r'\1ColossusPurifier\2', o); assert k == 2
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW), SC: s.encode('utf-8'), OBJ: o.encode('utf-8'),
               ACT: app(z.read(ACT).decode('utf-8'), ACTOR).encode('utf-8'), MOD: app(z.read(MOD).decode('utf-8'), MODEL).encode('utf-8'),
               UPG: app(z.read(UPG).decode('utf-8'), LANCE).encode('utf-8')}
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as w:
            for i in z.infolist(): w.writestr(i, rep.get(i.filename, z.read(i.filename)))
    with zipfile.ZipFile(out) as w: assert w.testzip() is None
if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
