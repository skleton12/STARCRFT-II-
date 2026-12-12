#!/usr/bin/env python3
"""2026-12-12 요청. 0.1.21에 원작 감염 효과와 협동전 카탈로그를 이식한다."""

import argparse
from collections import defaultdict, deque
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_v0121 import BUILDINGS, DATA, LOCKED_BUTTONS, LOCALES, MAP, localized, replace_once
from check_release import XML_REFS, lines, original_script

INPUT_HASH = "5c93b189ad38a38072802b73b26f9f7bf59cc61204412778803e500d7c7f9f00"
COOP = "mods/starcoop/starcoop.sc2mod"
BASE_LAYERS = ("mods/core.sc2mod", "mods/liberty.sc2mod", "mods/swarm.sc2mod",
               "campaigns/swarm.sc2campaign", "campaigns/swarmstory.sc2campaign")
CATALOGS = "Abil Actor Behavior Button Effect Model Requirement RequirementNode Turret Unit Validator Weapon".split()
HEADER_ENTRY = b"file:Mods/StarCoop/StarCoop.SC2Mod\0"
STUKOV_UNITS = (*BUILDINGS.values(), "SISCV", "SIInfestedMarine", "StukovInfestBroodling")
LOCKED = re.compile(r"Mastery|Prestige|Mutator|AllUnitBehaviorController|[A-Za-z]+Level\d\d", re.I)
EXTRA_REFS = {
    "BuildModel": "model", "PlacementModel": "model", "DeathModel": "model",
    "SoundLink": "sound", "Sound": "sound", "SoundArray": "sound",
    "GroupSoundArray": "sound", "PlacementSound": "sound", "unitSound": "unit",
    "Macros": "actor", "Mover": "mover", "Footprint": "footprint",
    "PlacementFootprint": "footprint", "SpawnUnit": "unit", "SpawnEffect": "effect",
    "DisplayEffect": "effect", "BehaviorLink": "behavior",
    "RemoveValidatorArray": "validator",
    "DisableValidatorArray": "validator", "Weapon": "weapon",
    "effectImpact": "effect", "effectLaunch": "effect",
}


def reference_catalog(reference):
    source = defaultdict(dict)
    for layer in (*BASE_LAYERS, COOP):
        names = list(CATALOGS)
        if layer not in {"mods/swarm.sc2mod", "campaigns/swarmstory.sc2campaign"}:
            names.extend(("Mover", "Sound"))
        if layer == COOP:
            names.extend(("Footprint", "Soundtrack", "Upgrade"))
        for name in names:
            path = reference / layer / "base.sc2data/GameData" / f"{name}Data.xml"
            kind = name.lower()
            for entry in ET.parse(path).getroot():
                if rid := entry.get("id"):
                    source[layer][kind, rid] = entry
    return source


def update_header(header):
    # H2CS v8. 고정 헤더 뒤 의존성 개수와 NUL 종료 경로 목록.
    prefix = b"\x01\0\0\0bnet:Swarm Story (Campaign)/0.0/999,file:Campaigns/SwarmStory.SC2Campaign\0"
    assert header[:8] == b"H2CS\x08\0\0\0" and header[44:].startswith(prefix)
    return header[:44] + b"\x02\0\0\0" + HEADER_ENTRY + header[48:]


