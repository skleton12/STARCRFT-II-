#!/usr/bin/env python3
"""0.1.34 → 0.1.35 (사용자 지시 2026-12-12).

- 감염된 병영: 감염된 민간인·감염된 해병(자날 InfestedTerranCampaign) 생산. 감염된 군수공장: 감염된 해병 생산 ("아님 그냥 감염된 해병").
  비용·시간 시험값: 민간인 25광물 10초, 해병 50광물 15초. 감염된 민간인 레코드는 자날 캠페인에서 이식.
- 감염된 건설로봇: 스투코프 방식(협동전 SICommandCenterTrain: 충전 3/최대 5, 16초마다 1, 고치 SICocoonInfestedSCV → SISCV).
  목표 1은 감염된 사령부의 고치/SCV 생산 완료로 판정.
- 대군주: 처음부터 애벌레에서 생산 가능 (원본은 튜토리얼 뒤에 허용).
- 아래 명령 패널·메뉴 사라짐: ESC를 누르면(연출 중 아닐 때) 게임 UI를 되살린다. 복구 대상에 명령 패널·미니맵·자원·도움말·부대 지정·게임 UI 표시 추가.
사용: python3 tools/infested_heart/build_v0135.py <0.1.34 zip> <출력 zip> <SC2GameData 사본>
"""
import glob
import os
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile

MAP = "zlab01.SC2Map/"
GD = MAP + "base.sc2data/gamedata/"
REC = re.compile(r'\n    <(C\w+)\b[^>]*?\bid="([^"]+)"[^>]*?(?:/>|>.*?\n    </\1>)', re.S)
PORT = ("BurrowInfestedCivilianDown BurrowInfestedCivilianUp InfestedCivilian InfestedCivilianBurrowed InfestedCivilianDeath "
        "InfestedCivilianDeathFire InfestedCivilian_Explode InfestedClaws InfestedClawsDamage InfestedColonistPortrait "
        "MorphToInfestedCivilian").split()
ABILS = '''    <CAbilTrain id="IH_InfestedBarracksTrain">
        <InfoArray index="Train1" Time="10">
            <Button DefaultButtonFace="InfestedCivilian"/>
            <Unit value="InfestedCivilian"/>
        </InfoArray>
        <InfoArray index="Train2" Time="15">
            <Button DefaultButtonFace="InfestedTerranCampaign"/>
            <Unit value="InfestedTerranCampaign"/>
        </InfoArray>
    </CAbilTrain>
    <CAbilTrain id="IH_InfestedFactoryTrain">
        <InfoArray index="Train1" Time="15">
            <Button DefaultButtonFace="InfestedTerranCampaign"/>
            <Unit value="InfestedTerranCampaign"/>
        </InfoArray>
    </CAbilTrain>
'''
RESTORE_OLD = "    UISetFrameVisible(players, c_syncFrameTypeHeroPanel, true);\r\n"
RESTORE_NEW = RESTORE_OLD + """    UISetFrameVisible(players, c_syncFrameTypeCommandPanel, true);\r
    UISetFrameVisible(players, c_syncFrameTypeMinimapPanel, true);\r
    UISetFrameVisible(players, c_syncFrameTypeResourcePanel, true);\r
    UISetFrameVisible(players, c_syncFrameTypeHelpMenuButton, true);\r
    UISetFrameVisible(players, c_syncFrameTypeControlGroupPanel, true);\r
    libNtve_gf_HideGameUI(true, players);\r
}\r
\r
// 0.1.35: ESC를 누르면 아래 명령 패널·메뉴가 사라지던 문제 — 연출 중이 아니면 바로 되살린다.\r
bool IH_EscRestore(bool testConds, bool runActions) {\r
    if (!runActions) {\r
        return true;\r
    }\r
    Wait(0.1, c_timeReal);\r
    if (!gv_inCinematic) {\r
        IH_RestoreGameplayUI();\r
    }\r
    return true;\r
"""


def once(t, a, b):
    assert t.count(a) == 1, a[:70]
    return t.replace(a, b)


def add_layout(u, unit, abil, buttons):
    i = u.index(f'<CUnit id="{unit}">')
    j = u.index("</CUnit>", i)
    seg = u[i:j]
    seg = once(seg, "        <CardLayouts>\n", "        <CardLayouts>\n" + "".join(
        f'            <LayoutButtons Face="{face}" Type="AbilCmd" AbilCmd="{abil},{cmd}" Row="0" Column="{col}"/>\n'
        for col, (face, cmd) in enumerate(buttons)))
    seg = once(seg, '        <AbilArray Link="Rally"/>\n', f'        <AbilArray Link="Rally"/>\n        <AbilArray Link="{abil}"/>\n')
    return u[:i] + seg + u[j:]


