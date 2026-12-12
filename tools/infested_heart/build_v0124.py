#!/usr/bin/env python3
"""0.1.23 ZIP → 0.1.24 ZIP: 스투코프(협동전) 감염 건물을 걷어 내고 자날 캠페인 감염 건물로 바꾼다.

사용자 지시 (2026-12-12): "스투코프 감염은 필요 없다니까 그냥 건물 감염된 되면되 감염된 사령부가되면 된다고"
- SI*/Stukov*/_COOP 레코드와 StarCoop 의존성을 지운다. IH_·원본·스크립트가 쓰는 레코드만 남긴다(도달 가능성 정리).
- 감염 결과 = 자날 캠페인(liberty.sc2campaign) 감염 건물: InfestedCC·InfestedBarracks·InfestedFactory·InfestedStarport·
  InfestedBunker·InfestedSupply·InfestedEngBay·InfestedArmory·InfestedMissileTurret. 교체 후 InfestedVisual 행동으로 감염 외형.
- 감염된 SCV: 원작 감염 SCV가 없어 SCV 복제(IH_InfestedSCV) + 녹색 색조(시험). 감염된 사령부가 생산(17초, 50광물 = SCV 원작값).
- 감염 포자 해병 → 자날 감염된 테란(InfestedTerranCampaign, 해병 외형). 그 밖 테란 → InfestorTerran 그대로.
- 감염 방식(자날 바이로파지)·포자·ESC 복구·공허 기반은 0.1.23 그대로.

사용: python3 tools/infested_heart/build_v0124.py <0.1.23 zip> <출력 zip> <원본 zlab01 gamedata 폴더>
"""
import re
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_v0121 import LOCALES, localized, replace_once  # noqa: E402
from build_v0123 import replace_dependencies, COOP_DEP, DEPENDENCIES  # noqa: E402
from check_release import lines  # noqa: E402

MAP = "PAiur01.SC2Map/"
GD = MAP + "base.sc2data/gamedata/"
BAD = re.compile(r"^(SI[A-Z]|.*Stukov|.*_COOP|OracleStasisTrapStunTarget$|NotOracleStasisTrappedCombine$|NotOracleStasisStunTrapped$)")
REC = re.compile(r'\n    <(C\w+)\b[^>]*?\bid="([^"]+)"[^>]*?(?:/>|>.*?\n    </\1>)', re.S)

BUILDINGS = {
    "SICommandCenter": "InfestedCC", "SIBarracks": "InfestedBarracks", "SIFactory": "InfestedFactory",
    "SIStarport": "InfestedStarport", "SIInfestedBunker": "InfestedBunker", "SISupplyDepot": "InfestedSupply",
    "SIEngineeringBay": "InfestedEngBay", "SIArmory": "InfestedArmory", "SIMissileTurret": "InfestedMissileTurret",
}
SCV_TINT = "128,255,128,255"  # 시험값: 감염 표시 녹색 색조

NEW = {
    "unitdata.xml": f'''
    <CUnit id="IH_InfestedSCV" parent="SCV">
        <Race value="Zerg"/>
    </CUnit>
    <CUnit id="InfestedCC">
        <AbilArray Link="IH_TrainSCV"/>
        <CardLayouts index="0">
            <LayoutButtons Face="IH_InfestedSCV" Type="AbilCmd" AbilCmd="IH_TrainSCV,Train1" Row="1" Column="0"/>
        </CardLayouts>
    </CUnit>''',
    "actordata.xml": f'''
    <CActorUnit id="IH_InfestedSCV" parent="GenericUnitStandard" unitName="IH_InfestedSCV">
        <Model value="IH_InfestedSCVModel"/>
        <DeathArray index="Normal" ModelLink="SCVDeath"/>
        <PortraitModel value="SCVPortrait"/>
        <UnitIcon value="Assets\\Textures\\btn-unit-terran-scv.dds"/>
        <Wireframe><Image value="Assets\\Textures\\Wireframe-Terran-SCV.dds"/></Wireframe>
        <On Terms="ActorCreation" Send="SetTintColor {SCV_TINT}"/>
    </CActorUnit>''',
    "modeldata.xml": '''
    <CModel id="IH_InfestedSCVModel" parent="SCV">
        <Model value="Assets\\Units\\Terran\\SCV\\SCV.m3"/>
    </CModel>''',
    "buttondata.xml": '''
    <CButton id="IH_InfestedSCV" parent="SCV">
        <Icon value="Assets\\Textures\\btn-unit-terran-scv.dds"/>
    </CButton>''',
}
STRINGS = {
    "Unit/Name/IH_InfestedSCV": ("감염된 건설로봇", "Infested SCV"),
    "Button/Name/IH_InfestedSCV": ("감염된 건설로봇", "Infested SCV"),
    "Button/Tooltip/IH_InfestedSCV": ("감염된 사령부에서 감염된 건설로봇을 생산합니다.", "Trains an Infested SCV from the Infested Command Center."),
}


def prune(files, original_ids, script):
    texts = {n: files[n].decode("utf-8") for n in files if n.startswith(GD) and n.endswith(".xml")}
    recs = {}
    for n, t in texts.items():
        for m in REC.finditer(t):
            recs.setdefault(m.group(2), []).append(m.group(0))
    roots = {i for i in recs if i.startswith("IH_") or i in original_ids}
    roots |= set(re.findall(r'"([A-Za-z_][A-Za-z0-9_]*)"', script)) & set(recs)
    keep, todo = set(), [r for r in roots if not BAD.match(r)]
    ids = sorted(recs, key=len, reverse=True)
    tok = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
    while todo:
        i = todo.pop()
        if i in keep:
            continue
        keep.add(i)
        for body in recs[i]:
            for w in set(tok.findall(body)):
                if w in recs and w not in keep and not BAD.match(w):
                    todo.append(w)
    dropped = set(recs) - keep
    for n, t in texts.items():
        t = REC.sub(lambda m: "" if m.group(2) in dropped else m.group(0), t)
        files[n] = t.encode("utf-8")
    return dropped