def port_structures(coop, catalogs, base):
    """유닛에서 참조를 따라가고, 유닛·무기·효과 연출은 역방향으로도 찾는다."""
    refs = XML_REFS | EXTRA_REFS
    queue = deque((kind, rid) for rid in STUKOV_UNITS for kind in ("unit", "actor"))
    queue.extend(("actor", rid) for rid in (
        "InfestationSupplyDepot", "SIMovingBuilding", "SICommandCenterBuild",
        "SIBarracksBuild", "SIFactoryBuild", "SIStarportBuild",
    ) if ("actor", rid) in coop)
    visited = set()
    watched = set()
    while queue:
        key = queue.popleft()
        if key in visited or key not in coop or key[1] in catalogs[key[0]]:
            continue
        visited.add(key)
        kind, rid = key
        if key in base and not (kind in {"unit", "actor", "model"} and rid in STUKOV_UNITS):
            continue
        node = deepcopy(coop[key])
        if kind in {"unit", "weapon", "effect"}:
            watched.add(rid)
        if kind in {"unit", "actor", "model"}:
            queue.extend((family, rid) for family in ("actor", "model") if family != kind)
        for parent in list(node.iter()):
            for child in list(parent):
                if child.tag == "LayoutButtons" and child.get("Requirements", "").startswith("NotHaveVoidCasualRally"):
                    parent.remove(child)
                    continue
                if any(LOCKED.search(value) for value in child.attrib.values()
                       if "\\" not in value):
                    if child.tag == "Button":
                        child.attrib.pop("Requirements", None)
                    else:
                        if child.tag == "LayoutButtons":
                            index = child.get("index", str(list(parent).index(child)))
                            child.attrib.clear()
                            child.attrib.update(index=index, removed="1")
                        else:
                            parent.remove(child)
        if kind == "unit" and rid in STUKOV_UNITS:
            for tag in ("AbilArray", "BehaviorArray", "CardLayouts", "WeaponArray"):
                for index, item in enumerate(node.findall(tag)):
                    item.attrib.setdefault("index", str(index))
            for layout in node.findall("CardLayouts"):
                for index, item in enumerate(layout.findall("LayoutButtons")):
                    item.attrib.setdefault("index", str(index))
        if rid == "SICommandCenter" and kind == "unit":
            node.find('./AbilArray[@Link="que1"]').set("Link", "que5CancelToSelection")
            ET.SubElement(node, "AbilArray", index="7", Link="IH_TrainSCV")
            node.find('.//LayoutButtons[@AbilCmd="SICommandCenterTrain,Train1"]').set(
                "AbilCmd", "IH_TrainSCV,Train1")
        if kind == "actor" and rid in STUKOV_UNITS and node.find("Model") is None:
            ET.SubElement(node, "Model", value=rid)
        for child in node.iter():
            for field, value in child.attrib.items():
                target_kind = refs.get(field)
                if field == "parent":
                    target_kind = kind
                if field in {"Link", "value"}:
                    target_kind = refs.get(child.tag)
                if field == "Link" and child.tag == "WeaponArray":
                    target_kind = "weapon"
                if target_kind and "\\" not in value:
                    link = value.split(",")[0]
                    if target_kind == "unit" and kind == "actor":
                        continue
                    if target_kind not in {"requirement", "requirementnode", "upgrade"}:
                        queue.append((target_kind, link))
            if kind == "actor":
                send = child.get("Send", "").split()
                if len(send) > 1 and send[0] in {"Create", "ModelSwap"}:
                    queue.append(("actor" if send[0] == "Create" else "model", send[1]))
        catalogs[kind][rid] = node

    # 공동 카탈로그에 정의된 나머지 액터 이벤트는 내장 의존성이 로드한다.
    for (kind, rid), node in coop.items():
        if kind != "actor" or (kind, rid) in base or rid in catalogs["actor"] or node.get("unitName"):
            continue
        if any(set(re.findall(r"(?:^|;\s*)(?:Effect|WeaponStart|UnitBirth)\.([\w]+)",
                              event.get("Terms", ""))) & watched for event in node.findall("On")):
            catalogs[kind][rid] = deepcopy(node)