def set_cost(u, unit, minerals):
    i = u.index(f'<CUnit id="{unit}"')
    j = u.index("\n", i)
    return u[:j + 1] + f'        <CostResource index="Minerals" value="{minerals}"/>\n' + u[j + 1:]


def main(src, out, ref):
    lib = {}
    for f in glob.glob(f"{ref}/campaigns/liberty.sc2campaign/base.sc2data/GameData/*.xml"):
        for m in REC.finditer(open(f, encoding="utf-8").read()):
            if m.group(2) in PORT:
                lib.setdefault(os.path.basename(f).lower(), []).append((m.group(2), m.group(0).lstrip("\n")))
    with ZipFile(src) as z:
        files = {n: z.read(n) for n in z.namelist()}
    t = files["metadata.txt"].decode()
    assert "version=0.1.34" in t
    files["metadata.txt"] = t.replace("version=0.1.34", "version=0.1.35").encode()
    for fname, recs in lib.items():
        path = GD + fname
        cur = files[path].decode("utf-8")
        have = {m.group(2) for m in REC.finditer(cur)}
        block = "".join(re.sub(r'\n\s*<On Terms="ActorCreation" Send="Create InfestedCivilian_Moan"/>', "", text) + "\n"
                        for rid, text in recs if rid not in have)  # 주민 신음 소리는 미이식
        k = cur.rindex("</Catalog>")
        files[path] = (cur[:k] + block + cur[k:]).encode("utf-8")

    ab = files[GD + "abildata.xml"].decode("utf-8")
    k = ab.rindex("</Catalog>")
    files[GD + "abildata.xml"] = (ab[:k] + ABILS + ab[k:]).encode("utf-8")
    u = files[GD + "unitdata.xml"].decode("utf-8")
    u = add_layout(u, "IH_InfestedBarracks", "IH_InfestedBarracksTrain", [("InfestedCivilian", "Train1"), ("InfestedTerranCampaign", "Train2")])
    u = add_layout(u, "IH_InfestedFactory", "IH_InfestedFactoryTrain", [("InfestedTerranCampaign", "Train1")])
    u = set_cost(u, "InfestedCivilian", 25)
    u = set_cost(u, "InfestedTerranCampaign", 50)
    u = once(u, '            <LayoutButtons Face="IH_InfestedSCV" Type="AbilCmd" AbilCmd="IH_TrainSCV,Train1" Row="0" Column="0"/>\n',
             '            <LayoutButtons Face="SISCV" Type="AbilCmd" AbilCmd="SICommandCenterTrain,Train1" Row="0" Column="0"/>\n')
    u = once(u, '        <AbilArray Link="IH_TrainSCV"/>\n        <BehaviorArray Link="SpawnLarva"/>\n',
             '        <AbilArray Link="SICommandCenterTrain"/>\n        <BehaviorArray Link="SpawnLarva"/>\n')
    files[GD + "unitdata.xml"] = u.encode("utf-8")

    s = files[MAP + "mapscript.galaxy"].decode("utf-8")
    s = once(s, 'UnitGetType(worker) == "IH_InfestedSCV")',
             '(UnitGetType(worker) == "SICocoonInfestedSCV" || UnitGetType(worker) == "SISCV"))')
    s = once(s, '    TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("IH_TrainSCV", 0), true);\r\n',
             '    TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("SICommandCenterTrain", 0), true);\r\n'
             '    TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("LarvaTrain", 2), true);  // 0.1.35: 대군주 처음부터\r\n'
             '    TriggerAddEventKeyPressed(TriggerCreate("IH_EscRestore"), IH_PLAYER, c_keyEscape, true, c_keyModifierStateIgnore, c_keyModifierStateIgnore, c_keyModifierStateIgnore);\r\n')
    s = once(s, RESTORE_OLD, RESTORE_NEW)
    files[MAP + "mapscript.galaxy"] = s.encode("utf-8")

    names = {"InfestedCivilian": ("감염된 민간인", "Infested Civilian")}
    for n in list(files):
        if n.endswith("localizeddata/gamestrings.txt"):
            kokr = "/kokr.sc2data/" in n
            g = files[n].decode("utf-8-sig").rstrip("\r\n")
            for rid, (ko, en) in names.items():
                g += f"\r\nUnit/Name/{rid}=" + (f"{ko} /// {en}" if kokr else en)
            files[n] = (g + "\r\n").encode("utf-8-sig")
    with ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n, d in files.items():
            o.writestr(n, d)
    print("0.1.35 완료")


if __name__ == "__main__":
    main(*sys.argv[1:4])
