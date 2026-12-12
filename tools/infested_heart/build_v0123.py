#!/usr/bin/env python3
"""0.1.22 ZIP에 공허 진입점, 연출 UI 복구, 자날 건물 감염을 적용한다."""

import argparse
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import struct
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_v0121 import DATA, LOCALES, MAP, localized, replace_once
from check_release import lines

INPUT_HASH = "dae39395d01111a0613c1a1745792d1ff9b91a51ac9848d9ddf298393c7cc06c"
LAUNCH_MAP = "PAiur01.SC2Map/"
COOP_DEP = "file:Mods/StarCoop/StarCoop.SC2Mod"
SWARM_DEP = "bnet:Swarm Story (Campaign)/0.0/999,file:Campaigns/SwarmStory.SC2Campaign"
DEPENDENCIES = (COOP_DEP, SWARM_DEP, "file:Campaigns/Void.SC2Campaign",
                "file:Campaigns/VoidStory.SC2Campaign")
LIBERTY = "campaigns/liberty.sc2campaign"

RESTORE_UI = "    IH_RestoreGameplayUI();\r\n"
UI_HELPER = """void IH_RestoreGameplayUI() {
    playergroup players = PlayerGroupAll();
    UISetMode(players, c_uiModeConsole, c_transitionDurationImmediate);
    UISetFrameVisible(players, c_syncFrameTypeBattleUI, true);
    UISetFrameVisible(players, c_syncFrameTypeConsolePanel, true);
    UISetFrameVisible(players, c_syncFrameTypeMenuBar, true);
    UISetFrameVisible(players, c_syncFrameTypeHeroPanel, true);
}

""".replace("\n", "\r\n")


def replace_dependencies(header, before, after):
    def encode(paths):
        return struct.pack("<I", len(paths)) + b"".join(
            path.encode("ascii") + b"\0" for path in paths)

    assert header.startswith(b"H2CS\x08\0\0\0")
    old = encode(before)
    assert header[44:].startswith(old)
    return header[:44] + encode(after) + header[44 + len(old):]


def patch_docinfo(doc):
    marker = f"        <Value>{SWARM_DEP}</Value>\r\n".encode()
    extra = "".join(f"        <Value>{path}</Value>\r\n" for path in DEPENDENCIES[2:])
    return replace_once(doc, marker, marker + extra.encode())


def patch_ui(script):
    script = replace_once(script,
                          '    libSwaC_gf_PlayCinematic("Zerg01 - Identity Crisis", true);\r\n',
                          '    libSwaC_gf_PlayCinematic("Zerg01 - Identity Crisis", true);\r\n' + RESTORE_UI)
    # HideGameUI는 BattleUI를 숨긴 뒤의 상태를 기억한다. 숨기기 전에 저장한다.
    hide_battle = "    UISetFrameVisible(PlayerGroupAll(), c_syncFrameTypeBattleUI, false);\r\n"
    hide_all = "    libNtve_gf_HideGameUI(false, PlayerGroupAll());\r\n"
    script = replace_once(script, hide_battle + hide_all, hide_all + hide_battle)
    script = replace_once(script,
                          "    UISetFrameVisible(PlayerGroupAll(), c_syncFrameTypeBattleUI, true);\r\n",
                          RESTORE_UI)
    # 자연 종료와 ESC 건너뛰기는 각 연출의 같은 상위 큐에서 정리된다.
    hide_hero = "    UISetFrameVisible(PlayerGroupAll(), c_syncFrameTypeHeroPanel, false);\r\n"
    assert script.count(hide_hero) == 2
    script = script.replace(hide_hero, "")
    leave = ("    libNtve_gf_CinematicMode(false, PlayerGroupAll(), lv_fadeDuration);\r\n"
             "    libNtve_gf_GlobalCinematicSetting(false);\r\n")
    assert script.count(leave) == 3
    script = script.replace(leave, leave + RESTORE_UI)
    return replace_once(script, "    TriggerExecute(gt_Victory, true, false);\r\n",
                        "    libNtve_gf_CinematicMode(false, PlayerGroupAll(), 0.0);\r\n"
                        "    libNtve_gf_GlobalCinematicSetting(false);\r\n"
                        "    gv_inCinematic = false;\r\n" + RESTORE_UI
                        + "    TriggerExecute(gt_Victory, true, false);\r\n")