def main(src, out, orig_gd):
    files = {}
    with ZipFile(src) as z:
        for n in z.namelist():
            files[n] = z.read(n)
    meta = files["metadata.txt"].decode()
    assert "version=0.1.23" in meta
    files["metadata.txt"] = meta.replace("version=0.1.23", "version=0.1.24").encode()

    # 의존성: StarCoop 제거
    hdr = MAP + "documentheader"
    files[hdr] = replace_dependencies(files[hdr], DEPENDENCIES, DEPENDENCIES[1:])
    doc = MAP + "documentinfo"
    files[doc] = replace_once(files[doc], f"        <Value>{COOP_DEP}</Value>\r\n".encode(), b"")

    # 스크립트
    s = files[MAP + "mapscript.galaxy"].decode("utf-8")
    for a, b in BUILDINGS.items():
        s = s.replace(f'"{a}"', f'"{b}"')
    s = s.replace('"SISCV"', '"IH_InfestedSCV"')
    s = replace_once(s, '    TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("SICommandCenterTrain", 0), false);\r\n', "")
    s = replace_once(s, "    UnitSetPropertyFixed(replacement, c_unitPropLifePercent, health);\r\n",
                     "    UnitSetPropertyFixed(replacement, c_unitPropLifePercent, health);\r\n"
                     '    UnitBehaviorAdd(replacement, "InfestedVisual", replacement, 1);\r\n')
    s = s.replace("감염된 심장 0.1.23.", "감염된 심장 0.1.24.")
    assert not re.search(r'"(SI[A-Z]\w*|\w*Stukov\w*|\w*_COOP\w*)"', s), "스크립트에 스투코프 참조가 남음"
    files[MAP + "mapscript.galaxy"] = s.encode("utf-8")

    # 데이터 참조 교체
    ab = files[GD + "abildata.xml"].decode()
    ab = ab.replace('<Button DefaultButtonFace="SISCV" />', '<Button DefaultButtonFace="IH_InfestedSCV" />')
    ab = ab.replace('<Unit value="SISCV" />', '<Unit value="IH_InfestedSCV" />')
    files[GD + "abildata.xml"] = ab.encode()
    ef = files[GD + "effectdata.xml"].decode()
    ef = ef.replace('<SpawnUnit value="SIInfestedMarine" />', '<SpawnUnit value="InfestedTerranCampaign" />')
    files[GD + "effectdata.xml"] = ef.replace('"InfestedStukovInfestedTerranTimedLife"', '"InfestedTerranTimedLife"').encode()

    bh = files[GD + "behaviordata.xml"].decode()  # 협동전 전용 검증기 대신 공허 기본 검증기
    files[GD + "behaviordata.xml"] = bh.replace('"NotOracleStasisTrappedCombine"', '"NotOracleStasisTrapped"').encode()
    orig_ids = set()
    for f in Path(orig_gd).glob("*.xml"):
        orig_ids |= {m.group(2) for m in REC.finditer(f.read_text("utf-8"))}
    old = Path(__file__).resolve().parents[2] / "build/infested_heart/InfestedHeart_HotS_CCM_0.1.20.zip"
    with ZipFile(old) as z:  # 0.1.20 ZIP에서 원본 날짜(12월 10일) 그대로인 카탈로그 파일의 레코드도 원본으로 보존
        for i in z.infolist():
            if i.filename.startswith("zlab01.SC2Map/base.sc2data/gamedata/") and i.date_time[:3] == (2026, 12, 10):
                orig_ids |= {m.group(2) for m in REC.finditer(z.read(i).decode("utf-8"))}
    dropped = prune(files, orig_ids, s)

    for name, block in NEW.items():
        t = files[GD + name].decode()
        i = t.rindex("</Catalog>")
        files[GD + name] = (t[:i] + block.lstrip("\n") + "\n" + t[i:]).encode()

    for loc in ("kokr", *LOCALES):
        fn = localized(loc, "gamestrings").replace("zlab01.SC2Map/", MAP)
        if fn not in files:
            continue
        text = lines(files[fn])
        text = {k: v for k, v in text.items() if not BAD.match(k.split("/")[-1])}
        for k, (ko, en) in STRINGS.items():
            text[k] = f"{ko} /// {en}" if loc == "kokr" else en
        files[fn] = ("\r\n".join(f"{k}={v}" for k, v in text.items()) + "\r\n").encode("utf-8-sig")

    left = [n for n in files if n.startswith(GD) and re.search(rb'"(SI[A-Z]\w*|\w*Stukov\w*|\w*_COOP\w*)"', files[n])]
    for n in left:
        print(n, sorted(set(re.findall(rb"\"(SI[A-Z]\w*|\w*Stukov\w*|\w*_COOP\w*)\"", files[n]))))
    assert not left
    with ZipFile(out, "w", ZIP_DEFLATED) as z:
        for n, d in files.items():
            z.writestr(n, d)
    print(f"0.1.24 완료: 레코드 {len(dropped)}개 제거")


if __name__ == "__main__":
    main(*sys.argv[1:4])
