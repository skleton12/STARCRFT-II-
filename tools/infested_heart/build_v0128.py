#!/usr/bin/env python3
"""0.1.27 → 0.1.28: 감염이 풀리고 감염된 사령부로 안 바뀜 (사용자 보고 2026-12-12, 원작 파일 조사 지시).

원작 조사 (자날 캠페인 liberty.sc2campaign):
- 자날 감염(ColonyInfestation)은 건물에 '시전자 플레이어 소유' 버프를 영구로 거는 방식이다 (마인드 컨트롤 Domination과 같은 Player=Caster).
  우리 IH_Infesting은 이것을 본떠 Player=Caster에 지속 1초 → 1초 동안 내 것이 됐다가 원래 주인에게 돌아감 = "감염되고 바로 풀림".
- 감염된 사령부(InfestedCC)·감염 건물·감염된 테란(InfestedTerranCampaign)은 자날 캠페인 층에만 있고, 이 맵 의존성(군심 스토리·공허)에는
  자날 캠페인이 없어 게임에서 유닛이 정의되지 않음 → 교체 생성 실패 = "감염된 사령부로 안 바뀜".
수정:
- IH_Infesting에서 Player=Caster 제거 (교체 신호용 1초 버프만).
- 자날 캠페인에서 감염 건물 9종·감염된 테란과 외형(감염 덧씌움 모델 등) 40개 레코드를 맵 데이터로 옮김 (에셋 파일은 복사 안 함, 경로 참조).
  주민 오두막·생체돔 감염 확산(ColonyInfestation*)과 감염 괴물 생산(InfestedMonsterTrain)은 옮기지 않음.
- 감염된 사령부에 감염된 건설로봇 생산 버튼을 원본 레코드 안에 넣음.
사용: python3 tools/infested_heart/build_v0128.py <0.1.27 zip> <출력 zip> <SC2GameData 사본 경로>
"""
import glob
import os
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile

MAP = "zlab01.SC2Map/"
GD = MAP + "base.sc2data/gamedata/"
REC = re.compile(r'\n    <(C\w+)\b[^>]*?\bid="([^"]+)"[^>]*?(?:/>|>.*?\n    </\1>)', re.S)
PORT = ("BurrowInfestedTerranCampaignDown BurrowInfestedTerranCampaignUp ColonyInfestationBuildingDeath InfestationArmory "
        "InfestationBarracks InfestationBaseModel InfestationBunker InfestationCommandCenter InfestationEngineeringBay "
        "InfestationFactory InfestationStarport InfestationSupplyDepot InfestedArmory InfestedBarracks InfestedBunker InfestedCC "
        "InfestedEngBay InfestedFactory InfestedMarineDeath InfestedMarineDeathAcid InfestedMarineDeathFire "
        "InfestedMarineDeathTimeout InfestedMissileTurret InfestedMissileTurretDeath InfestedStarport InfestedSupply "
        "InfestedTerranCampaign InfestedTerranCampaignBurrowed InfestedTerranPissed InfestedTerranPortrait InfestedTerranReady "
        "InfestedTerranWhat InfestedTerranYes InfestedVisual Invulnerable Passive RemovePassive RemovePassiveIterateTransport "
        "RemovePassiveSearchArea RemovePassiveSet").split()
NAMES = {
    "InfestedCC": ("감염된 사령부", "Infested Command Center"), "InfestedBarracks": ("감염된 병영", "Infested Barracks"),
    "InfestedFactory": ("감염된 군수공장", "Infested Factory"), "InfestedStarport": ("감염된 우주공항", "Infested Starport"),
    "InfestedBunker": ("감염된 벙커", "Infested Bunker"), "InfestedSupply": ("감염된 보급고", "Infested Supply Depot"),
    "InfestedEngBay": ("감염된 공학 연구소", "Infested Engineering Bay"), "InfestedArmory": ("감염된 무기고", "Infested Armory"),
    "InfestedMissileTurret": ("감염된 미사일 포탑", "Infested Missile Turret"),
    "InfestedTerranCampaign": ("감염된 테란", "Infested Terran"),
}
PARTIAL = '''    <CUnit id="InfestedCC">
        <AbilArray Link="IH_TrainSCV"/>
        <CardLayouts index="0">
            <LayoutButtons Face="IH_InfestedSCV" Type="AbilCmd" AbilCmd="IH_TrainSCV,Train1" Row="1" Column="0"/>
        </CardLayouts>
    </CUnit>
'''