def patch_infestation(files, reference):
    obsolete = {
        "effect": ("IH_VirophageLaunch", "IH_InfestImpact", "IH_InfestSpawn",
                   "IH_InfestBroodlings", "IH_InfestGround"),
        "actor": ("StukovInfestBroodling", "StukovInfestBroodlingBirthSound",
                  "IH_VirophageMissileAttack", "IH_VirophageMissileAttackMissile",
                  "IH_InfestationVisual", "IH_InfestImpactSound", "IH_InfestLoopSound", "IH_InfestEndSound"),
        "unit": ("IH_VirophageMissile", "StukovInfestBroodling"),
        "model": ("IH_VirophageMissile",),
        "mover": ("IH_VirophageMover",),
        "sound": ("Stukov_CorruptionLoop",),
    }
    catalogs = {}
    for kind in (*obsolete, "abil", "behavior", "validator"):
        tree = ET.fromstring(files[DATA + kind + "data.xml"])
        catalogs[kind] = tree
        for entry in list(tree):
            if entry.get("id") in obsolete.get(kind, ()):
                tree.remove(entry)

    names = {
        "ColonyInfestation": "IH_InfestChannel",
        "ColonyInfestationAB": "IH_ApplyInfestation",
        "VileStreamLM": "IH_VileStreamLM",
        "VileStreamImpact": "IH_VileStreamImpact",
        "VileStreamWeapon": "IH_VileStreamWeapon",
    }

    directory = reference / LIBERTY / "base.sc2data/GameData"
    source_paths = {path.stem.lower(): path for path in directory.glob("*.xml")}
    source_catalogs = {}

    def clone(kind, original, new, mapping=names):
        path = source_paths[kind + "data"]
        if kind not in source_catalogs:
            source_catalogs[kind] = ET.parse(path).getroot()
        original_node = source_catalogs[kind].find(f'./*[@id="{original}"]')
        node = deepcopy(original_node)
        if node is None:
            raise ValueError(f"원본 레코드 없음 {path}: {original}")
        for child in node.iter():
            for field, value in child.attrib.items():
                child.set(field, ".".join(mapping.get(part, part) for part in value.split("."))
                          if field == "Terms" else mapping.get(value, value))
        node.set("id", new)
        existing = catalogs[kind].find(f'./*[@id="{new}"]')
        if existing is not None:
            catalogs[kind].remove(existing)
        catalogs[kind].append(node)
        return node

    old_ability = catalogs["abil"].find('./*[@id="IH_InfestStructure"]')
    ability = clone("abil", "ColonyInfestation", "IH_InfestStructure")
    ability.find("CmdButtonArray").set("DefaultButtonFace", "IH_InfestStructure")
    ability.find("TargetFilters").set("value", old_ability.find("TargetFilters").get("value"))
    ET.SubElement(ability, "Effect", index="0", value="IH_InfestChannel")
    ET.SubElement(ability, "CursorEffect", value="IH_InfestChannel")

    channel = clone("effect", "ColonyInfestation", "IH_InfestChannel")
    channel.find("PeriodicEffectArray").set("value", "IH_VileStreamLM")
    channel.find("PeriodicValidator").set("value", "IH_InfestTarget")
    channel.find("ValidatorArray").set("value", "IH_InfestTarget")
    validator = clone("validator", "ColonyInfestationPeriodic", "IH_InfestTarget")
    for rid in ("IH_Infestable", "IH_TerranStructure", "IH_NotInfesting", "IH_InfestGroundTarget"):
        ET.SubElement(validator, "CombineArray", value=rid)
    target = ET.SubElement(catalogs["validator"], "CValidatorUnitFilters", id="IH_InfestGroundTarget")
    ET.SubElement(target, "Filters", value=ability.find("TargetFilters").get("value"))

    apply = clone("effect", "ColonyInfestationAB", "IH_ApplyInfestation")
    apply.find("Behavior").set("value", "IH_Infesting")
    apply.find("ValidatorArray").set("value", "IH_InfestTarget")
    progress = clone("behavior", "ColonyInfestation", "IH_Infesting")
    ET.SubElement(progress, "MaxStackCount", value="1")
    # 배치 실패 후 다시 시전할 수 있도록 완료 행동은 짧게 유지한다.
    ET.SubElement(progress, "Duration", value="1")
    ET.SubElement(progress, "InitialEffect", value="IH_InfestationComplete")

    launch = clone("effect", "VileStreamLM", "IH_VileStreamLM")
    ET.SubElement(launch, "ValidatorArray", value="IH_InfestTarget")
    clone("effect", "VileStreamImpact", "IH_VileStreamImpact")
    missile = clone("unit", "VileStreamWeapon", names["VileStreamWeapon"])
    # 공개 카탈로그에 VileStream 이동기가 없어 Core의 기본 유도 이동기를 사용한다.
    missile.find("Mover").set("value", "MissileDefault")
    for rid in ("VileStreamWeapon", "VileStreamImpact", "VileStreamLaunch"):
        clone("model", rid, "IH_" + rid)
    actor = clone("actor", "VileStreamMissile", "IH_VileStreamMissile")
    ET.SubElement(actor, "Model", value="IH_VileStreamWeapon")
    action = clone("actor", "VileStream", "IH_VileStream")
    action.remove(action.find("LaunchAttachQuery"))  # 바이로파지 회전 포탑 대신 시전자 소켓
    ET.SubElement(action, "Missile", value="IH_VileStreamMissile")
    for rid in ("VileStreamLaunch", "VileStreamImpact"):
        actor = clone("actor", rid, "IH_" + rid)
        ET.SubElement(actor, "Model", value="IH_" + rid)
    for rid in ("VileStreamLaunchSound", "VileStreamLoopSound"):
        actor = clone("actor", rid, "IH_" + rid)
        ET.SubElement(actor, "On", Terms="Effect.IH_InfestChannel.Start", Send="Create")
        if rid == "VileStreamLoopSound":
            ET.SubElement(actor, "On", Terms="Effect.IH_InfestChannel.Stop", Send="Destroy")
    clone("actor", "ColonyInfestationTinter", "IH_ColonyInfestationTinter",
          {"ColonyInfestation": "IH_Infesting"})

    for kind, tree in catalogs.items():
        ET.indent(tree, space="    ")
        files[DATA + kind + "data.xml"] = ET.tostring(tree, encoding="utf-8", xml_declaration=True)