def build(source, output, reference):
    assert sha256(source.read_bytes()).hexdigest() == INPUT_HASH, "입력은 배포된 0.1.21 ZIP이어야 합니다."
    with ZipFile(source) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    files["metadata.txt"] = replace_once(files["metadata.txt"], b"version=0.1.21", b"version=0.1.22")
    files[MAP + "documentheader"] = update_header(files[MAP + "documentheader"])
    catalogs = defaultdict(dict)
    for name, data in files.items():
        if name.startswith(DATA) and name.endswith("data.xml"):
            kind = name[len(DATA):-len("data.xml")]
            catalogs[kind].update((entry.get("id"), entry) for entry in ET.fromstring(data))
    ref = reference_catalog(reference)
    coop = ref[COOP]
    liberty = ref["mods/liberty.sc2mod"]
    swarm = ref["campaigns/swarm.sc2campaign"]
    for kind, prefixes in {
        "effect": ("IH_Spore", "IH_ApplySpore", "IH_ApplyInfestation"),
        "behavior": ("IH_Spore",),
        "actor": ("IH_InfestationVisual",),
        "unit": tuple(LOCKED_BUTTONS),
    }.items():
        for rid in list(catalogs[kind]):
            if rid and rid.startswith(prefixes):
                del catalogs[kind][rid]
    base = set().union(*(ref[layer] for layer in BASE_LAYERS))
    port_structures(coop, catalogs, base)
    # 이식한 해병의 공용 외형은 군심 캠페인에 이미 있는 같은 감염 해병 에셋을 사용한다.
    catalogs["model"]["SIInfestedMarine"].set("parent", "KerriganInfestedTerran")
    catalogs["model"].pop("InfestedMarineDeath", None)
    marine_actor = catalogs["actor"]["SIInfestedMarine"]
    marine_actor.find("PortraitModel").set("value", "KerriganInfestedTerranPortrait")
    for death, suffix in zip(marine_actor.findall("DeathArray"), ("", "Acid", "Fire", "Timeout")):
        death.set("ModelLink", "KerriganInfestedTerranDeath" + suffix)

    # 공개 미러에 정의가 없는 버튼 별칭은 같은 용도의 버튼으로 연결한다.
    fallback_buttons = {
        "TrainInfestedDiamondBack": "IH_TrainInfestedDiamondBack",
        "InfestedTerranCampaign": "IH_TrainBunkerMarine",
        "ResearchSIBunkerRangeIncrease": "IH_ResearchBunkerRange",
        "SITechLab": "SITechLabBarracks",
        "FireOnTheMove": "IH_FireOnTheMove",
    }
    for entries in (catalogs["abil"], catalogs["unit"]):
        for node in entries.values():
            for child in node.iter():
                for field in ("DefaultButtonFace", "Face"):
                    if child.get(field) in fallback_buttons:
                        child.set(field, fallback_buttons[child.get(field)])
    techlab = ("button", "SITechLabBarracks")
    catalogs["button"][techlab[1]] = deepcopy(coop[techlab])
    for rid, icon in {
        "IH_TrainInfestedDiamondBack": "btn-unit-terran-diamondback",
        "IH_TrainBunkerMarine": "btn-unit-zerg-infestedmarine",
        "IH_ResearchBunkerRange": "btn-upgrade-terran-hisecautotracking",
        "IH_FireOnTheMove": "btn-unit-terran-diamondback",
    }.items():
        button = ET.Element("CButton", id=rid)
        ET.SubElement(button, "Icon", value=f"Assets\\Textures\\{icon}.dds")
        catalogs["button"][rid] = button

    # Core 모델 템플릿의 토큰을 전개해 건물·건설·파괴 경로를 맵에 명시한다.
    templates = {"Building": "Buildings", "BuildingDeath": "Buildings",
                 "Unit": "Units", "UnitDeath": "Units", "Portrait": "Portraits"}
    core = ref["mods/core.sc2mod"]
    for rid, model in catalogs["model"].items():
        parent = model.get("parent")
        if not parent or parent not in templates or model.find("Model") is not None or not model.get("Race"):
            continue
        path = core["model", parent].find("Model").get("value")
        path = path.replace("##Prefix##", templates[parent] + "\\")
        path = path.replace("##Race##", model.get("Race")).replace("##id##", rid)
        ET.SubElement(model, "Model", value=path)
    depot = liberty["model", "SupplyDepot"]
    depot_path = depot.find("Model")
    if depot_path is None:
        assert depot.get("parent") == "Building" and depot.get("Race") == "Terran"
        depot_path = ET.Element("Model", value=r"Assets\Buildings\Terran\SupplyDepot\SupplyDepot.m3")
    catalogs["model"]["SISupplyDepot"].append(deepcopy(depot_path))
    catalogs["model"]["SIInfestedMarine"].append(deepcopy(
        swarm["model", "KerriganInfestedTerran"].find("Model")))

    # 공개 카탈로그에 없는 협동전 보조 연결은 내장 모듈에 맡긴다.
    for kind, rid in (
        ("effect", "StukovInfestedSiegeTankImpalerTentacleSet"),
        ("effect", "QueenStukovSpawnBroodlingsDamage"),
        ("effect", "SIVolatileInfestedExplodeDamageStructure"),
        ("effect", "SIVolatileInfestedExplodeDamage"),
        ("unit", "StukovInfestedDiamondBack"),
    ):
        catalogs[kind].pop(rid, None)


    def clone(layer, kind, original, rid, links=()):
        node = deepcopy(layer[kind, original])
        node.set("id", rid)
        mapping = dict(links)
        for child in node.iter():
            for field, value in child.attrib.items():
                if field == "Terms":
                    value = re.sub(r"\b\w+\b", lambda match: mapping.get(match[0], match[0]), value)
                else:
                    value = mapping.get(value, value)
                child.set(field, value)
        catalogs[kind][rid] = node
        return node

    def put(kind, xml):
        node = ET.fromstring(xml)
        catalogs[kind][node.get("id")] = node
        return node

    spores = {"SIQueenFungalGrowth" + ending: "IH_Spore" + (ending or "Fungal")
              for ending in ("", "LM", "InitialSet", "Search", "SearchDummy", "Set",
                             "ApplyBehavior", "ApplyMovementBehavior", "Damage", "Movement", "Attack")}
    spores.update(FungalGrowthSearch="IH_SporeSearch", FungalGrowthMissile="IH_SporeMissile",
                  FungalGrowthAttackMissile="IH_SporeMissileActor")
    for kind in ("effect", "behavior"):
        for original, rid in spores.items():
            if (kind, original) in coop:
                clone(coop, kind, original, rid, spores.items())
    ability = clone(coop, "abil", "SIQueenFungalGrowth", "IH_InfectionSpores", spores.items())
    button = ability.find("CmdButtonArray")
    button.set("DefaultButtonFace", "IH_InfectionSpores")
    del button.attrib["Requirements"]
    mark_hit = ET.Element("EffectArray", value="IH_ApplySporeMark")
    catalogs["effect"]["IH_SporeSet"].insert(0, mark_hit)
    put("effect", '<CEffectApplyBehavior id="IH_ApplySporeMark"><Behavior value="IH_InfectionSporesMark"/></CEffectApplyBehavior>')
    mark = catalogs["behavior"]["IH_InfectionSporesMark"]
    mark.find("Modification/DeathResponse").set("Effect", "IH_SporeDeath")
    for kind in ("unit", "model"):
        clone(liberty, kind, "FungalGrowthMissile", "IH_SporeMissile")
    clone(liberty, "mover", "FungalGrowthWeapon", "IH_SporeMover")
    catalogs["unit"]["IH_SporeMissile"].find("Mover").set("value", "IH_SporeMover")
    clone(liberty, "actor", "FungalGrowthAttackMissile", "IH_SporeMissileActor", spores.items())
    catalogs["actor"]["IH_SporeMissileActor"].append(ET.Element("Model", value="IH_SporeMissile"))
    action = clone(coop, "actor", "SIQueenFungalGrowthAttack", "IH_SporeAttack", spores.items())
    action.remove(action.find("Beam"))  # 원본에 정의가 없는 선택적 빔
    action.set("effectImpact", "IH_SporeInitialSet")
    for original in ("FungalGrowth", "FungalGrowthImpact"):
        actor = clone(liberty, "actor", original, "IH_" + original,
                      (("FungalGrowth", "IH_SporeFungal"), ("FungalGrowthSearch", "IH_SporeSearch")))
        ET.SubElement(actor, "Model", value=original)
    for original in ("SIQueenFungalGrowthRange", "SIQueenFungalGrowthCursorSplat"):
        clone(coop, "actor", original, "IH_" + original,
              (("SIQueenFungalGrowth", "IH_InfectionSpores"),))

    death = put("effect", '<CEffectSwitch id="IH_SporeDeath"/>')
    for label, unit, life, race in (
        ("Marine", "SIInfestedMarine", "InfestedStukovInfestedTerranTimedLife", None),
        ("Terran", "InfestorTerran", "InfestedTerranTimedLife", "Terr"),
        ("Protoss", "Broodling", "BroodlingFate", "Prot"),
        ("Zerg", "Broodling", "BroodlingFate", "Zerg"),
    ):
        validator = "IH_SporeVictim" + label
        if race:
            entry = clone(coop, "validator", "RequiresInfestedTerran", validator)
            entry.remove(entry.find("ResultFailed"))
            entry.find("Value").set("value", race)
        else:
            entry = put("validator", f'<CValidatorUnitType id="{validator}"><Value value="Marine"/></CValidatorUnitType>')
        ET.SubElement(entry, "WhichUnit", Effect="IH_ApplySporeMark", Value="Target")
        spawn_id = "IH_SporeSpawn" + label
        ET.SubElement(death, "CaseArray", Validator=validator, Effect=spawn_id)
        put("effect", f'<CEffectCreateUnit id="{spawn_id}">'
            '<SpawnOwner Value="Caster"/><SpawnCount value="1"/>'
            '<Origin Effect="IH_ApplySporeMark" Value="TargetPoint"/>'
            '<CreateFlags index="UseFood" value="0"/>'
            f'<SpawnUnit value="{unit}"/><SpawnEffect value="{spawn_id}Life"/></CEffectCreateUnit>')
        put("effect", f'<CEffectApplyBehavior id="{spawn_id}Life"><Behavior value="{life}"/></CEffectApplyBehavior>')

    infestation = {
        "VirophageMissile": "IH_VirophageMissile",
        "VirophageLaunchMissile": "IH_VirophageLaunch",
        "VirophageImpactDummy": "IH_InfestImpact",
        "SIStukovInfestStructureEnemyTarget": "IH_Infesting",
        "SIStukovInfestStructureSpawnSet": "IH_InfestSpawn",
        "SIStukovInfestStructureBroodlingsSwitch": "IH_InfestBroodlings",
        "SIStukovInfestStructureBroodlingsCU": "IH_InfestGround",
        "SIStukovInfestStructureBroodlingsFlyingCU": "IH_InfestFlying",
    }
    for kind in ("unit", "model"):
        clone(swarm, kind, "VirophageMissile", "IH_VirophageMissile")
    clone(swarm, "mover", "VirophageMissile", "IH_VirophageMover")
    ET.SubElement(catalogs["unit"]["IH_VirophageMissile"], "Mover", value="IH_VirophageMover")
    for original in ("VirophageMissileAttack", "VirophageMissileAttackMissile"):
        actor = clone(swarm, "actor", original, "IH_" + original, infestation.items())
        ET.SubElement(actor, "Missile" if original.endswith("Attack") else "Model",
                      value="IH_VirophageMissileAttackMissile" if original.endswith("Attack") else "IH_VirophageMissile")
    clone(swarm, "effect", "VirophageLaunchMissile", "IH_VirophageLaunch", infestation.items())
    launch = catalogs["effect"]["IH_VirophageLaunch"]
    for validator in ("IH_Infestable", "IH_NotInfesting", "IH_TerranStructure"):
        ET.SubElement(launch, "ValidatorArray", value=validator)
    race = clone(coop, "validator", "RequiresInfestedTerran", "IH_TerranStructure")
    race.remove(race.find("ResultFailed"))
    race.find("Value").set("value", "Terr")
    impact = clone(coop, "effect", "SIStukovInfestStructureInitialSet", "IH_InfestImpact")
    impact[:] = []  # 테란 대응표와 중복 진행 검증을 사용한다.
    ET.SubElement(impact, "EffectArray", value="IH_ApplyInfestation")
    for validator in ("IH_Infestable", "IH_NotInfesting", "IH_TerranStructure"):
        ET.SubElement(impact, "ValidatorArray", value=validator)
    apply = clone(coop, "effect", "SIStukovInfestStructureEnemyTarget", "IH_ApplyInfestation")
    apply.remove(apply.find("ValidatorArray"))
    ET.SubElement(apply, "Behavior", value="IH_Infesting")
    progress = clone(coop, "behavior", "SIStukovInfestStructureEnemyTarget", "IH_Infesting", infestation.items())
    progress.remove(progress.find("RemoveValidatorArray"))  # 임무의 중립 사령부도 감염한다.
    ET.SubElement(progress, "MaxStackCount", value="1")
    ET.SubElement(progress, "ExpireEffect", value="IH_InfestationComplete")
    ET.SubElement(progress, "DisplayDuration", index="Self", value="1")
    ET.SubElement(catalogs["effect"]["IH_InfestationComplete"], "WhichUnit",
                  Effect="IH_ApplyInfestation", Value="Target")
    for original, rid in infestation.items():
        if original.startswith("SIStukov") and original not in {
            "SIStukovInfestStructureEnemyTarget", "SIStukovInfestStructureBroodlingsFlyingCU",
        }:
            clone(coop, "effect", original, rid, infestation.items())
    switch = catalogs["effect"]["IH_InfestBroodlings"]
    switch.remove(switch.find("CaseArray"))  # 지상 건물만 대상으로 한다.
    ability = clone(coop, "abil", "SIStukovInfestStructure", "IH_InfestStructure")
    previous = ET.fromstring(files[DATA + "abildata.xml"]).find('./*[@id="IH_InfestStructure"]')
    for field, value in (("Effect", "IH_VirophageLaunch"), ("CursorEffect", "IH_InfestImpact"),
                         ("Range", previous.find("Range").get("value")),
                         ("TargetFilters", previous.find("TargetFilters").get("value"))):
        ability.find(field).set("value", value)
    ability.find("Cost/Cooldown").set("TimeStart", "0")
    ability.remove(ability.find("AutoCastFilters"))
    ability.find("CmdButtonArray").attrib.update(DefaultButtonFace="IH_InfestStructure")
    del ability.find("CmdButtonArray").attrib["Requirements"]
    for suffix, rid in (("Model", "IH_InfestationVisual"), ("ImpactSound", "IH_InfestImpactSound"),
                        ("LoopSound", "IH_InfestLoopSound"), ("EndSound", "IH_InfestEndSound")):
        actor = clone(coop, "actor", "SIStukovInfestStructure" + suffix, rid, infestation.items())
        for event in list(actor.findall("On")):
            terms = event.get("Terms", "")
            if "FriendlyTarget" in terms or "IsDehakaNydusDestroyer" in terms:
                actor.remove(event)
    clone(coop, "sound", "Stukov_CorruptionLoop", "Stukov_CorruptionLoop")
    for kind, entries in catalogs.items():
        if not entries:
            continue
        name = DATA + kind + "data.xml"
        if name in files:
            before = ET.fromstring(files[name])
            if [ET.tostring(node) for node in before] == [ET.tostring(node) for node in entries.values()]:
                continue
        tree = ET.Element("Catalog")
        tree.extend(entries.values())
        ET.indent(tree, space="    ")
        files[name] = ET.tostring(tree, encoding="utf-8", xml_declaration=True)

    script_path = MAP + "mapscript.galaxy"
    script = files[script_path].decode("utf-8")
    _, module = original_script(script)
    assert module
    new_module = module.replace("0.1.21.", "0.1.22.", 1)
    start = new_module.index("bool IH_SporesDeath(")
    end = new_module.index("bool IH_CheckWorker(", start)
    new_module = new_module[:start] + new_module[end:]
    for row in ('    trigger spores;', '    spores = TriggerCreate("IH_SporesDeath");',
                '    TriggerAddEventPlayerEffectUsed(spores, c_playerAny, "IH_SporeDeathSignal");'):
        new_module = replace_once(new_module, row + "\r\n", "")
    # 만료 이벤트가 제공하는 시전자 소유권을 사용한다.
    new_module = replace_once(new_module, "    int owner;\r\n",
                              "    int owner;\r\n    int casterOwner;\r\n")
    new_module = replace_once(new_module, "    owner = UnitGetOwner(target);",
                              "    owner = UnitGetOwner(target);\r\n"
                              "    casterOwner = EventPlayerEffectUsedUnitOwner(c_effectPlayerCaster);")
    new_module = new_module.replace('kind, IH_PLAYER, center', 'kind, casterOwner, center')
    new_module = replace_once(new_module, 'owner == IH_PLAYER || kind',
                              'casterOwner != IH_PLAYER || owner == casterOwner || kind')
    files[script_path] = replace_once(script, module, new_module).encode("utf-8")

    ko_path = localized("kokr", "gamestrings")
    strings = lines(files[ko_path])
    strings["Button/Tooltip/IH_InfestStructure"] = (
        "테란 건물에 포자를 발사합니다. 약 20초 뒤 같은 자리에 감염 건물로 바뀝니다. "
        "/// Fires a spore at a Terran structure and converts it in place after about 20 seconds."
    )
    strings.update({
        "Button/Name/IH_TrainInfestedDiamondBack": "감염된 코브라 생산 /// Train Infested Diamondback",
        "Button/Name/IH_TrainBunkerMarine": "감염된 해병 생산 /// Train Infested Marine",
        "Button/Name/IH_ResearchBunkerRange": "벙커 사거리 연구 /// Research Bunker Range",
        "Button/Name/IH_FireOnTheMove": "이동 중 공격 /// Fire on the Move",
    })
    strings["Behavior/Name/IH_SporeFungal"] = "진균 번식 /// Fungal Growth"
    for locale in ("kokr", *LOCALES):
        entries = strings if locale == "kokr" else {key: value.rsplit(" /// ", 1)[-1] for key, value in strings.items()}
        files[localized(locale, "gamestrings")] = (
            "\r\n".join(f"{key}={value}" for key, value in entries.items()) + "\r\n"
        ).encode("utf-8-sig")
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(files.items()):
            archive.writestr(ZipInfo(name, (2026, 12, 12, 0, 0, 0)), data,
                             compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        assert {name: archive.read(name) for name in archive.namelist()} == files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reference", required=True, type=Path, help="공개 SC2GameData 루트")
    args = parser.parse_args()
    build(args.source, args.output, args.reference)