def once(t, a, b):
    assert t.count(a) == 1, a[:80]
    return t.replace(a, b)


def main(src, out, ref):
    lib = {}
    for f in glob.glob(f"{ref}/campaigns/liberty.sc2campaign/base.sc2data/GameData/*.xml"):
        for m in REC.finditer(open(f, encoding="utf-8").read()):
            if m.group(2) in PORT:
                lib.setdefault(os.path.basename(f).lower(), []).append((m.group(2), m.group(0).lstrip("\n")))
    with ZipFile(src) as z:
        files = {n: z.read(n) for n in z.namelist()}
    t = files["metadata.txt"].decode()
    assert "version=0.1.27" in t
    files["metadata.txt"] = t.replace("version=0.1.27", "version=0.1.28").encode()

    u = once(files[GD + "unitdata.xml"].decode("utf-8"), PARTIAL, "")
    files[GD + "unitdata.xml"] = u.encode("utf-8")
    b = files[GD + "behaviordata.xml"].decode("utf-8")
    i = b.index('<CBehaviorBuff id="IH_Infesting">')
    j = b.index("</CBehaviorBuff>", i)
    b = b[:i] + once(b[i:j], '        <Player Value="Caster" />\n', "") + b[j:]
    files[GD + "behaviordata.xml"] = b.encode("utf-8")

    added = 0
    for fname, recs in lib.items():
        path = GD + fname
        cur = files[path].decode("utf-8") if path in files else '<?xml version="1.0" encoding="utf-8"?>\n<Catalog>\n</Catalog>\n'
        have = {m.group(2) for m in REC.finditer(cur)}
        block = ""
        for rid, text in recs:
            if rid in have:
                continue
            if fname == "unitdata.xml":  # 감염 괴물 생산·벙커 회수는 옮기지 않음
                for abil in ("InfestedMonsterTrain", "SalvageInfestedBunkerer"):
                    text = re.sub(rf'\s*<AbilArray Link="{abil}"/>', "", text)
                    text = re.sub(rf'\s*<LayoutButtons [^>]*AbilCmd="{abil},[^"]*"[^>]*/>', "", text)
            if fname == "actordata.xml":  # 주민 감염 확산 행동(ColonyInfestation)은 옮기지 않음 → 감염 외형은 InfestedVisual만
                text = re.sub(r'\n\s*<On Terms="[^"]*Behavior\.ColonyInfestation\.[^"]*"[^>]*/>', "", text)
                text = re.sub(r'\n\s*<On Terms="ActorCreation" Send="Create InfestedCivilian_Moan"/>', "", text)  # 주민 신음 소리 미이식
            if fname == "unitdata.xml" and rid == "InfestedCC":
                text = text.replace("\n    </CUnit>", '\n        <AbilArray Link="IH_TrainSCV"/>\n    </CUnit>')
                text = once(text, "</CardLayouts>", '    <LayoutButtons Face="IH_InfestedSCV" Type="AbilCmd" AbilCmd="IH_TrainSCV,Train1" Row="0" Column="0"/>\n        </CardLayouts>')
            block += text + "\n"
            added += 1
        k = cur.rindex("</Catalog>")
        files[path] = (cur[:k] + block + cur[k:]).encode("utf-8")

    for n in list(files):
        if n.endswith("localizeddata/gamestrings.txt"):
            kokr = "/kokr.sc2data/" in n
            s = files[n].decode("utf-8-sig").rstrip("\r\n")
            for rid, (ko, en) in NAMES.items():
                if f"\nUnit/Name/{rid}=" not in "\n" + s:
                    s += f"\r\nUnit/Name/{rid}=" + (f"{ko} /// {en}" if kokr else en)
            files[n] = (s + "\r\n").encode("utf-8-sig")
    with ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n, d in files.items():
            o.writestr(n, d)
    print(f"0.1.28 완료: 자날 레코드 {added}개 이식")


if __name__ == "__main__":
    main(*sys.argv[1:4])