def build(source, output, reference):
    if sha256(source.read_bytes()).hexdigest() != INPUT_HASH:
        raise ValueError("입력은 배포된 0.1.22 ZIP이어야 합니다.")
    with ZipFile(source) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    metadata = files["metadata.txt"].decode()
    metadata = replace_once(metadata, "campaign=HotS", "campaign=LotV")
    metadata = replace_once(metadata, "version=0.1.22", "version=0.1.23")
    files["metadata.txt"] = replace_once(metadata, "군단의 심장 1번 임무",
                                        "공허의 유산 기반").encode()
    header = MAP + "documentheader"
    files[header] = replace_dependencies(files[header], DEPENDENCIES[:2], DEPENDENCIES)
    docinfo = MAP + "documentinfo"
    files[docinfo] = patch_docinfo(files[docinfo])
    script = MAP + "mapscript.galaxy"
    galaxy = replace_once(files[script].decode(), "감염된 심장 0.1.22.", "감염된 심장 0.1.23.")
    galaxy = replace_once(galaxy, "void IH_Start() {", UI_HELPER + "void IH_Start() {")
    files[script] = patch_ui(galaxy).encode()
    patch_infestation(files, reference)

    for locale in ("kokr", *LOCALES):
        filename = localized(locale, "gamestrings")
        text = lines(files[filename])
        for key, ko, en in (
            ("Button/Tooltip/IH_InfestStructure",
             "테란 건물에 바이로파지 포자를 퍼붓습니다. 30초간 시전을 마치면 같은 자리에 감염 건물로 바뀝니다.",
             "Channels virophage spores at a Terran structure. After a 30-second channel, converts it in place."),
            ("Behavior/Name/IH_Infesting", "건물 감염", "Structure Infestation"),
        ):
            text[key] = f"{ko} /// {en}" if locale == "kokr" else en
        files[filename] = ("\r\n".join(f"{key}={value}" for key, value in text.items()) + "\r\n").encode("utf-8-sig")

    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(files.items()):
            if name.startswith(MAP):
                name = LAUNCH_MAP + name[len(MAP):]
            archive.writestr(ZipInfo(name, (2026, 12, 12, 0, 0, 0)), data,
                             compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(output) as archive:
        assert archive.testzip() is None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reference", required=True, type=Path, help="공개 SC2GameData 루트")
    args = parser.parse_args()
    build(args.source, args.output, args.reference)
