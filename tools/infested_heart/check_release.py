#!/usr/bin/env python3
"""감염된 심장 ZIP 구조, 원본 보존, 카탈로그 연결과 Galaxy 호출을 검사한다."""

import argparse
import sys
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
import re
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile

from build_v0121 import BUILDINGS as SI_BUILDINGS, DATA, LOCALES, LOCKED_BUTTONS, MAP, OUTPUT_NAME, localized, restore


sys.path.append(str(Path(__file__).resolve().parents[1]))
from check_construction_models import (
    catalog_chain, catalog_tree, check_construction_models, construction_model_path,
)

LAYER_PATHS = (
    "mods/core.sc2mod",
    "mods/liberty.sc2mod",
    "mods/swarm.sc2mod",
    "mods/void.sc2mod",
    "mods/voidmulti.sc2mod",
    "campaigns/swarm.sc2campaign",
    "campaigns/swarmstory.sc2campaign",
    "campaigns/void.sc2campaign",
    "mods/starcoop/starcoop.sc2mod",
)
VOID_LAYERS = ("campaigns/liberty.sc2campaign", "campaigns/libertystory.sc2campaign",
               "campaigns/voidstory.sc2campaign")
LOCK = re.compile(r"(?:Stukov|Swann|Raynor|Kerrigan|Artanis|Karax|Zagara|Vorazun|Dehaka|Fenix|Nova)Level\d+", re.I)
XML_REFS = {
    "Effect": "effect", "EffectArray": "effect", "CursorEffect": "effect",
    "PeriodicValidator": "validator", "Mover": "mover",
    "PeriodicEffect": "effect", "PeriodicEffectArray": "effect", "ExpireEffect": "effect",
    "InitialEffect": "effect", "ImpactEffect": "effect",
    "AbilArray": "abil", "AbilCmd": "abil", "Behavior": "behavior",
    "BehaviorArray": "behavior", "Validator": "validator", "ValidatorArray": "validator",
    "CombineArray": "validator", "Requirements": "requirement",
    "Unit": "unit", "AmmoUnit": "unit", "unitName": "unit",
    "Model": "model", "PortraitModel": "model", "BuildModel": "model", "ModelLink": "model",
    "Missile": "actor", "Face": "button", "DefaultButtonFace": "button",
    "WeaponArray": "weapon", "Turret": "turret",
}
CALL = re.compile(r"\b(\w+)\s*\(")
DECL = re.compile(r"(?m)^\s*(?:native\s+)?(?!return\b)\w+\s+(\w+)\s*\(([^()]*?)\)\s*[;{]")
TOKENS = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"', re.S)
UNIT_CALL_ARG = {"UnitCreate": 1, "IH_Spawn": 0, "TechTreeUnitAllow": 1}
FUNCTION_CONTROL = {"if", "else", "for", "while", "switch", "return"}
# NativeLib 공개 API의 시그니처. 0.1.20 감사 시 리소스 UI 호출을 확인한다.
LIBRARY_SIGNATURES = {
    "libSwaC_gf_SetHeroPanelUnit": (2, 0),
    "libNtve_gf_CreateDialogItemImage": (12, 0),
    "libNtve_gf_SetDialogItemAcceptMouse": (3, 0),
}


def parse(data):
    return ET.fromstring(data)


def signature_map(source):
    return {m[1]: (0 if not m[2].strip() else m[2].count(",") + 1, m.start(1))
            for m in DECL.finditer(source)}


def arguments(source, start):
    depth = 1
    commas = 0
    for end in range(start, len(source)):
        char = source[end]
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return 0 if not source[start:end].strip() else commas + 1
        elif char == "," and depth == 1:
            commas += 1
    return None


def lines(data):
    return dict(line.split("=", 1) for line in data.decode("utf-8-sig").splitlines() if "=" in line)


BUILDINGS = SI_BUILDINGS
INFESTED_SCV, INFESTED_MARINE = "SISCV", "SIInfestedMarine"


def use_v0124():
    """0.1.24: 스투코프 대신 자날 캠페인 감염 건물 (사용자 2026-12-12)."""
    global BUILDINGS, INFESTED_SCV, INFESTED_MARINE
    from build_v0124 import BUILDINGS as V24
    BUILDINGS = {src: V24[dst] for src, dst in SI_BUILDINGS.items()}
    INFESTED_SCV, INFESTED_MARINE = "IH_InfestedSCV", "InfestedTerranCampaign"


try:
    from build_v0128 import PORT as LIBERTY_PORT
    from build_v0135 import PORT as LIBERTY_PORT_0135
    LIBERTY_PORT = tuple(LIBERTY_PORT) + tuple(LIBERTY_PORT_0135)
    LIBERTY_PORT += ("SCV_Stukov_Coop", "SCV_Stukov_Coop_Death", "InfestedGenericUnit_Portrait_Stukov")  # 0.1.42 협동전 모델 레코드 이식
except ImportError:
    LIBERTY_PORT = ()


def original_script(text):
    opening = re.search(r"(?m)^(?:// 감염된 심장 0\.1\.(?:21|22|23|24|25|26|27|28|29|30|31|32|33|34|35|36|37|38|39|40|41|42|43|44)\.|const int IH_RESOURCES_PER_SECOND)", text)
    if not opening:
        return text, ""
    end = text.index("bool gt_Initialization_Func", opening.start())
    module = text[opening.start():end]
    original = (text[:opening.start()] + text[end:]).replace("    IH_Start();\r\n", "")
    return original, module


def read_reference(root, void=False, no_coop=False, no_liberty=False):
    index = defaultdict(lambda: defaultdict(list))
    for layer in (*LAYER_PATHS, *VOID_LAYERS) if void else LAYER_PATHS:
        if no_coop and "starcoop" in layer:
            continue
        if no_liberty and layer.startswith("campaigns/liberty"):
            continue  # 0.1.28: 이 맵 의존성에는 자날 캠페인이 없다 (감염 건물 미정의 원인)
        directory = root / layer / "base.sc2data/GameData"
        if not void and not directory.is_dir() and layer in {"mods/voidmulti.sc2mod", "campaigns/void.sc2campaign"}:
            continue  # 0.1.21 감사 때 준비한 최소 미러도 읽는다.
        if not directory.is_dir():
            raise ValueError(f"카탈로그 층 없음 {directory}")
        for path in sorted(directory.glob("*.xml")):
            for entry in (catalog_tree(path).getroot() if path.stem.lower() == "modeldata"
                          else parse(path.read_bytes())):
                if key := entry.get("id"):
                    index[path.stem.lower().removesuffix("data")][key].append(entry)
    natives = root / "mods/core.sc2mod/base.sc2data/TriggerLibs/natives.galaxy"
    return index, signature_map(natives.read_text(encoding="utf-8-sig"))


def record_shape(entry):
    return (entry.tag, entry.attrib, tuple(record_shape(child) for child in entry))


def check_si_structures(files, external, mission, require):
    from build_v0307 import (DATA_PATH, FLIGHT, LOCK as SI_LOCK, PORTRAIT, PORTRAIT_ACTOR,
                             RECORD_IDS, RESULTS, UNITS, inherited_arrays, replace_ids, text_member)
    from build_v0306 import STRUCTURES
    from build_v0301 import ADDON, BAY_RESEARCH, BUILD, LAB_RESEARCH, TECH_LAB

    def verify(condition, message):
        require(condition, f"zlab{mission:02} SI {message}")

    for name, data in files.items():
        if text_member(name):
            verify(replace_ids(data, RECORD_IDS) == data, f"IH_ 건물 잔존 참조 {name}")

    def records(kind):
        return {node.get("id"): node for node in parse(files[DATA_PATH + kind + "data.xml"])}

    units, abilities, actors = (records(kind) for kind in ("unit", "abil", "actor"))
    script = files["mapscript.galaxy"].decode("utf-8-sig")
    match = re.search(r'string IH_BuildingType\(string original\) \{(.*?)\n\}', script, re.S)
    verify(match is not None and dict(re.findall(
        r'if \(original == "([^"]+)"\) \{ return "([^"]+)"; \}', match[1])) == RESULTS, "바이로파지 결과")
    verify([node.get("Unit") for node in abilities[BUILD].findall("InfoArray")] ==
           [UNITS[entry[0]] for entry in STRUCTURES], "건설 결과")
    lab = UNITS[TECH_LAB]
    for rid, commands in {
        "SICommandCenter": ("RallyCommand,Rally1", "SICommandCenterTrain,Train1"),
        "SIBarracks": ("IH_BarracksTrain,Train1", "IH_BarracksTrain,Train2", f"{ADDON},Build1"),
    }.items():
        unit = units.get(rid, ET.Element("Missing"))
        for command in commands:
            verify(unit.find(f'AbilArray[@Link="{command.split(",")[0]}"]') is not None
                   and unit.find(f'CardLayouts/LayoutButtons[@AbilCmd="{command}"]') is not None,
                   f"{rid} {command}")
    verify(abilities.get(ADDON, ET.Element("Missing")).find(
        f'InfoArray[@index="Build1"][@Unit="{lab}"][@Time="18"]') is not None, "병영 기술실")
    for rid, source_link, count in ((lab, LAB_RESEARCH, 3),
                                    ("SIEngineeringBay", BAY_RESEARCH, 2)):
        research = abilities.get(source_link, ET.Element("Missing"))
        verify(len(research.findall("InfoArray")) == count and all(
            units.get(rid, ET.Element("Missing")).find(
                f'CardLayouts/LayoutButtons[@AbilCmd="{source_link},{info.get("index")}"]') is not None
            and info.find('Button[@Requirements]') is not None for info in research.findall("InfoArray")),
            f"{rid} 연구")

    coop = {rid: layers[-1] for rid, layers in external["unit"].items()}
    for rid in UNITS.values():
        unit = units.get(rid, ET.Element("Missing"))
        verify(bool(external["unit"].get(rid)) and unit.tag == "CUnit", f"{rid} StarCoop 및 맵 정의")
        if rid not in coop:
            continue
        source = inherited_arrays(rid, coop)
        for tag, path in (("AbilArray", "AbilArray"), ("LayoutButtons", "CardLayouts/LayoutButtons")):
            entries = unit.findall(path)
            by_index = {node.get("index"): node for node in entries}
            verify(len(entries) == len(by_index) and all(
                node.get("removed") == "1" or (
                    node.get("Link") if tag == "AbilArray" else node.get("Face") and node.get("Type")
                ) for node in entries), f"{rid} {tag} 빈 항목 또는 중복")
            for index, inherited in enumerate(source[path]):
                local = by_index.get(str(index))
                flight = FLIGHT.search(inherited.get("AbilCmd", inherited.get("Link", "")))
                verify((local is None) if flight else (local is not None),
                       f"{rid} {tag} 상속 슬롯 {index}")
        verify(not any(SI_LOCK.search(value) for node in unit.iter()
                       for key, value in node.attrib.items() if key in {"Requirements", "Link", "Face"}),
               f"{rid} 레벨·위신 요구조건")
    hero = actors.get("IH_DefiledOne", ET.Element("Missing"))
    portrait = actors.get(PORTRAIT_ACTOR, ET.Element("Missing"))
    verify(hero.find(f'PortraitModel[@value="{PORTRAIT}"]') is not None
           and hero.find(f'PortraitActor[@value="{PORTRAIT_ACTOR}"]') is not None
           and portrait.tag == "CActorPortrait" and portrait.find(f'Model[@value="{PORTRAIT}"]') is not None
           and bool(construction_model_path(external["model"], PORTRAIT)), "영웅 패널 감염충 초상화")


def legacy_structure_view(files):
    # The earlier release checks compare against original mission and pre-migration
    # patch fixtures. Normalize only the migrated IDs and layer indexes for those checks.
    from build_v0307 import DATA_PATH, RECORD_IDS, UNITS, replace_ids, text_member

    reverse = {new: old for old, new in RECORD_IDS.items()}
    normalized = {name: replace_ids(data, reverse) if text_member(name) else data
                  for name, data in files.items()}
    for name, data in normalized.items():
        if name.endswith(DATA_PATH + "unitdata.xml"):
            root = parse(data)
            for unit in root:
                if unit.get("id") not in UNITS:
                    continue
                for parent in (unit, *unit.findall("CardLayouts")):
                    for node in list(parent):
                        if node.tag in {"AbilArray", "BehaviorArray", "LayoutButtons", "CardLayouts", "TechAliasArray"}:
                            if node.get("removed") == "1":
                                parent.remove(node)
                            else:
                                node.attrib.pop("index", None)
            normalized[name] = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return normalized


def check(pkg, base, reference, audit):
    failures = []
    notes = []

    def require(condition, message):
        if not condition and message not in failures:
            failures.append(message)

    original, preserved, _ = restore(base)
    with ZipFile(pkg) as archive:
        require(archive.testzip() is None, "ZIP CRC")
        files = {i.filename: archive.read(i) for i in archive.infolist() if not i.is_dir()}
        require(len(files) == sum(not i.is_dir() for i in archive.infolist()), "ZIP 중복 경로")
    meta = lines(files["metadata.txt"])
    version = meta.get("version")
    version_tuple = tuple(int(x) for x in version.split("."))
    si_structures = version_tuple >= (0, 3, 7)
    check_construction_menu = version_tuple >= (0, 3, 6)
    check_revival = version_tuple >= (0, 3, 5)
    check_compound = version_tuple >= (0, 3, 4)
    check_creep_placement = version_tuple >= (0, 3, 3)
    check_scv_economy = check_creep_placement or version_tuple == (0, 3, 2)
    three_maps = check_scv_economy or version_tuple == (0, 3, 1)
    two_maps = three_maps or version_tuple in ((0, 2, 1), (0, 2, 2), (0, 2, 3), (0, 2, 4))
    spore_bolt = version_tuple >= (0, 2, 2) and two_maps
    air_targeting = two_maps and version_tuple >= (0, 2, 3)
    splash = three_maps or version_tuple == (0, 2, 4)
    require(two_maps or (0, 1, 22) <= version_tuple <= (0, 1, 55) and len(version_tuple) == 3
            and version_tuple[:2] == (0, 1), "metadata 버전")
    void = version_tuple >= (0, 1, 23)
    hots_slot = version_tuple >= (0, 1, 25)
    no_coop = version_tuple >= (0, 1, 24)
    if no_coop:
        use_v0124()
        if version_tuple >= (0, 1, 30):  # 0.1.30: 감염된 사령부 = 모드 전용 IH_InfestedCC
            BUILDINGS["CommandCenter"] = "IH_InfestedCC"
        if version_tuple >= (0, 1, 33):  # 0.1.33: 나머지 감염 건물도 IH_ 전용
            for key in [k for k in BUILDINGS if k != "CommandCenter"]:
                BUILDINGS[key] = "IH_" + BUILDINGS[key]
    stukov_skin = (0, 1, 32) <= version_tuple < (0, 1, 37) or version_tuple >= (0, 1, 44)  # 0.1.37: 메뉴 문제 확인용으로 StarCoop 다시 제거  # 0.1.32: 감염된 SCV 외형만 스투코프 (StarCoop 의존성 복귀)
    external, natives = read_reference(reference, void, no_coop and not stukov_skin, version_tuple >= (0, 1, 28))
    if si_structures:
        for mission in (1, 2, 3):
            prefix = f"zlab{mission:02}.SC2Map/"
            check_si_structures({name.removeprefix(prefix): data for name, data in files.items()
                                 if name.startswith(prefix)}, external, mission, require)
        files = legacy_structure_view(files)
    from build_v0122 import update_header

    if void:
        from build_v0123 import (DEPENDENCIES, LAUNCH_MAP, RESTORE_UI, UI_HELPER,
                                 patch_docinfo, patch_ui, replace_dependencies)
        package_map = MAP if hots_slot else LAUNCH_MAP
    else:
        package_map = MAP
    require(pkg.name == OUTPUT_NAME, "배포 파일명")
    from build_v0160 import MAP2

    from build_v0301 import MAP3

    slots = (package_map, MAP2) if two_maps else (package_map,)
    if three_maps:
        slots += (MAP3,)
    require(all(n == "metadata.txt" or (n.startswith(slots) and ".." not in PurePosixPath(n).parts)
                for n in files), "ZIP 맵 경로")
    second = {name.removeprefix(MAP2): files.pop(name) for name in list(files) if name.startswith(MAP2)}
    third = {name.removeprefix(MAP3): files.pop(name) for name in list(files) if name.startswith(MAP3)}
    if void:
        files = {MAP + n[len(package_map):] if n.startswith(package_map) else n: data
                 for n, data in files.items()}
    require(meta.get("campaign") == ("LotV" if void and not hots_slot else "HotS"), "캠페인 metadata")
    require(all(files.get(n) == data for n, data in preserved.items()
                if n not in {MAP + "documentheader", DATA + "sounddata.xml"}),
            "원본 12월 10일 파일 보존")
    header = update_header(original[MAP + "documentheader"])
    if void:
        header = replace_dependencies(header, DEPENDENCIES[:2], DEPENDENCIES[1:] if no_coop and not stukov_skin else DEPENDENCIES)
    require(files.get(MAP + "documentheader") == header, "바이너리 헤더 의존성 및 순서")
    require(files.get(MAP + "banklist.xml") == original[MAP + "banklist.xml"], "원본 banklist 보존")
    dependency = b"        <Value>file:Mods/StarCoop/StarCoop.SC2Mod</Value>\r\n"
    doc = files[MAP + "documentinfo"]
    if stukov_skin:
        require([node.text for node in parse(doc).find("Dependencies")] == list(DEPENDENCIES), "documentinfo 의존성 순서")
        stukov = re.compile(rb'"((?!SISCV"|SICocoonInfestedSCV"|SIMorphtoInfestedSCV"|SICommandCenterTrain")SI[A-Z]\w*|(?!SCV_Stukov_Coop|InfestedGenericUnit_Portrait_Stukov)\w*Stukov\w*|(?!SCV_Stukov)\w*_COOP\w*)"')
        compound_links = {
            b"SICocoonInfestedCivilian", b"SIMorphtoInfestedCivilian", b"SIInfestedCivilian",
            b"SIBuilding_ExplosionLarge", b"SITerran_ConstructionWhat",
            b"InfestedColonist_Structure_Stukov_Coop", b"InfestedColonist_Structure_Stukov_Coop_Death",
            b"InfestedColonist_Structure_Stukov_Coop_Placement",
            b"StukovInfestedCivilianSpawnBroodlingOnDeath",
        } if check_compound else set()
        if si_structures:
            from build_v0304 import BROOD
            compound_links.update(f"IH_Learn_{BROOD}{suffix}".encode() for suffix in ("", "Not", "Count"))
            compound_links.add(f"IH_Research_{BROOD}".encode())
            compound_links.update(token.encode() for token in (
                "SITerranAddOns", "SITechLabBuild", "SITechLabIsDetached", "SIBarracksTechLab",
                "SITechLab_Birth", "SITechLab_Ready", "SITechLab_What", "SITechLab_Yes",
                "TechLab_Stukov_COOP", "TechLab_Stukov_COOP_Death", "TechLab_Stukov_COOP_Placement",
                "TechLabDetached_Stukov_COOP_Death", "SIBuilding_ExplosionMedium", "SITerran_BuildingPlacement",
                "SIMarineTrooperRange", "SIMarinePlaguedMunitions", "SIInfestedTrooperMarinePlaguedMunitions",
            ))
        left = []
        for name, data in files.items():
            if name == DATA + "unitdata.xml" and version_tuple >= (0, 1, 50):
                data = re.sub(rb'<AbilArray Link="SIAdvancedBuild" removed="1"\s*/>', b"", data)
            if (name.startswith(DATA) or name == MAP + "mapscript.galaxy") and set(stukov.findall(data)) - compound_links:
                left.append(name)
        require(not left, "스투코프 감염 참조 0개(감염된 SCV 외형 제외): " + ", ".join(sorted(left)))
    elif no_coop:
        expected = patch_docinfo(original[MAP + "documentinfo"]).replace(dependency, b"", 1)
        require(dependency not in doc and doc == expected, "공허·군심 documentinfo 의존성 (StarCoop 없음)")
        require([node.text for node in parse(doc).find("Dependencies")] == list(DEPENDENCIES[1:]),
                "documentinfo 의존성 순서")
        stukov = re.compile(rb'"(SI[A-Z]\w*|(?!SCV_Stukov_Coop|InfestedGenericUnit_Portrait_Stukov)\w*Stukov\w*|(?!SCV_Stukov)\w*_COOP\w*)"')  # 0.1.42: 감염된 SCV 외형 레코드만 허용
        left = sorted({n for n, d in files.items() if n.startswith(DATA) or n == MAP + "mapscript.galaxy"
                       if stukov.search(d)})
        require(not left, "스투코프 참조 0개: " + ", ".join(left))
    elif void:
        expected = patch_docinfo(original[MAP + "documentinfo"])
        require(doc.count(dependency) == 1 and doc.replace(dependency, b"", 1) == expected,
                "공허·군심·협동전 documentinfo 의존성")
        require([node.text for node in parse(doc).find("Dependencies")] == list(DEPENDENCIES),
                "documentinfo 의존성 순서")
    else:
        require(doc.count(dependency) == 1 and doc.replace(dependency, b"", 1) == original[MAP + "documentinfo"],
                "군심 및 협동전 documentinfo 의존성")

    ko = lines(files[localized("kokr", "gamestrings")])
    base_ko = lines(original[localized("kokr", "gamestrings")])
    if version_tuple >= (0, 1, 50):
        from build_v0150 import BUILD_ABILITY, BUILD_COST, BUILD_TIME, MINERAL_IDS, STRINGS, patch_tutorial

        if version_tuple >= (0, 1, 53):
            from build_v0153 import STRINGS as BUILD_MENU_STRINGS

            if version_tuple >= (0, 1, 54):
                from build_v0154 import STRINGS as DRONE_STRINGS

                BUILD_MENU_STRINGS = BUILD_MENU_STRINGS | DRONE_STRINGS
            STRINGS = STRINGS | BUILD_MENU_STRINGS
        require(all(ko.get(k) == f"{kr} /// {en}" for k, (kr, en) in STRINGS.items()),
                "건설 튜토리얼 표시 문자열")
        base_ko.update({key: ko[key] for key in STRINGS.keys() & base_ko.keys() & ko.keys()})
    require(all(ko.get(k) == v for k, v in base_ko.items()), "원본 표시 문자열 보존")
    missing_bilingual = [k for k, v in ko.items() if not (v == "" and base_ko.get(k) == "")
                         and (not re.fullmatch(r".+ /// .+", v)
                              or (k not in base_ko and not re.search(r"[가-힣]", v.split(" /// ")[0])))]
    require(not missing_bilingual, "한국어 /// English 형식 위반 " + ", ".join(missing_bilingual))
    en = {key: value.rsplit(" /// ", 1)[-1] for key, value in ko.items()}
    for lang in LOCALES:
        strings = files.get(localized(lang, "gamestrings"), b"")
        require(lines(strings) == en, f"{lang} 영어 원문 일치")
    for lang in ("kokr", *LOCALES):
        keys = lines(files.get(localized(lang, "gamehotkeys"), b""))
        require(all(keys.get("Button/Hotkey/" + button) for button in ("IH_InfectionSpores", "IH_InfestStructure")),
                f"{lang} 새 능력 단축키")

    local = defaultdict(dict)
    changes = []
    for name, data in files.items():
        if name.endswith(".xml") or name in (MAP + "documentinfo", MAP + "objects", MAP + "regions"):
            try:
                tree = parse(data)
            except ET.ParseError as error:
                require(False, f"XML {name} {error}")
                continue
        if not name.startswith(DATA) or not name.endswith("data.xml"):
            continue
        kind = name[len(DATA):-len("data.xml")]
        baseline = {node.get("id"): node for node in parse(original[name])} if name in original else {}
        ids = Counter(node.get("id") for node in tree if node.get("id"))
        require(all(count == 1 for count in ids.values()), f"중복 카탈로그 ID {kind}")
        for node in tree:
            rid = node.get("id")
            if rid is None:
                continue
            local[kind][rid] = node
            if rid not in baseline or record_shape(node) != record_shape(baseline[rid]):
                require(rid not in baseline, f"원본 맵 레코드 변경 {kind}:{rid}")
                changes.append((kind, rid, node))
        require(baseline.keys() <= ids.keys(), f"원본 카탈로그 레코드 삭제 {kind}")

    if version_tuple >= (0, 1, 52):
        catalogs = {
            kind: {rid: [*external[kind].get(rid, []), *([local[kind][rid]] if rid in local[kind] else [])]
                   for rid in external[kind].keys() | local[kind].keys()}
            for kind in ("abil", "actor", "model", "unit")
        }
        buildable = {
            info.get("Unit")
            for layers in catalogs["abil"].values() for ability in layers
            if ability.tag == "CAbilBuild"
            for info in ability.findall("InfoArray")
        }
        scoped_buildings = buildable & (local["unit"].keys() - external["unit"].keys())
        if version_tuple >= (0, 1, 54):
            scoped_buildings.update(
                info.get("Unit") for ability in local["abil"].values() if ability.tag == "CAbilBuild"
                for info in ability.findall("InfoArray") if info.get("Unit")
            )
        check_construction_models(scoped_buildings,
                                  catalogs["actor"], catalogs["model"],
                                  lambda problem: require(False, problem))
        if version_tuple >= (0, 1, 54):
            check_production(catalogs, local, lambda problem: require(False, problem))

    def exists(kind, rid):
        return not rid or "##" in rid or rid in local[kind] or rid in external[kind]

    def resolves_model(rid, seen=()):
        if rid in seen:
            return False
        nodes = [local["model"].get(rid), *reversed(external["model"].get(rid, []))]
        for node in nodes:
            if node is None:
                continue
            path = node.find("Model")
            if path is not None and path.get("value"):
                return True
            if parent := node.get("parent"):
                if resolves_model(parent, (*seen, rid)):
                    return True
        return False

    for kind, rid, node in changes:
        allow_patch = kind == "unit" and rid in LOCKED_BUTTONS and all(
            child.tag == "CardLayouts" or (rid == "SICommandCenter" and child.tag == "AbilArray")
            for child in node)
        source_record = external[kind].get(rid, [])
        imported = bool(source_record) or (rid in LIBERTY_PORT and version_tuple >= (0, 1, 28))
        allow_patch = allow_patch or (BUILDINGS is not SI_BUILDINGS and kind == "unit" and rid == "InfestedCC")
        require(rid.startswith("IH_") or allow_patch or imported, f"공용 또는 원본 레코드 변경 {kind}:{rid}")
        require(not LOCK.search(ET.tostring(node, encoding="unicode")), f"사령관 레벨 잠금 {rid}")
        parent = node.get("parent")
        require(exists(kind, parent), f"미정의 부모 {kind}:{rid} → {parent}")
        if kind == "unit" and rid.startswith("IH_") and not parent:
            require(bool(node.findtext("Race") or node.find("Race") is not None), f"유닛 종족 누락 {rid}")
        if kind == "actor" and parent:
            parents = [local[kind].get(parent), *external[kind].get(parent, [])]
            require(not any(p is not None and p.get("unitName") and not p.get("default") for p in parents),
                    f"실제 유닛 액터 상속 {rid} → {parent}")
            if node.tag == "CActorUnit" and not imported:
                redundant = [e for e in node.findall("On") if e.get("Terms", "").split(";")[0] in {"UnitBirth.*", f'UnitBirth.{node.get("unitName")}'}
                             and e.get("Send") == "Create"]
                require(not redundant, f"상속된 UnitBirth Create 중복 {rid}")
        if kind == "model":
            require(resolves_model(rid), f"모델 경로 누락 {rid}")
        for child in node.iter():
            refs = [(XML_REFS[k], v) for k, v in child.attrib.items() if k in XML_REFS]
            child_value = child.get("Link", child.get("value", ""))
            if child.tag in XML_REFS and not (kind == "model" and child.tag == "Model"):
                refs.append((XML_REFS[child.tag], child_value))
            if node.tag.startswith("CAbil") and child.tag == "Abil":
                refs.append(("abil", child_value))
            if node.tag == "CValidatorUnitType" and child.tag == "Value":
                refs.append(("unit", child_value))
            if child.tag == "On":
                for family, link in re.findall(r"(UnitBirth|Behavior|Effect|Abil)\.([\w#]+)", child.get("Terms", "")):
                    refs.append(({"UnitBirth": "unit", "Behavior": "behavior", "Effect": "effect", "Abil": "abil"}[family], link))
                send = child.get("Send", "").split()
                if len(send) > 1 and send[0] in ("Create", "ModelSwap"):
                    refs.append(("model" if send[0] == "ModelSwap" else "actor", send[1]))
            for target_kind, target in refs:
                target = target.split(",")[0]
                require(exists(target_kind, target), f"미정의 {target_kind} {rid} → {target}")
                if target and target_kind == "model" and not target.startswith("##"):
                    require(resolves_model(target), f"모델 경로 확인 실패 {rid} → {target}")

    text = files[MAP + "mapscript.galaxy"].decode("utf-8-sig")
    raw_base = original[MAP + "mapscript.galaxy"].decode("utf-8-sig")
    restored_text, module = original_script(text)
    if not module:
        require(False, "Galaxy 모드 모듈 누락")
    expected_base = patch_ui(raw_base) if void else raw_base
    if version_tuple >= (0, 1, 32):  # 0.1.32: 부화장 변이 완료 → 사령부 감염 완료로 바꾼 원본 트리거
        from build_v0132 import BLOCK_NEW, BLOCK_OLD, TAIL_NEW, TAIL_OLD
        expected_base = expected_base.replace(BLOCK_OLD, BLOCK_NEW, 1).replace(TAIL_OLD, TAIL_NEW, 1)
    if version_tuple >= (0, 1, 34):  # 0.1.34: 사령부 감염이 먼저면 부화장 안내 생략
        from build_v0134 import TEACH_NEW, TEACH_OLD
        expected_base = expected_base.replace(TEACH_OLD, TEACH_NEW, 1)
    if version_tuple >= (0, 1, 36):  # 0.1.36: 부화장 안내 단계에서 감염 능력 허용 (원본 순서 유지)
        from build_v0136 import TEACH_V36
        expected_base = expected_base.replace(TEACH_NEW, TEACH_V36, 1)
    if version_tuple >= (0, 1, 47):  # 0.1.47: 감염된 사령부 일꾼 랠리(RallyCommand)
        expected_base = expected_base.replace('AbilityCommand("Rally", 0), UnitFromId(49)', 'AbilityCommand("RallyCommand", 0), UnitFromId(49)', 1)
    if version_tuple >= (0, 1, 48):  # 0.1.48: 감염 후 부화장 안내 반복 중지
        from build_v0148 import HATCH_NEW, HATCH_OLD
        expected_base = expected_base.replace(HATCH_OLD, HATCH_NEW, 1)
    if version_tuple >= (0, 1, 49):
        from build_v0149 import patch_hatchery_tutorial
        expected_base = patch_hatchery_tutorial(expected_base)
    if version_tuple >= (0, 1, 50):
        expected_base = patch_tutorial(expected_base)
        minerals = [int(unit.get("Id")) for unit in parse(files[MAP + "objects"]).iter("ObjectUnit")
                    if "MineralField" in unit.get("UnitType", "")]
        require(tuple(minerals) == MINERAL_IDS and all(
            f"IH_mineralFields[{i}] = UnitFromId({uid});" in module for i, uid in enumerate(minerals)),
            "원본 광물 지대 전부 재충전")
        require("IH_Income" not in text and "c_playerPropMinerals" not in module
                and "UnitSetPropertyInt(field, c_unitPropResources, MinI(" in module
                and 'TriggerCreate("IH_RefillMineralFields"), 1.0, c_timeGame' in module,
                "광물 매장량 초당 재충전 및 원래 매장량 상한")
        require(module.count("IH_FirstHatcheryReady(") == 1 and restored_text.count("IH_FirstHatcheryReady(") == 2
                and 'IH_Spawn("CommandCenter"' not in module,
                "건설 완료에서만 첫 사령부 진행")
        if version_tuple >= (0, 1, 51):
            from build_v0151 import BUILD_ALLOW, CC_ALLOW, HARVEST_EVENT, WORKER, WORKER_ALLOW
            from build_v0151 import patch_tutorial as patch_worker_tutorial

            expected_base = patch_worker_tutorial(expected_base)
            if version_tuple >= (0, 1, 52):
                from build_v0152 import HATCH_ABILITY, patch_tutorial as patch_construction_tutorial

                expected_base = patch_construction_tutorial(expected_base)
                if version_tuple >= (0, 1, 53):
                    from build_v0153 import patch_tutorial as patch_build_menu_tutorial

                    expected_base = patch_build_menu_tutorial(expected_base)
                    if version_tuple >= (0, 1, 54):
                        from build_v0154 import patch_tutorial as patch_drone_tutorial

                        expected_base = patch_drone_tutorial(expected_base)
                    for lang in ("kokr", *LOCALES):
                        strings = lines(files[localized(lang, "gamestrings")])
                        require(all(strings.get(key) == (f"{ko} /// {en}" if lang == "kokr" else en)
                                    for key, (ko, en) in BUILD_MENU_STRINGS.items()),
                                f"{lang} 건설 메뉴 목표·핑 안내")
                hatch = local["abil"].get(HATCH_ABILITY)
                require(hatch is not None and hatch.find('./Flags[@index="IgnoreUnitCost"][@value="1"]') is not None
                        and hatch.find('./InfoArray[@index="Train1"]/Resource[@index="Minerals"][@value="0"]') is not None,
                        "SCV 고치 부화 비용 0")
                require(local["unit"]["IH_InfestedCC"].find('./TechAliasArray[@value="Alias_Hatchery"]') is not None,
                        "감염된 사령부 부화장 요구조건 별칭")
                pool_card = ('CardLayouts[@CardId="TBl1"]' if version_tuple >= (0, 1, 53)
                             else "CardLayouts")
                for worker_id in (WORKER, "SISCV"):
                    worker = local["unit"].get(worker_id)
                    if version_tuple >= (0, 1, 54):
                        require(worker is None or (
                            worker.find('./AbilArray[@Link="ZergBuild"]') is None
                            and worker.find('./CardLayouts/LayoutButtons[@AbilCmd="ZergBuild,Build4"]') is None
                        ), f"{worker_id}에 산란못 건설 명령이 남음")
                    else:
                        require(worker is not None and worker.find('./AbilArray[@Link="ZergBuild"]') is not None
                                and worker.find(f'./{pool_card}/LayoutButtons[@AbilCmd="ZergBuild,Build4"]') is not None,
                                f"{worker_id} 산란못 건설 명령")
        else:
            WORKER = "SISCV"
            require(module.count("    IH_ReplaceStartingDrone();") == 1
                    and 'IH_Spawn("SISCV", UnitGetOwner(drone), UnitGetPosition(drone)' in module
                    and "gv_startingDrone = worker;" in module and "UnitRemove(drone);" in module
                    and 'UnitRefFromVariable("gv_startingDrone")' in restored_text,
                    "일반·건너뛴 인트로의 기존 첫 일꾼 자리와 선택 이벤트 재사용")
        if check_construction_menu:
            from build_v0306 import START_MINERALS, STRUCTURES

            _, _, BUILD_COST, _, BUILD_TIME, *_ = STRUCTURES[0]
            expected_base = expected_base.replace(
                "c_playerPropMinerals, c_playerPropOperSetTo, 300);",
                f"c_playerPropMinerals, c_playerPropOperSetTo, {START_MINERALS});", 1)
        else:
            START_MINERALS = 300
        ability = local["abil"].get(BUILD_ABILITY)
        scv = local["unit"].get(WORKER)
        cc = local["unit"].get("IH_InfestedCC")
        require(ability is not None and ability.tag == "CAbilBuild" and ability.find(
            f'./InfoArray[@index="Build1"][@Unit="IH_InfestedCC"][@Time="{BUILD_TIME}"]/Button'
            f'[@DefaultButtonFace="{BUILD_ABILITY}"]') is not None
            and cc is not None and cc.find(f'./CostResource[@index="Minerals"][@value="{BUILD_COST}"]') is not None
            and scv is not None and scv.find(f'./AbilArray[@Link="{BUILD_ABILITY}"]') is not None
            and scv.find(f'./CardLayouts/LayoutButtons[@AbilCmd="{BUILD_ABILITY},Build1"]') is not None
            and BUILD_ABILITY in local["button"], "감염된 SCV 건설 카드·대상·비용·시간")
        if version_tuple >= (0, 1, 51):
            require((version_tuple >= (0, 1, 52) or "SISCV" not in local["unit"]) and "SISCV" not in local["actor"]
                    and scv is not None and scv.get("parent") is None,
                    "협동전 SISCV 원본과 독립적인 튜토리얼 일꾼")
            buttons = scv.find("CardLayouts").findall("LayoutButtons") if scv is not None else []
            slots = [(btn.get("Row", "0"), btn.get("Column", "0")) for btn in buttons]
            if version_tuple >= (0, 1, 53):
                submenu = scv.find('./CardLayouts[@CardId="TBl1"]')
                require(len(scv.findall("CardLayouts")) == (3 if check_construction_menu else 2)
                        and not scv.find("CardLayouts").get("CardId")
                        and len(slots) == len(set(slots))
                        and scv.find('./CardLayouts/LayoutButtons[@Face="TerranBuild"][@Type="Submenu"]'
                                     '[@SubmenuCardId="TBl1"][@Row="2"][@Column="0"]') in buttons
                        and all(btn.get("AbilCmd") not in {f"{BUILD_ABILITY},Build1", "ZergBuild,Build4"}
                                for btn in buttons)
                        and submenu is not None and len(submenu.findall("LayoutButtons")) == (7 if check_construction_menu else 5 if check_compound
                                                                            else 2 if version_tuple >= (0, 1, 54) else 3)
                        and submenu.find(f'./LayoutButtons[@Face="{BUILD_ABILITY}"][@Type="AbilCmd"]'
                                         f'[@AbilCmd="{BUILD_ABILITY},Build1"][@Row="0"][@Column="0"]') is not None
                        and submenu.find('./LayoutButtons[@Type="CancelSubmenu"][@Row="2"][@Column="4"]') is not None,
                        "스투코프 기본 건설 카드 배치")
            else:
                require(scv is not None and len(scv.findall("CardLayouts")) == 1
                        and not scv.find("CardLayouts").get("CardId")
                        and len(slots) == len(set(slots))
                        and any(btn.get("AbilCmd") == f"{BUILD_ABILITY},Build1"
                                and btn.get("Face") == BUILD_ABILITY and btn.get("Type") == "AbilCmd"
                                and not btn.get("Requirements") for btn in buttons),
                        "첫 명령 카드에 겹침과 요구조건 없는 건설 버튼")
            worker_actor = local["actor"].get(WORKER)
            require(worker_actor is not None and worker_actor.get("unitName") == WORKER
                    and worker_actor.find('./Model[@value="SCV_Stukov_Coop"]') is not None,
                    "전용 일꾼의 스투코프 외형 연결")
            require(all(restored_text.count(f'"{WORKER}", c_unitCreateIgnorePlacement, '
                                           f'gv_pLAYER_02_DOMINION2, PointFromId({point})') == 1
                        for point in (2, 24))
                    and 'UnitRefFromVariable("gv_startingDrone")' in restored_text
                    and HARVEST_EVENT.replace("DroneHarvest", "SCVHarvest") in restored_text,
                    "두 인트로에서 전용 일꾼 생성 및 구출·채취 이벤트 연결")
            require(all(module.count(call) == 1 for call in (BUILD_ALLOW, CC_ALLOW, WORKER_ALLOW))
                    and text.count(f'TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("{BUILD_ABILITY}", 0)') == 1
                    and 'TechTreeUnitAllow(IH_PLAYER, "SISCV", true);' in module,
                    "플레이어 1 건설 명령 및 일꾼·대상 유닛 허용")
            build = ability.find('./InfoArray[@index="Build1"]') if ability is not None else None
            face = build.find("Button") if build is not None else None
            require(ability is not None and ability.get("parent") is None
                    and ability.find('./FlagArray[@index="PeonMaintained"][@value="1"]') is not None
                    and ability.find('./FlagArray[@index="IgnoreUnitCost"][@value="1"]') is None
                    and ability.find('./ConstructionMover[@value="Construction"]') is not None
                    and face is not None and not face.get("State") and not face.get("Requirements")
                    and build.find("ValidatorArray") is None and build.find("Resource") is None,
                    "요구조건 없는 SCV식 현장 건설과 유닛 비용 사용")
            require(cc is not None and (check_creep_placement or (
                    cc.find('./Footprint[@value="Footprint5x5Contour"]') is not None
                    and cc.find('./PlacementFootprint[@value="Footprint5x5DropOff"]') is not None))
                    and cc.find('./Food[@value="11"]') is not None
                    and scv is not None and scv.find('./Food[@value="-1"]') is not None
                    and f'c_playerPropMinerals, c_playerPropOperSetTo, {START_MINERALS});' in restored_text,
                    "기지 배치 발판, 시작 광물 및 일꾼·기지 보급")
        require(all(lines(files[localized(lang, "gamehotkeys")]).get("Button/Hotkey/" + BUILD_ABILITY)
                    for lang in ("kokr", *LOCALES)), "건설 버튼 단축키")
    if check_compound:
        block = Path(__file__).with_name("compound.galaxy").read_text().rstrip() + "\n\n"
        restored_text = restored_text.replace(block.replace("\n", "\r\n"), "", 1)
        restored_text = restored_text.replace("    IH_InitCompound();\r\n", "", 1)
    if check_revival:
        from build_v0305 import DEFEAT_PENDING, DEFEAT_TEST, patch_function

        if DEFEAT_PENDING + DEFEAT_TEST in restored_text:
            restored_text = patch_function(restored_text, "gt_DefeatAllUnitsKilled",
                                           DEFEAT_PENDING + DEFEAT_TEST, DEFEAT_TEST)
    require(restored_text == expected_base,
            "원본 Galaxy 및 허용된 UI 정리 변경 일치")
    if void:
        require((UI_HELPER in module or (version_tuple >= (0, 1, 35) and "void IH_RestoreGameplayUI() {" in module))
                and restored_text.count(RESTORE_UI) == 6,
                "연출 종료·건너뛰기 UI 복구")
        if version == "0.1.45":
            from build_v0145 import LAYOUT, LAYOUT_DIR, LAYOUT_INDEX, LAYOUT_NAME, MENU_STATE, SHOW_UI

            menu_layouts = {name: data for name, data in files.items()
                            if name.lower().startswith(LAYOUT_DIR.lower())}
            gameplay_restore = module.partition("void IH_RestoreGameplayUI() {")[2].partition("\r\n}")[0]
            galaxy_fix = (SHOW_UI + MENU_STATE).rstrip("\r\n") in gameplay_restore
            layout_fix = menu_layouts == {
                LAYOUT_DIR + "DescIndex.SC2Layout": LAYOUT_INDEX,
                LAYOUT_DIR + LAYOUT_NAME: LAYOUT,
            }
            require((galaxy_fix and not menu_layouts) or (layout_fix and not galaxy_fix),
                    "StarCoop 메뉴 상태 복구")
        esc_ok = version_tuple >= (0, 1, 35)  # 0.1.35: ESC를 누르면 UI 복구만 (가로채지 않음)
        require(not re.search(r"TriggerAddEvent(?:Cinematic)|UISetFrameVisible.*false" if esc_ok else r"TriggerAddEvent(?:Key|Cinematic)|UISetFrameVisible.*false", module),
                "모드 모듈에 ESC 가로채기·게임 UI 숨김 잔존")
        require(not any(name.lower().endswith((".m3", ".dds", ".wav", ".ogg")) and name not in original
                        for name in files), "새 게임 에셋 파일 없음")
    require(text.count("    IH_Start();") == 1, "도입 초기화 호출 1회")
    script = TOKENS.sub(lambda m: ("s" if m[0].startswith('"') else " ") + " " * (len(m[0]) - 1), module)
    delimiters = {")": "(", "}": "{", "]": "["}
    stack = []
    for token in re.findall(r"[(){}\[\]]", script):
        if token in delimiters.values():
            stack.append(token)
        elif not stack or stack.pop() != delimiters[token]:
            require(False, "Galaxy 괄호 균형")
            break
    require(not stack, "Galaxy 괄호 균형")
    declared = signature_map(script)
    trusted = natives | LIBRARY_SIGNATURES | signature_map(raw_base)
    existing_library_calls = set(CALL.findall(raw_base))
    for call in CALL.finditer(script):
        name = call[1]
        if name in FUNCTION_CONTROL:
            continue
        signature = declared.get(name)
        if signature and call.start(1) == signature[1]:
            continue
        if signature:
            require(call.start(1) > signature[1], f"Galaxy 선언 전 호출 {name}")
        signature = signature or trusted.get(name)
        if signature:
            count = arguments(script, call.end())
            require(count == signature[0], f"Galaxy 인수 수 {name} {count}/{signature[0]}")
        elif name.startswith("lib") and name in existing_library_calls:
            notes.append(f"원본 라이브러리 호출 {name}")
        else:
            require(False, f"Galaxy 정의 확인 실패 {name}")
    for fn, arg in (("TriggerCreate", "trigger"), ("UnitBehaviorAdd", "behavior"),
                    ("TriggerAddEventPlayerEffectUsed", "effect"), ("AbilityCommand", "abil")):
        for row in module.splitlines():
            if fn + "(" not in row:
                continue
            values = re.findall(r'"([A-Za-z_][A-Za-z_0-9]*)"', row)
            if not values:
                continue
            rid = values[0]
            if arg == "trigger":
                require(rid in declared and declared[rid][0] == 2, f"Galaxy 트리거 함수 {rid}")
            else:
                require(exists(arg, rid), f"Galaxy 미정의 {arg} {rid}")

    for match in re.finditer(r'"([A-Za-z][A-Za-z_0-9]+)"', module):
        prefix = module[:match.start()].rsplit("\n", 1)[-1]
        for fn, index in UNIT_CALL_ARG.items():
            if re.search(rf"\b{fn}\((?:[^,()]*,){{{index}}}\s*$", prefix):
                require(exists("unit", match[1]), f"Galaxy 생성/허용 유닛 미정의 {match[1]}")

    fixed_convert = version_tuple >= (0, 1, 26)  # 0.1.26: 감염 교체만 같은 자리 배치 무시 (감염 풀림 버그 수정)
    if fixed_convert:
        convert = module[module.index("bool IH_Convert("):module.index("bool IH_CheckWorker(")]
        placement_module = module
        if check_revival:
            from build_v0305 import revival_block

            placement_module = module.replace(revival_block(1), "", 1)
        require(placement_module.count("c_unitCreateIgnorePlacement") == 1 and "c_unitCreateIgnorePlacement" in convert
                and "UnitTypePlacementFromPoint(" in module, "유닛 생성 배치 검사")
        require("c_unitPropLifePercent" in convert and "UnitAddOnChild(" in convert
                and "UnitTypePlacementTestsFromPoint(" not in convert, "건물 교체 위치·체력·부속 처리")
    else:
        require("c_unitCreateIgnorePlacement" not in module and "UnitTypePlacementFromPoint(" in module,
                "유닛 생성 배치 검사")
        require("UnitTypePlacementTestsFromPoint(" in module and "c_unitPropLifePercent" in module
                and "UnitAddOnChild(" in module, "건물 교체 위치·체력·부속 처리")
    require("AchievementsDisable(" in module, "업적 비활성화")
    require("TriggerAddEventUnitTrainProgress(" in module and "c_unitProgressStageComplete" in module,
            "SCV 생산 완료 이벤트")
    hero = local["unit"].get("IH_DefiledOne")
    require(hero is not None and hero.find('./Attributes[@index="Heroic"][@value="1"]') is not None,
            "영웅 속성")
    require(hero is not None and hero.find('./AbilArray[@Link="IH_InfectionSpores"]') is not None
            and hero.find('./AbilArray[@Link="FungalGrowth"]') is None, "영웅 전용 감염 포자")
    def unit_nodes(unit_id):  # 0.1.28: 자날 감염 건물은 맵 안에 정의
        return external["unit"].get(unit_id, []) + ([local["unit"][unit_id]] if unit_id in local["unit"] else [])
    require(all(unit_nodes(src) and unit_nodes(dst)
                and f'if (original == "{src}") {{ return "{dst}"; }}' in module
                for src, dst in BUILDINGS.items()), "감염 건물 대응")
    for source, target in BUILDINGS.items():
        footprint_sizes = []
        for unit_id in (source, target):
            size = None
            for node in reversed(unit_nodes(unit_id)):
                footprint = node.find("Footprint")
                if footprint is not None:
                    size = re.search(r"\d+x\d+", footprint.get("value", ""))
                    break
            footprint_sizes.append(size[0] if size else None)
        require(footprint_sizes[0] is not None and footprint_sizes[0] == footprint_sizes[1],
                f"감염 건물 발판 크기 {source} → {target}")

    require(not re.search(r"\bActor(?:Create|CreateAtPoint|SendToGame)\(", module),
            "Galaxy에서 감염 모델을 별도로 생성하지 않음")
    if void:
        payload = "".join(ET.tostring(node, encoding="unicode")
                          for kind in ("abil", "effect", "behavior", "actor")
                          for rid, node in local[kind].items() if rid.startswith("IH_"))
        require(not re.search(r"SIStukovInfestStructure|ContaminateModel|IH_InfestSpawn|IH_VirophageLaunch",
                              payload), "이전 건물 감염 방식 잔존")
        channel = local["effect"].get("IH_InfestChannel")
        require(channel is not None and all(channel.find(xpath) is not None for xpath in (
            './Flags[@index="Channeled"][@value="1"]', f'./PeriodCount[@value="{50 if version_tuple >= (0, 1, 26) else 150}"]',
            './PeriodicPeriodArray[@value="0.2"]', './PeriodicValidator[@value="IH_InfestTarget"]',
            './ExpireEffect[@value="IH_ApplyInfestation"]')), "자날 감염 채널 및 완료 조건")
        target = local["validator"].get("IH_InfestTarget")
        require(target is not None and all(target.find(f'./CombineArray[@value="{rid}"]') is not None
                for rid in ("NotDead", "CasterNotDead", "IH_Infestable", "IH_TerranStructure",
                            "IH_NotInfesting", "IH_InfestGroundTarget")), "테란 지상 건물 대상 및 채널 검증")
    else:
        overlay = local["actor"].get("IH_InfestationVisual")
        require(overlay is not None and overlay.find("HostSiteOps") is not None, "대상 부착형 감염 연출")

    require("IH_MorphLarva" not in module and "IH_RESOURCES_PER_SECOND" not in module,
            "인계 범위 밖 애벌레 및 반복 지급 제거")

    for details in check_infection_paths(local, external, resolves_model, void):
        require(False, details)

    if version_tuple >= (0, 1, 55):
        check_lab_rat_final(files, local, external, module, raw_base, resolves_model, require, si_structures)

    if spore_bolt:
        check_spore_bolt(files, MAP, local, external, resolves_model, require, air_targeting, splash)
    if two_maps:
        check_back_in_the_saddle(second, files, original, external, require, spore_bolt, air_targeting, splash)

    if three_maps:
        check_rendezvous(third, files, original, external, require, check_revival)

    if check_scv_economy:
        for mission, entries in enumerate(
            ({name.removeprefix(MAP): data for name, data in files.items() if name.startswith(MAP)},
             second, third), 1,
        ):
            check_worker_economy(entries, external, mission, require)
            if check_creep_placement:
                check_infested_placement(entries, external, mission, require, check_compound)
            if check_compound:
                check_compound_economy(entries, external, mission, require, check_construction_menu)
            if check_construction_menu:
                check_construction_cards(entries, external, mission, require)
            if check_revival:
                check_hero_revival(entries, external, natives, mission, require)

    if audit:
        notes.extend(("Galaxy 컴파일 및 게임 실행 미실행", "카탈로그 XML에서 경로 선언 확인. 게임 에셋 실재 미실행."))
    return failures, sorted(set(notes))


def check_hero_revival(files, external, natives, mission, require):
    from build_v0305 import (BURROWED, COCOON, DATA_PATH, DEFEAT_PENDING, DURATION, HERO,
                             LABELS, LAB_RAT_START, LANGUAGES, LIFE, MODEL, PROTECTION_END,
                             SADDLE_DEATH, revival_block)

    def verify(condition, message):
        require(condition, f"zlab{mission:02} 불결한 존재 부활 알 {message}")

    def record(kind, rid):
        root = parse(files[DATA_PATH + kind + "data.xml"])
        node = root.find(f'*[@id="{rid}"]')
        return node if node is not None else ET.Element("Missing")

    script = files["mapscript.galaxy"].decode("utf-8-sig")
    block = revival_block(mission)
    verify(script.count(block) == 1, "공통 스크립트 연결")
    calls = TOKENS.sub(lambda match: "s" if match[0].startswith('"') else " ", block)
    declarations = signature_map(calls)
    for call in CALL.finditer(calls):
        name = call[1]
        declaration = declarations.get(name)
        if name in FUNCTION_CONTROL or (declaration and call.start(1) == declaration[1]):
            continue
        signature = declaration or natives.get(name) or LIBRARY_SIGNATURES.get(name)
        verify(signature is not None and signature[0] == arguments(calls, call.end())
               and (declaration is None or call.start(1) > declaration[1]), f"Galaxy 호출 {name}")

    if mission == 1:
        verify(script.count(LAB_RAT_START) == 1, "실제 영웅 생성·사망 이벤트")
    else:
        verify(script.count("    IH_InitRevival(gv_kerrigan);") == 1, "실제 영웅 초기화")
    if mission == 2:
        verify(script.count(PROTECTION_END + "    IH_saddleFinalCombat = true;") == 1
               and script.count(SADDLE_DEATH + "    TriggerEnable(TriggerGetCurrent(), false);") == 1
               and 'TriggerAddEventUnitDied(gt_DefeatKerriganDead, UnitRefFromVariable("gv_kerrigan"));' in script
               and "TriggerExecute(gt_ObjectiveKerriganMustSurviveFailed, true, false);" in script,
               "원본 보호 해제·사망 패배·최종 전투 부활")
    else:
        verify(script.count(DEFEAT_PENDING) == 1, "부화 중 전멸 패배 유예")
    if mission == 3:
        verify("IH_BeginRevival(gv_kerrigan);" in script and "IH_HatchRevival();" in script
               and "libSwaC_gf_StartKerriganReviveCooldown(" not in script
               and "libSwaC_gf_ReviveHeroInstantly(" not in script,
               "원본 부활 이벤트와 증원 연출 연결")

    unit = record("unit", COCOON)
    verify(unit.tag == "CUnit" and all(unit.find(path) is not None for path in (
        './Race[@value="Zerg"]', f'./LifeStart[@value="{LIFE}"]', f'./LifeMax[@value="{LIFE}"]',
        './FlagArray[@index="Invulnerable"][@value="1"]', f'./BehaviorArray[@Link="{COCOON}"]',
    )) and not unit.findall("CostResource"), "유닛 정의·생명력·비용")
    timer = record("behavior", COCOON)
    verify(timer.find(f'./Duration[@value="{DURATION}"]') is not None
           and timer.find('./DisplayDuration[@index="Self"][@value="1"]') is not None
           and f"IH_REVIVAL_SECONDS = {DURATION};" in script, "부화 시간 표시")
    actor = record("actor", COCOON)
    verify(actor.get("unitName") == COCOON and actor.find(f'./Model[@value="{MODEL}"]') is not None
           and actor.find(f'./DeathArray[@ModelLink="{MODEL}Death"]') is not None
           and actor.find("HeroIcon") is not None, "고치 외형·영웅 아이콘")
    for link, asset in ((MODEL, "KerriganSwarmEgg"), (MODEL + "Death", "KerriganSwarmEggDeath")):
        expected = rf"Assets\Units\Zerg\{asset}\{asset}.m3"
        paths = [node.get("value") for model in external["model"].get(link, []) for node in model.findall("Model")]
        verify(bool(paths) and paths[-1].lower() == expected.lower(), f"군심 모델 경로 {link}")
        verify(not any(name.lower().endswith("/" + asset.lower() + ".m3") for name in files),
               f"군심 모델 참조 {link}")

    for kind in (HERO, BURROWED):
        hero = record("unit", kind)
        verify(all(hero.find(path) is not None for path in (
            './DeathTime[@value="-1"]', './FlagArray[@index="PreventDestroy"][@value="1"]',
            './LifeArmor[@value="3"]', './EnergyStart[@value="300"]', './EnergyRegenRate[@value="1.5"]',
        )), f"부활 대상·방어력·에너지 {kind}")
    hero_actor = record("actor", HERO)
    verify(hero_actor.find(f'./On[@Terms="UnitRevive.{BURROWED}"][@Send="Create"]') is not None
           and hero_actor.find('./Model[@value="Infestor_CollectionSkin_Primal"]') is not None,
           "잠복형 액터와 스킨")
    for locale in LANGUAGES:
        entries = lines(files.get(f"{locale}.sc2data/localizeddata/gamestrings.txt", b""))
        verify(all(entries.get(key) == (f"{ko} /// {en}" if locale == "kokr" else en)
                   for key, (ko, en) in LABELS.items()), f"{locale} 상태 문자열")


def check_worker_economy(files, external, mission, require):
    from build_v0302 import (BUILD, CC, COCOON, DATA_PATH, HATCH, RALLY, SCV, TRAIN,
                             build_structures, economy_permissions)

    def verify(condition, message):
        require(condition, f"zlab{mission:02} {message}")

    unit = {node.get("id"): node for node in parse(files[DATA_PATH + "unitdata.xml"])}
    abilities = {node.get("id"): node for node in parse(files[DATA_PATH + "abildata.xml"])}
    workers = (SCV, "IH_TutorialSCV") if mission == 1 else (SCV,)
    for worker_id in workers:
        worker = unit.get(worker_id, ET.Element("Missing"))
        link = worker.find(f'AbilArray[@Link="{BUILD}"]')
        submenu = worker.find('CardLayouts[1]/LayoutButtons[@Face="TerranBuild"]'
                              '[@Type="Submenu"][@SubmenuCardId="TBl1"]')
        verify(link is not None and link.get("removed") != "1"
               and submenu is not None and submenu.get("removed") != "1"
               and worker.find('CardLayouts[@CardId="TBl1"]/LayoutButtons[@Type="CancelSubmenu"]') is not None,
               f"{worker_id} 기본 건설 탭 연결")
        build = abilities.get(BUILD, ET.Element("Missing"))
        for slot, (target, face, _, _, _) in enumerate(build_structures(mission), 1):
            command = f"Build{slot}"
            button = worker.find(f'CardLayouts[@CardId="TBl1"]/LayoutButtons[@AbilCmd="{BUILD},{command}"]')
            info = build.find(f'InfoArray[@index="{command}"][@Unit="{target}"]/Button')
            verify(button is not None and button.get("Face") == face and button.get("removed") != "1"
                   and target in unit and info is not None and info.get("DefaultButtonFace") == face
                   and not info.get("Requirements") and info.get("State") != "Restricted",
                   f"{worker_id} {target} 건설 명령·대상·요구조건")

    center = unit.get(CC, ET.Element("Missing"))
    for ability, command in ((TRAIN, "Train1"), (RALLY, "Rally1")):
        link = center.find(f'AbilArray[@Link="{ability}"]')
        button = center.find(f'CardLayouts[1]/LayoutButtons[@Type="AbilCmd"][@AbilCmd="{ability},{command}"]')
        verify(link is not None and link.get("removed") != "1"
               and button is not None and button.get("removed") != "1" and not button.get("Requirements"),
               f"{CC} {command} 버튼·능력")
    train_layers = list(external["abil"].get(TRAIN, ()))
    if TRAIN in abilities:
        train_layers.append(abilities[TRAIN])
    train = [info for layer in train_layers if (info := layer.find('InfoArray[@index="Train1"]')) is not None]
    outputs = [child.get("value") for info in train for child in info.findall("Unit")]
    verify(outputs == [COCOON] and all(
        not button.get("Requirements") and button.get("State") != "Restricted"
        for info in train for button in info.findall("Button")
    ), "SCV 고치 생산 대상·요구조건")
    cocoon = external["unit"].get(COCOON, ())
    hatch = abilities.get(HATCH, ET.Element("Missing"))
    verify(any(node.find(f'AbilArray[@Link="{HATCH}"]') is not None
               and node.find('CostResource[@index="Minerals"][@value="50"]') is not None for node in cocoon)
           and any(node.find(f'InfoArray[@index="Train1"]/Unit[@value="{SCV}"]') is not None
                   for node in external["abil"].get(HATCH, ()))
           and hatch.find('Flags[@index="IgnoreUnitCost"][@value="1"]') is not None
           and hatch.find('InfoArray[@index="Train1"]/Resource[@index="Minerals"][@value="0"]') is not None,
           "SCV 생산 광물 50 및 부화 비용 0")

    script = files["mapscript.galaxy"].decode("utf-8-sig")
    permissions = economy_permissions(mission)
    if mission == 1:
        permissions += [
            f'    TechTreeUnitAllow(IH_PLAYER, "{target}", true);'
            for target in (CC, SCV, "IH_TutorialSCV")
        ] + [
            f'    TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("{command}", 0), true);'
            for command in (BUILD, TRAIN)
        ]
    else:
        script = script.split("bool gt_Init01Technology_Func (", 1)[-1].split("void gt_Init01Technology_Init (", 1)[0]
        verify("libSwaC_gf_SetTechRestrictionsCallback(TriggerGetCurrent());" in script,
               "캠페인 기술 제한 콜백 연결")
    for permission in permissions:
        verify(permission in script, f"플레이어 기술 허용 {permission.strip()}")


def check_compound_economy(files, external, mission, require, updated_menu=False):
    from build_v0304 import (BUILD, BUILDINGS, COMPOUND, DATA_PATH, HATCH, LIMIT,
                             RALLY, RESEARCH, SPAWN, WAVE, permissions)

    def verify(condition, message):
        require(condition, f"zlab{mission:02} {message}")

    def catalog(kind):
        return parse(files.get(DATA_PATH + kind + "data.xml", b"<Catalog/>"))

    units = catalog("unit")
    abilities = catalog("abil")
    build = abilities.find(f'CAbilBuild[@id="{BUILD}"]')
    workers = ("SISCV", "IH_TutorialSCV") if mission == 1 else ("SISCV",)
    if not updated_menu:
        for target, source, slot, _, original_slot, *_ in BUILDINGS:
            command = f"Build{slot}"
            entry = build.find(f'InfoArray[@index="{command}"][@Unit="{target}"]')
            originals = [info for layer in external["abil"]["SIAdvancedBuild"]
                         for info in layer.findall(f'InfoArray[@index="Build{original_slot}"][@Unit="{source}"]')]
            button = None if entry is None else entry.find("Button")
            verify(entry is not None and any(entry.get("Time") == info.get("Time") for info in originals)
                   and button is not None and button.get("DefaultButtonFace") == target
                   and button.get("Requirements") == (LIMIT if target == COMPOUND else None)
                   and button.get("State") not in {"Restricted", "Suppressed"},
                   f"{target} 건설 대상·시간·제한")
            cost = units.find(f'CUnit[@id="{target}"]/CostResource[@index="Minerals"]')
            verify(cost is not None and any(
                node.get("value") == cost.get("value") for layer in external["unit"][source]
                for node in layer.findall('CostResource[@index="Minerals"]')
            ), f"{target} 원작 건설 비용")
            for worker in workers:
                layout = units.find(f'CUnit[@id="{worker}"]/CardLayouts[@CardId="TBl1"]'
                                    f'/LayoutButtons[@AbilCmd="{BUILD},{command}"]')
                verify(layout is not None and layout.get("Face") == target and layout.get("Type") == "AbilCmd"
                       and not layout.get("Requirements") and layout.get("removed") != "1",
                       f"{worker} {target} 건설 탭")
    limit = catalog("requirement").find(f'CRequirement[@id="{LIMIT}"]/NodeArray[@index="Use"]')
    verify(limit is not None and limit.get("Link") == LIMIT + "Check"
           and catalog("requirementnode").find(f'CRequirementCountUnit[@id="{LIMIT}Count"]'
                                               f'/Count[@Link="{COMPOUND}"][@State="InProgressOrBetter"]') is not None,
           "거주지 한 채 제한")
    unit = units.find(f'CUnit[@id="{COMPOUND}"]')
    wave = catalog("behavior").find(f'CBehaviorBuff[@id="{WAVE}"]')
    effects = catalog("effect")
    periodic = effects.find(f'CEffectCreatePersistent[@id="{WAVE}"]')
    spawn = effects.find(f'CEffectCreateUnit[@id="{SPAWN}"]')
    verify(unit is not None and unit.find(f'BehaviorArray[@Link="{WAVE}"]') is not None
           and wave is not None and wave.find('BuffFlags[@index="DisableWhileUnderConstruction"][@value="1"]') is not None
           and wave.find('Period[@value="60"]') is not None
           and wave.find(f'PeriodicEffect[@value="{WAVE}"]') is not None
           and periodic is not None and periodic.find('PeriodCount[@value="8"]') is not None
           and periodic.find(f'PeriodicEffectArray[@value="{SPAWN}"]') is not None
           and spawn is not None and spawn.find('SpawnUnit[@value="SICocoonInfestedCivilian"]') is not None
           and spawn.find('CreateFlags[@index="UseFood"][@value="0"]') is not None,
           "거주지 완공 후 60초 주기 자동 고치 생성")
    hatch = [info for layer in external["abil"][HATCH] for info in layer.findall("InfoArray")]
    verify(any(info.get("Time") == "30" and info.get("Effect") == "SIBarracksTrainTimedLifeAB"
               and info.find('Unit[@value="SIInfestedCivilian"]') is not None
               and info.find('Flags[@index="AutoCastOn"][@value="1"]') is not None
               and not info.findall("Resource") for info in hatch)
           and any(layer.find('Flags[@index="IgnoreUnitCost"][@value="1"]') is not None
                   for layer in external["abil"][HATCH]),
           "감염된 거주민 무료 자동 부화")
    script = files["mapscript.galaxy"].decode("utf-8-sig")
    tech = script
    if mission != 1:
        tech = script.split("bool gt_Init01Technology_Func (", 1)[-1].split("void gt_Init01Technology_Init (", 1)[0]
    for permission in permissions(mission):
        verify(permission in tech and permission.replace(", true);", ", false);") not in tech,
               f"플레이어 기술 허용 {permission.strip()}")
    verify(unit is not None and unit.find(f'AbilArray[@Link="{RALLY}"]') is not None
           and unit.find(f'CardLayouts/LayoutButtons[@AbilCmd="{RALLY},Execute"]') is not None
           and abilities.find(f'CAbilEffectTarget[@id="{RALLY}"]/Effect[@value="{RALLY}Point"]') is not None
           and 'TriggerAddEventPlayerEffectUsed(rally, 1, "IH_CompoundRallyPoint");' in script
           and 'TriggerAddEventPlayerEffectUsed(civilian, 1, "IH_CompoundCivilianReady");' in script
           and "    IH_InitCompound();" in script
           and 'OrderTargetingPoint(AbilityCommand("attack", 0), gv_ihCompoundRally)' in script
           and 'Order(AbilityCommand("move", 2)), c_orderQueueAddToEnd' in script
           and units.find('CUnit[@id="SIInfestedCivilian"]/BehaviorArray'
                          '[@Link="IH_CompoundCivilianBirth"]') is not None
           and catalog("behavior").find('CBehaviorBuff[@id="IH_CompoundCivilianBirth"]/FinalEffect'
                                        '[@value="IH_CompoundCivilianReady"]') is not None
           and effects.find('CEffectSet[@id="IH_CompoundCivilianReady"]') is not None,
           "전역 공격 지점·신규 부화 병력 공격 이동과 정지")
    models = external["model"]
    actors = external["actor"]
    for unit_id in ("SICocoonInfestedCivilian", "SIInfestedCivilian"):
        model = next((node.find("Model").get("value") for node in reversed(actors[unit_id])
                      if node.find("Model") is not None), unit_id)
        verify(bool(construction_model_path(models, model)), f"{unit_id} 원작 부화 모델")
    verify(abilities.find(f'CAbilResearch[@id="{RESEARCH}"]/InfoArray[@index="Research4"]'
                          '[@Upgrade="StukovInfestedCivilianSpawnBroodlingOnDeath"]') is not None,
           "거주지 공생충 부화 연구 연결")


def check_construction_cards(files, external, mission, require):
    from build_v0306 import (ADDON, ADDON_TIME, BUILD, COMPOUND, DATA_PATH, LANGUAGES,
                             LIMIT, STRUCTURES, TABS, TAB_KEYS, TECH_LAB,
                             build_permissions, tab_buttons)

    def verify(condition, message):
        require(condition, f"zlab{mission:02} 건설 {message}")

    def catalog(kind):
        return {node.get("id"): node for node in
                parse(files.get(DATA_PATH + kind + "data.xml", b"<Catalog/>")) if node.get("id")}

    def cost(unit):
        return [(entry.get("index"), entry.get("value")) for entry in unit.findall("CostResource")]

    units, abilities, buttons, actors = (catalog(kind) for kind in ("unit", "abil", "button", "actor"))
    build = abilities.get(BUILD, ET.Element("Missing"))
    infos = build.findall("InfoArray")
    verify(build.tag == "CAbilBuild" and len(infos) == len(STRUCTURES)
           and build.find('FlagArray[@index="PeonMaintained"][@value="1"]') is not None
           and build.find('FlagArray[@index="IgnoreUnitCost"][@value="1"]') is None
           and build.find('Flags[@index="IgnoreUnitCost"][@value="1"]') is None
           and build.find('Resource') is None, "명령 수·현장 건설·유닛 비용")
    for slot, (target, face, minerals, gas, duration, *_layout) in enumerate(STRUCTURES, 1):
        unit = units.get(target, ET.Element("Missing"))
        expected = {"Minerals": str(minerals), "Vespene": str(gas)}
        resources = cost(unit)
        verify(len(resources) == len(expected) and dict(resources) == expected
               and not unit.get("parent") and target not in external["unit"], f"{target} 단일 비용")
        verify(unit.find('AbilArray[@Link="BuildInProgress"]') is not None
               and not any(re.search("lift.?off|land", node.get("Link", ""), re.I)
                           for node in unit.findall("AbilArray")), f"{target} 지상 건설 능력")
        info = build.find(f'InfoArray[@index="Build{slot}"]')
        attrs = dict(DefaultButtonFace=face)
        if target == COMPOUND:
            attrs["Requirements"] = LIMIT
        verify(info is not None and info.attrib == dict(index=f"Build{slot}", Unit=target, Time=str(duration))
               and len(info) == 1 and info[0].tag == "Button" and info[0].attrib == attrs
               and face in buttons, f"{target} 명령·요구조건·시간")
        actor = actors.get(target, ET.Element("Missing"))
        verify(actor.find("BuildModel") is not None and actor.find("PlacementModel") is not None
               and actor.find(f'On[@Terms="UnitConstruction.{target}.Start"]'
                              f'[@Send="Create {target}Build"]') is not None, f"{target} 건설 시작 액터")

    limit = catalog("requirement").get(LIMIT, ET.Element("Missing"))
    nodes = catalog("requirementnode")
    compare = nodes.get(LIMIT + "Check", ET.Element("Missing"))
    verify(len(limit) == 1 and limit.find('NodeArray[@index="Use"]'
                                         f'[@Link="{LIMIT}Check"]') is not None
           and compare.tag == "CRequirementLT"
           and [node.attrib for node in compare.findall("OperandArray")] ==
           [dict(index="0", value=LIMIT + "Count"), dict(index="1", value="1")],
           "거주지 한 채 요구조건")

    if mission == 3:
        addon = abilities.get(ADDON, ET.Element("Missing"))
        lab = units.get(TECH_LAB, ET.Element("Missing"))
        verify(dict(cost(lab)) == {"Minerals": "50", "Vespene": "25"}
               and len(cost(lab)) == 2
               and addon.find(f'InfoArray[@index="Build1"][@Unit="{TECH_LAB}"][@Time="{ADDON_TIME}"]') is not None,
               "기술실 부착 비용·시간")

    for worker_id in ("SISCV", "IH_TutorialSCV"):
        worker = units.get(worker_id, ET.Element("Missing"))
        layered = worker_id == "SISCV"
        links = worker.findall(f'AbilArray[@Link="{BUILD}"]')
        verify(len(links) == 1 and not links[0].get("removed")
               and (not layered or worker.find('AbilArray[@Link="SIAdvancedBuild"][@removed="1"]') is not None),
               f"{worker_id} 건설 능력")
        cards = worker.findall("CardLayouts")
        verify([card.get("CardId") for card in cards] == [None, *(card_id for card_id, _ in TABS)],
               f"{worker_id} 카드 수")
        for index, (card_id, face) in enumerate(TABS):
            tab = worker.find(f'CardLayouts[@CardId="{card_id}"]')
            entry = worker.find(f'CardLayouts[1]/LayoutButtons[@Type="Submenu"][@SubmenuCardId="{card_id}"]')
            verify(entry is not None and entry.get("Face") == face and entry.get("Row") == "2"
                   and entry.get("Column") == str(index) and not entry.get("removed"),
                   f"{worker_id} {card_id} 입구")
            expected = list(tab_buttons(index))
            if layered:
                for offset, attrs in enumerate(expected):
                    attrs["index"] = str(offset)
                if index == 0:
                    expected.extend(dict(index=str(offset), removed="1") for offset in range(len(expected), 9))
            verify(tab is not None and (not layered or tab.get("index") == str(index + 1))
                   and [node.attrib for node in tab.findall("LayoutButtons")] == expected,
                   f"{worker_id} {card_id} 위치·명령·중복·빈 버튼")

    keys = {**TAB_KEYS, **{face: key for _, face, *_spec, key in STRUCTURES}}
    for locale in LANGUAGES:
        prefix = f"{locale}.sc2data/localizeddata/"
        hotkeys = lines(files.get(prefix + "gamehotkeys.txt", b""))
        labels = lines(files.get(prefix + "gamestrings.txt", b""))
        verify(all(hotkeys.get("Button/Hotkey/" + face) == key for face, key in keys.items()),
               f"{locale} 단축키")
        verify(all(labels.get(f"Button/{field}/{face}") for _, face, *_ in STRUCTURES
                   for field in ("Name", "Tooltip")), f"{locale} 건설 버튼 문자열")

    script = files["mapscript.galaxy"].decode("utf-8-sig")
    if mission == 1:
        scope = script.split("void IH_Start() {", 1)[-1].split("bool gt_Initialization_Func", 1)[0]
    else:
        scope = script.split("bool gt_Init01Technology_Func (", 1)[-1].split("void gt_Init01Technology_Init (", 1)[0]
    for permission in build_permissions(mission):
        verify(scope.count(permission) == 1 and permission.replace("true);", "false);") not in script,
               f"플레이어 허용 {permission.strip()}")

    models = catalog("model")
    layered_actors, layered_models = (
        {rid: [*external[kind].get(rid, ()), *([local[rid]] if rid in local else [])]
         for rid in external[kind].keys() | local.keys()}
        for kind, local in (("actor", actors), ("model", models))
    )
    check_construction_models({row[0] for row in STRUCTURES}, layered_actors, layered_models,
                              lambda problem: verify(False, problem))


def check_infested_placement(files, external, mission, require, compound=False):
    from build_v0301 import BUILD, BUILDINGS, DATA_PATH, TECH_LAB
    from build_v0303 import COOP_FOOTPRINTS, FOOTPRINT_FIELDS

    def verify(condition, message):
        require(condition, f"zlab{mission:02} 감염 건물 점막 배치 {message}")

    units = {node.get("id"): node for node in parse(files[DATA_PATH + "unitdata.xml"])}
    footprints = {node.get("id"): node for node in
                  parse(files.get(DATA_PATH + "footprintdata.xml", b"<Catalog/>"))}
    abilities = parse(files[DATA_PATH + "abildata.xml"])
    allowed_units = set(BUILDINGS) - {TECH_LAB}
    if compound:
        from build_v0304 import COMPOUND
        allowed_units.add(COMPOUND)
    clone_ids = {"IH_" + source for source in COOP_FOOTPRINTS.values()}
    build = abilities.find(f'CAbilBuild[@id="{BUILD}"]')
    verify(build is not None and not build.get("parent") and not external["abil"].get(BUILD),
           f"{BUILD} 독립 건설 능력")
    if build is not None:
        verify(all(info.get("Unit") in allowed_units for info in build.findall("InfoArray"))
               and all(node.tag not in {"ValidatorArray", "PlacementCheck", *FOOTPRINT_FIELDS}
                       for node in build.iter()),
               f"{BUILD} 대상 유닛의 배치 발판 사용")

    for unit_id, unit in units.items():
        links = [link.get("value", "") if (link := unit.find(field)) is not None else ""
                 for field in FOOTPRINT_FIELDS]
        if unit_id in allowed_units:
            verify(all(link in clone_ids and link in footprints for link in links),
                   f"{unit_id} 전용 충돌·미리보기 발판")
        else:
            verify(clone_ids.isdisjoint(links), f"{unit_id} 전용 발판 참조 범위")

    for clone_id in sorted(clone_ids):
        clone = footprints.get(clone_id)
        sources = external["footprint"].get(clone_id.removeprefix("IH_"), ())
        verify(clone is not None and clone.get("parent") is None
               and clone.find('./Layers[@index="Check"]/Sets/Negative[@index="Creep"][@value="0"]') is not None
               and not any(node.get("index") in {"Creep", "NoCreep"} and node.get("value") != "0"
                           for node in clone.iter() if node.tag in {"Positive", "Negative"})
               and any(record_shape(clone)[2] == record_shape(source)[2] for source in sources),
               f"{clone_id} 점막 검사 해제 및 원본 지형·충돌 조건")


def check_lab_rat_final(files, local, external, module, raw_base, resolves_model, require, si_structures):
    from build_v0154 import BURROWED, HERO
    from build_v0155 import (
        EGG_OFFSETS, HOTKEY, STRINGS, SUMMON, SUMMON_COOLDOWN, SUMMON_ENERGY,
        SUMMON_ICON, UNIT_STATS, VOLLEY, enemy_function,
    )

    slots = re.findall(
        r"libNtve_gf_SetAlliance\(gv_pLAYER_01_USER, (\w+), libNtve_ge_AllianceSetting_Enemy\);",
        raw_base,
    )
    require(len(slots) == 2 and re.findall(r"IH_BuffTerranEnemy\((\w+)\);", module) == slots
            and enemy_function() in module, "원본 적 슬롯만 난이도 피해 보정·최소 보병 공방업 적용")
    init_lines = ["IH_started = true;", "AchievementsDisable(IH_PLAYER);",
                  *(f"IH_BuffTerranEnemy({slot});" for slot in slots),
                  f'TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("{SUMMON}", 0), true);']
    require("\r\n".join("    " + line for line in init_lines) in module
            and module.count("AchievementsDisable(") == 1, "미션 초기화에서 강화·업적 비활성화·소환 허용")
    require('IH_Spawn("Barracks", 2,' in module and "while (i < IH_DEFENDER_BONUS)" in module
            and re.findall(r'IH_Spawn\("SentryGun", (\d+),', module) == ["2", "5"],
            "0.1.54 방어 증원 유지")
    require("SpawningPool" not in local["unit"] and "SpawningPoolResearch" not in local["abil"],
            "StarCoop 산란못 연구 유지")

    owners = {rid for rid, node in local["unit"].items() if node.find(f'./AbilArray[@Link="{SUMMON}"]') is not None}
    cards = {rid for rid, node in local["unit"].items() if node.find(
        f'./CardLayouts/LayoutButtons[@Face="{SUMMON}"][@AbilCmd="{SUMMON},Execute"]') is not None}
    require(owners == cards == {HERO, BURROWED}, "불결한 존재 양쪽 형태 소환 명령")
    ability = local["abil"].get(SUMMON)
    require(ability is not None and ability.tag == "CAbilEffectTarget" and all(
        ability.find(path) is not None for path in (
            f'./CmdButtonArray[@index="Execute"][@DefaultButtonFace="{SUMMON}"]',
            f'./Cost/Vital[@index="Energy"][@value="{SUMMON_ENERGY}"]',
            f'./Cost/Cooldown[@Link="Abil/{SUMMON}"][@Location="Unit"][@TimeUse="{SUMMON_COOLDOWN}"]',
            f'./Effect[@index="0"][@value="{VOLLEY}"]',
        )), "대상 지점 소환·에너지·재사용 대기")
    volley = local["effect"].get(VOLLEY)
    require(volley is not None and volley.tag == "CEffectCreatePersistent"
            and volley.find('./WhichLocation[@Value="TargetPoint"]') is not None
            and volley.find('./PeriodCount[@value="4"]') is not None
            and volley.find('./PeriodicPeriodArray[@value="0"]') is not None
            and [node.get("value") for node in volley.findall("PeriodicEffectArray")] == ["InfestedTerransCreateEgg"]
            and tuple(node.get("value") for node in volley.findall("PeriodicOffsetArray")) == EGG_OFFSETS,
            "같은 시점에 대상 주변 네 위치로 원작 알 투척")
    for kind, rid, path in (
        ("effect", "InfestedTerransCreateEgg", './SpawnUnit[@value="InfestedTerransEgg"]'),
        ("effect", "InfestedTerransCreateEgg", './SpawnEffect[@value="InfestedTerransInitialSet"]'),
        ("effect", "InfestedTerransInitialSet", './EffectArray[@value="InfestedTerransLaunchMissile"]'),
        ("effect", "InfestedTerransLaunchMissile", './FinishEffect[@value="InfestedTerransImpact"]'),
        ("effect", "InfestedTerransImpact", './EffectArray[@value="InfestedTerransMorphToInfestedTerran"]'),
        ("effect", "InfestedTerransMorphToInfestedTerran", './Abil[@value="MorphToInfestedTerran"]'),
        ("unit", "InfestedTerransEgg", './AbilArray[@Link="MorphToInfestedTerran"]'),
        ("abil", "MorphToInfestedTerran", './InfoArray[@Unit="InfestorTerran"]'),
    ):
        require(rid not in local[kind] and any(node.find(path) is not None for node in external[kind].get(rid, [])),
                f"원작 감염된 테란 알 투척·부화 연결 {rid}")
    for model in ("InfestedTerransEgg", "InfestedTerransWeapon", "InfestorTerran"):
        require(resolves_model(model), f"감염된 테란 소환 모델 {model}")
    hatch_layers = external["abil"].get("MorphToInfestedTerran", [])
    target_layers = [*external["unit"].get("InfestorTerran", []), local["unit"].get("InfestorTerran")]
    require(bool(hatch_layers) and all(float(node.get("value", "0")) == 0 for layer in hatch_layers
                                      for node in layer.findall("./InfoArray/Resource"))
            and all(float(node.get("value", "0")) == 0 for layer in target_layers if layer is not None
                    for node in layer.findall("CostResource")), "감염된 테란 알 부화 자원 비용 0")

    button = local["button"].get(SUMMON)
    require(button is not None and button.find('./Icon[@value="' + SUMMON_ICON + '"]') is not None, "원작 감염된 테란 아이콘")
    for lang in ("kokr", *LOCALES):
        strings = lines(files[localized(lang, "gamestrings")])
        keys = lines(files[localized(lang, "gamehotkeys")])
        require(keys.get(f"Button/Hotkey/{SUMMON}") == HOTKEY and all(
            strings.get(key) == (f"{ko} /// {en}" if lang == "kokr" else en)
            for key, (ko, en) in STRINGS.items()), f"{lang} 소환 단축키와 문자열")

    for kind, rid, stats in (
        *(("unit", rid, stats) for rid, stats in UNIT_STATS.items()),
        ("weapon", "InfestedTerranCampaign", {"Range": "5", "Period": "0.61",
                                              "Effect": ("IH_Plagued_InfestedTerranCampaign" if si_structures
                                                         else "InfestedTerranCampaign")}),
        ("effect", "InfestedTerranCampaign", {"Amount": "6"}),
    ):
        node = local[kind].get(rid)
        require(node is not None and all(node.find(f'./{field}[@value="{value}"]') is not None
                                        for field, value in stats.items()), f"맵 전용 감염 유닛 능력치 {kind}:{rid}")
    spore_spawn = local["effect"].get("IH_SporeSpawnTerran")
    require(spore_spawn is not None and spore_spawn.find('./SpawnUnit[@value="InfestorTerran"]') is not None,
            "포자 사망 소환에도 감염된 테란 이동 속도 적용")


def check_production(catalogs, local, report):
    """맵이 추가·변경·연결한 생산과 중간형의 부화 명령을 검사한다."""
    abilities = catalogs["abil"]
    commands = defaultdict(set)
    for unit in local["unit"].values():
        for button in unit.findall("./CardLayouts/LayoutButtons"):
            ability, _, command = button.get("AbilCmd", "").partition(",")
            if command:
                commands[ability].add(command)
    for ability, node in local["abil"].items():
        if node.tag == "CAbilTrain":
            commands[ability].update(info.get("index", "Train1") for info in node.findall("InfoArray"))
    commands["LarvaTrain"].update(("Train1", "Train2", "Train3"))

    actors_by_unit = defaultdict(list)
    for actor, layers in catalogs["actor"].items():
        for unit in {record.get("unitName") for record in layers if record.tag == "CActorUnit"} - {None}:
            actors_by_unit[unit].append(actor)

    def check_model(unit):
        for actor in actors_by_unit[unit]:
            chain = catalog_chain(catalogs["actor"], actor)
            model = next((node.get("value", "") for record in chain
                          if (node := record.find("Model")) is not None), actor)
            model = model.replace("##unitName##", unit).replace("##id##", actor)
            if construction_model_path(catalogs["model"], model):
                return
        report(f"{unit}: 생산 액터 또는 모델 경로 해석 실패")

    def check_hatch(cocoon, ability, chain, command, info):
        ignore_cost = next((flag.get("value") for record in chain
                            if (flag := record.find('./Flags[@index="IgnoreUnitCost"]')) is not None), "0")
        resources = {}
        for layer in reversed(info):
            resources.update({node.get("index"): node.get("value", "0")
                              for node in layer.findall("Resource")})
        if ignore_cost != "1" or any(float(value) != 0 for value in resources.values()):
            report(f"{cocoon}: {ability},{command} 부화 비용 0 필요")

    pending = [(ability, command, None) for ability, entries in commands.items() for command in entries]
    seen = set()
    while pending:
        ability, command, source = pending.pop()
        if (ability, command, source) in seen:
            continue
        seen.add((ability, command, source))
        chain = list(catalog_chain(abilities, ability))
        if not chain or (chain[0].tag != "CAbilTrain" and
                         (source is None or chain[0].tag != "CAbilMorph")):
            continue
        selector = f'./InfoArray[@index="{command}"]' if command != "Execute" else './InfoArray'
        info = [element for record in chain if (element := record.find(selector)) is not None]
        morph_unit = next((node.get("value") for record in chain
                           if (node := record.find("MorphUnit")) is not None), None)
        if morph_unit:
            check_model(morph_unit)
            if any(record.find(f'./AbilArray[@Link="{ability}"]') is not None
                   for record in catalog_chain(catalogs["unit"], morph_unit)):
                source = morph_unit
        if source:
            check_hatch(source, ability, chain, command, info)
        output = next((layer for layer in info if layer.findall("Unit") or layer.get("Unit")), None)
        if output is None:
            continue
        units = {node.get("value") for node in output.findall("Unit")} | {output.get("Unit")}
        for unit in units - {None, ""}:
            check_model(unit)
            unit_chain = list(catalog_chain(catalogs["unit"], unit))
            if not any(re.search(r"Egg|Cocoon", record.get("id", ""), re.I) for record in unit_chain):
                continue
            for record in unit_chain:
                for button in record.findall("./CardLayouts/LayoutButtons"):
                    followup, _, slot = button.get("AbilCmd", "").partition(",")
                    if slot.startswith("Train") or slot == "Execute":
                        pending.append((followup, slot, unit))


def check_infection_paths(local, external, resolves_model, void):
    """효과의 실행 링크만 따라가며 분기, 착탄, 사망 응답과 생성 결과를 검사한다."""
    for ability, expected in {
        "IH_InfectionSpores": {
            "effect": {"IH_SporeLM", "IH_SporeSearch", "IH_SporeDamage", "IH_SporeDeath"},
            "behavior": {"IH_SporeFungal", "IH_SporeMovement", "IH_InfectionSporesMark"},
            "unit": {"IH_SporeMissile", INFESTED_MARINE, "InfestorTerran", "Broodling"},
        },
        "IH_InfestStructure": {
            "effect": {"IH_InfestChannel", "IH_VileStreamLM", "IH_VileStreamImpact",
                       "IH_ApplyInfestation", "IH_InfestationComplete"},
            "behavior": {"IH_Infesting"},
            "unit": {"IH_VileStreamWeapon"},
        } if void else {
            "effect": {"IH_VirophageLaunch", "IH_InfestImpact", "IH_InfestSpawn", "IH_InfestationComplete"},
            "behavior": {"IH_Infesting"},
            "unit": {"IH_VirophageMissile", "StukovInfestBroodling"},
        },
    }.items():
        visited = set()
        pending = [("abil", ability)]
        effect_fields = {
            "Effect", "EffectArray", "ImpactEffect", "InitialEffect", "PeriodicEffect",
            "PeriodicEffectArray", "ExpireEffect", "FinalEffect", "SpawnEffect", "CaseDefault",
        }
        while pending:
            kind, rid = pending.pop()
            if (kind, rid) in visited:
                continue
            visited.add((kind, rid))
            records = [local[kind][rid]] if rid in local[kind] else external[kind].get(rid, [])
            if not records:
                yield f"{ability} 사슬에 미정의 {kind} {rid}"
                continue
            if kind == "unit":
                continue
            for record in records:
                for child in record.iter():
                    if child.tag in effect_fields and child.get("value"):
                        pending.append(("effect", child.get("value")))
                    if child.tag in {"AreaArray", "CaseArray", "DeathResponse"} and child.get("Effect"):
                        pending.append(("effect", child.get("Effect")))
                    if child.tag in {"Behavior", "BehaviorLink"} and child.get("value"):
                        pending.append(("behavior", child.get("value")))
                    if child.tag in {"SpawnUnit", "AmmoUnit"} and child.get("value"):
                        pending.append(("unit", child.get("value")))
        for kind, targets in expected.items():
            for rid in sorted(targets):
                if (kind, rid) not in visited:
                    yield f"{ability}에서 {rid}에 도달하지 못함"

    for unit_id in ("IH_SporeMissile", "IH_VileStreamWeapon" if void else "IH_VirophageMissile"):
        unit = local["unit"].get(unit_id)
        mover = unit.find("Mover") if unit is not None else None
        if mover is None or not (mover.get("value") in local["mover"] or mover.get("value") in external["mover"]):
            yield f"투사체 이동기 정의 없음 {unit_id}"
        actor = next((item for item in local["actor"].values() if item.tag == "CActorMissile"
                      and item.get("unitName") == unit_id), None)
        if actor is None or not resolves_model(unit_id):
            yield f"투사체 액터·모델 경로 없음 {unit_id}"

    for rid in ((INFESTED_SCV,) if BUILDINGS is not SI_BUILDINGS else (*BUILDINGS.values(), "SISCV", "SIInfestedMarine")):
        unit = local["unit"].get(rid)
        actor = local["actor"].get(rid)
        if unit is None or unit.find("Race") is None:
            yield f"감염 유닛의 맵 내 정의 없음 {rid}"
        if actor is None or actor.get("unitName") != rid:
            yield f"감염 유닛의 맵 내 액터 없음 {rid}"
            continue
        model = actor.find("Model")
        if model is not None and model.get("value") == "SCV_Stukov_Coop":
            continue  # 0.1.32: 협동전(StarCoop 의존성)의 스투코프 감염된 SCV 모델을 그대로 쓴다
        record = local["model"].get(model.get("value")) if model is not None else None
        path = record.find("Model") if record is not None else None
        if path is None or not re.fullmatch(r"Assets\\[^#]+\.m3", path.get("value", ""), re.I):
            yield f"감염 유닛의 명시적 모델 경로 없음 {rid}"

    mark = local["behavior"].get("IH_InfectionSporesMark")
    if mark is None or mark.find('./MaxStackCount[@value="1"]') is None:
        yield "포자 표식 최대 중첩 1 누락"
    for suffix, expected_unit in (("Marine", INFESTED_MARINE), ("Terran", "InfestorTerran"),
                                  ("Protoss", "Broodling"), ("Zerg", "Broodling")):
        spawn = local["effect"].get("IH_SporeSpawn" + suffix)
        if spawn is None or spawn.find(f'./SpawnUnit[@value="{expected_unit}"]') is None or (
                spawn.find('./SpawnCount[@value="1"]') is None or
                spawn.find('./SpawnOwner[@Value="Caster"]') is None):
            yield f"포자 사망 생성 1기 및 시전자 소유권 확인 실패 {suffix}"


def check_back_in_the_saddle(files, first, baseline, external, require, spore_bolt=False, air_targeting=False, splash=False):
    from build_v0123 import DEPENDENCIES
    from build_v0160 import (DATA_PATH, DEBRIS_DAMAGE, HERO, BURROWED, HERO_NAME, HERO_MODEL, MAGAZINE,
                             REMOVED_TRIGGERS, SUMMON, TERRAN_SLOT, ZERG_SLOT, catalog_delta)

    def report(problem):
        require(False, f"zlab02 {problem}")

    def verify(condition, message):
        if not condition:
            report(message)

    mandatory = {"mapscript.galaxy", "objects", "banklist.xml", "mapinfo", "documentinfo",
                 "documentheader", "regions", "t3heightmap", "t3texturemasks", "triggers",
                 "base.sc2data/cutscenes/index.version"}
    verify(mandatory <= files.keys(), "필수 맵 파일 누락")
    if not mandatory <= files.keys():
        return
    verify(tuple(node.text for node in parse(files["documentinfo"]).findall("./Dependencies/Value"))
           == DEPENDENCIES, "의존성 순서")
    packed_dependencies = len(DEPENDENCIES).to_bytes(4, "little") + b"".join(
        dep.encode("ascii") + b"\0" for dep in DEPENDENCIES
    )
    verify(files["documentheader"][44:].startswith(packed_dependencies), "바이너리 헤더 의존성")
    for name, data in first.items():
        if name.startswith(MAP) and name.endswith(".version"):
            verify(files.get(name.removeprefix(MAP)) == data, f"컴포넌트 버전 {name}")

    objects = parse(files["objects"])
    ids = [node.get("Id") for node in objects if node.get("Id")]
    verify(len(ids) == len(set(ids)), "배치 ID 중복")
    hero = objects.find('./ObjectUnit[@Id="8"]')
    verify(hero is not None and (hero.get("UnitType"), hero.get("Player")) == (HERO, "1"), "플레이어 영웅 ID 8")
    verify(len(objects.findall('./ObjectUnit[@Player="4"]')) == 76, "야생 저그 51+25 배치")
    script = files["mapscript.galaxy"].decode("utf-8-sig")
    verify(not re.search(r'KerriganGhostLab|MindBolt|PsionicLift|CampaignAwardAchievement|VictoryPanelAddAchievement', script)
           and all(f"gt_{name}" not in script for name in REMOVED_TRIGGERS), "캐리건 전용 기술·업적 참조")
    for link in (
        'AchievementsDisable(gv_pLAYER_01_USER);',
        'gv_kerrigan = UnitFromId(8);',
        'libSwaC_gf_SetHeroPanelUnit(1, gv_kerrigan);',
        f'UnitMagazineArm(gv_kerrigan, AbilityCommand("{MAGAZINE}", 0), 1);',
        'TriggerExecute(gt_FirstDoorAttackQ, true, false);',
        'TriggerExecute(gt_MakeBridgeBattleForcesTakeDamage, false, true);',
        f'IH_BuffTerranEnemy({TERRAN_SLOT});',
        'IH_Infesting", c_unitBehaviorChangeCreate)',
        'EndCampaignMission(gv_pLAYER_01_USER, c_gameOverVictory)',
        'EndCampaignMission(gv_pLAYER_01_USER, c_gameOverDefeat)',
    ):
        verify(link in script, f"스크립트 연결 {link}")
    declarations = set(re.findall(r"(?m)^trigger (gt_\w+);", script))
    functions = set(re.findall(r"(?m)^(?:bool|void) (gt_\w+) \(", script))
    verify(set(re.findall(r"\bgt_\w+\b", script)) <= declarations | functions,
           "트리거 선언과 함수 연결")
    verify(script.count("IH_BuffTerranEnemy(") == 2
           and script.count("IH_ZergWaveCount(") == 32
           and len(re.findall(rf"(?m)^.*CreateUnitsAtPoint2\(IH_ZergWaveCount.*\b{ZERG_SLOT}\b", script)) == 31
           and '"ZergMeleeWeaponsLevel1"' not in script and '"ZergMissileWeaponsLevel1"' not in script,
           "적 슬롯 제한 및 저그 공세")
    verify(all(f'CreateObjectiveCampaign("ZLab02Objective{number:02}")' in script for number in range(1, 8)),
           "원본 목표 7개")

    ko_path = localized("kokr", "gamestrings").removeprefix(MAP)
    ko = lines(files.get(ko_path, b""))
    verify(ko.get("Unit/Name/" + HERO) == HERO_NAME and ko.get("MapInfo/Player01/Name") == HERO_NAME,
           "영웅 한영 이름")
    verify(all(value == "" or re.fullmatch(r".+ /// .+", value) for value in ko.values()), "한국어 /// English")
    en = {key: value.rsplit(" /// ", 1)[-1] for key, value in ko.items()}
    for lang in ("kokr", *LOCALES):
        name = localized(lang, "gamestrings").removeprefix(MAP)
        if lang != "kokr":
            verify(lines(files.get(name, b"")) == en, f"{lang} 영어 원문 일치")
        hotkeys = lines(files.get(localized(lang, "gamehotkeys").removeprefix(MAP), b""))
        verify(all(hotkeys.get("Button/Hotkey/" + button) for button in
                   ("IH_InfectionSpores", "IH_InfestStructure", SUMMON)), f"{lang} 영웅 단축키")

    local = defaultdict(dict)
    for name, data in files.items():
        if name.endswith(".xml") or name in ("objects", "documentinfo", "regions", "triggers"):
            tree = parse(data)
            if name.startswith(DATA_PATH) and name.endswith("data.xml"):
                entries = [node for node in tree if node.get("id")]
                kind = name[len(DATA_PATH):-len("data.xml")]
                local[kind] = {node.get("id"): node for node in entries}
                verify(len(local[kind]) == len(entries), f"중복 카탈로그 ID {kind}")
    for name, records in catalog_delta(first, baseline):
        kind = name[len(DATA_PATH):-len("data.xml")]
        for record in records:
            rid = record.get("id")
            actual = local[kind].get(rid)
            if rid in (HERO, BURROWED) and actual is not None:
                magazine = actual.find(f'./AbilArray[@Link="{MAGAZINE}"]')
                verify(magazine is not None, f"레이너 동행 능력 {rid}")
                if magazine is not None:
                    actual.remove(magazine)
                    verify(record_shape(record) == record_shape(actual), f"공유 레코드 {kind}:{rid}")
                    actual.append(magazine)
                continue
            if rid == "IH_SporeInitialSet":
                record = ET.fromstring(ET.tostring(record))
                ET.SubElement(record, "EffectArray", value="IH_M02_SporeDebrisSearch")
            verify(actual is not None and record_shape(record) == record_shape(actual), f"공유 레코드 {kind}:{rid}")
    for kind, rid, path in (
        ("effect", "IH_M02_SporeDebrisSearch", './AreaArray[@Effect="IH_M02_SporeDebrisDamage"]'),
        ("effect", "IH_M02_SporeDebrisDamage", './ValidatorArray[@value="IH_M02_IsDebris"]'),
        ("effect", "IH_M02_SporeDebrisDamage", f'./Amount[@value="{DEBRIS_DAMAGE}"]'),
        ("validator", "IH_M02_IsDebris", './Value[@value="UmojanLabDebris"]'),
    ):
        node = local[kind].get(rid)
        verify(node is not None and node.find(path) is not None, f"잔해 파괴 연결 {rid}")

    catalogs = {
        kind: {rid: [*external[kind].get(rid, []), *([local[kind][rid]] if rid in local[kind] else [])]
               for rid in external[kind].keys() | local[kind].keys()}
        for kind in ("abil", "actor", "model", "unit")
    }
    def resolves_model(rid):
        return bool(construction_model_path(catalogs["model"], rid))

    for rid in (HERO_MODEL, "InfestedTerransEgg", "InfestedTerransWeapon", "InfestorTerran"):
        verify(resolves_model(rid), f"영웅·소환 모델 경로 {rid}")
    for details in check_infection_paths(local, external, resolves_model, True):
        report(details)
    check_production(catalogs, local, report)
    buildable = {info.get("Unit") for ability in local["abil"].values() if ability.tag == "CAbilBuild"
                 for info in ability.findall("InfoArray") if info.get("Unit")}
    check_construction_models(buildable, catalogs["actor"], catalogs["model"], report)
    if spore_bolt:
        check_spore_bolt(files, "", local, external, resolves_model, verify, air_targeting, splash)


def check_rendezvous(files, first, baseline, external, require, revival=False):
    from build_v0123 import DEPENDENCIES
    from build_v0160 import DATA_PATH, HERO, HERO_NAME, catalog_delta
    from build_v0301 import (ADDON, BARRACKS, BAY_RESEARCH, BUILD, BUILDINGS, CC,
                             DEFENSES, ENGINEERING, LAB_RESEARCH, RANGED_WEAPONS, RESEARCH, TECH_LAB, WORKERS)

    def verify(condition, message):
        require(condition, "zlab03 " + message)

    mandatory = {"objects", "mapscript.galaxy", "mapinfo", "documentinfo", "documentheader",
                 "regions", "triggers", "t3heightmap", "t3texturemasks", "customai",
                 "aib58073eb.galaxy", "aic8b8f737.galaxy", "aie0c99455.galaxy"}
    mandatory.update(name.removeprefix(MAP) for name in first if name.startswith(MAP) and name.endswith(".version"))
    verify(mandatory <= files.keys(), "필수 맵 파일")
    if not mandatory <= files.keys():
        return
    verify(tuple(node.text for node in parse(files["documentinfo"]).findall("./Dependencies/Value"))
           == DEPENDENCIES, "의존성 순서")
    packed = len(DEPENDENCIES).to_bytes(4, "little") + b"".join(
        dep.encode("ascii") + b"\0" for dep in DEPENDENCIES
    )
    verify(files["documentheader"][44:].startswith(packed), "바이너리 헤더 의존성")

    objects = parse(files["objects"])
    units = {node.get("Id"): node for node in objects.findall("ObjectUnit")}
    verify(units["1"].get("UnitType") == CC and units["1"].get("Position") == "31.5,26.5,0"
           and units["1"].get("Player") == "1", "원본 위치의 감염된 사령부")
    verify({oid for oid, node in units.items()
            if (node.get("UnitType"), node.get("Player")) == ("SISCV", "1")} == set(WORKERS)
           and len(objects.findall('./ObjectUnit[@Player="1"][@UnitType="Drone"]')) == 4, "혼합 일꾼 4+4")
    script = files["mapscript.galaxy"].decode("utf-8-sig")
    legacy_script = script
    if revival:
        from build_v0305 import revival_block

        legacy_script = script.replace(revival_block(3), "", 1)
    verify(script.count(f'UnitCreate(1, "{HERO}", 0, gv_pLAYER_01_USER') == 2
           and script.count("libSwaC_gf_RegisterCampaignKerrigan(") == 1
           and not re.search(r'KerriganGhostLab|"KerriganWalk"|"Hatchery"|MindBolt|PsionicLift|CampaignAwardAchievement', legacy_script),
           "영웅 생성·원본 연출·튜토리얼 전환")
    for link in (
        'TriggerAddEventUnitBehaviorChange(TriggerCreate("IH_Convert"), null, "IH_Infesting"',
        'TriggerAddEventTimePeriodic(TriggerCreate("IH_RefillResources"), 1.0, c_timeGame)',
        'UnitSetPropertyInt(field, c_unitPropResources, MinI(current + IH_RESOURCE_REFILL, capacity))',
        'UnitGroup("Extractor", c_playerAny', 'const int IH_RESOURCE_REFILL = 1;',
        'libSwaC_gf_SetHeroPanelUnit(1, gv_kerrigan);', 'AchievementsDisable(1);',
        'AbilityCommand("RallyCommand", 0), PointFromId(80)',
        'c_gameOverVictory', 'c_gameOverDefeat',
    ):
        verify(link in script, f"스크립트 연결 {link}")
    for oid, node in units.items():
        if cap := node.get("Resources"):
            xy = ", ".join(node.get("Position").split(",")[:2])
            field = f"IH_GasDeposit(Point({xy}))" if node.get("UnitType") == "VespeneGeyser" else f"UnitFromId({oid})"
            verify(f"IH_Refill({field}, {cap});" in script, f"지점 회복 상한 {oid}")
    verify(set(re.findall(r"IH_BuffTerranEnemy\((\d+)\)", script)) == {"3", "4", "7"}
           and all(f"UnitSetPropertyFixed(UnitFromId({oid}), c_unitPropLifeMax" in script
                   for oid in DEFENSES), "자치령 슬롯 및 벙커 강화")

    ko = lines(files.get("kokr.sc2data/localizeddata/gamestrings.txt", b""))
    verify(ko.get("Unit/Name/" + HERO) == HERO_NAME and
           all(not value or (re.search("[가-힣]", value.partition(" /// ")[0])
                             and value.partition(" /// ")[2]) or key.startswith("Param/Expression/") or value == "0 /// 0"
               for key, value in ko.items()),
           "한국어 /// English")
    en = {key: value.rsplit(" /// ", 1)[-1] for key, value in ko.items()}
    for lang in ("kokr", *LOCALES):
        root = f"{lang}.sc2data/localizeddata/"
        if lang != "kokr":
            verify(lines(files.get(root + "gamestrings.txt", b"")) == en, f"{lang} 영어 원문 일치")
        keys = lines(files.get(root + "gamehotkeys.txt", b""))
        verify(all(keys.get("Button/Hotkey/" + face) for face in
                   (TECH_LAB, ENGINEERING, BARRACKS, *("IH_Research_" + rid for rid in RESEARCH))), f"{lang} 단축키")

    local = defaultdict(dict)
    for name, data in files.items():
        if name.endswith(".xml") or name in ("objects", "documentinfo", "regions", "triggers", "customai"):
            tree = parse(data)
            if name.startswith(DATA_PATH) and name.endswith("data.xml"):
                kind = name[len(DATA_PATH):-len("data.xml")]
                records = [node for node in tree if node.get("id")]
                local[kind] = {node.get("id"): node for node in records}
                verify(len(records) == len(local[kind]), f"중복 카탈로그 ID {kind}")
                for node in records:
                    parent = node.get("parent")
                    if parent and kind not in ("light", "soundtrack"):
                        verify(parent in local[kind] or parent in external[kind]
                               or tree.find(f'./*[@id="{parent}"]') is not None,
                               f"카탈로그 부모 {kind}:{parent}")
    shared = {"IH_DefiledOne", "IH_DefiledOneBurrowed", "IH_InfectionSpores",
              "IH_InfestStructure", "IH_SummonInfestedTerrans", "IH_InfestedCC"}
    for name, records in catalog_delta(first, baseline):
        kind = name[len(DATA_PATH):-len("data.xml")]
        for record in records:
            rid = record.get("id")
            if rid in shared:
                actual = local[kind].get(rid)
                if rid == CC and kind == "unit" and actual is not None:
                    actual = parse(ET.tostring(actual))
                    for xpath in ('AbilArray[@Link="TrainQueen"]', 'AbilArray[@Link="RallyHatchery"]',
                                  'CardLayouts/LayoutButtons[@AbilCmd="TrainQueen,Train1"]'):
                        node = actual.find(xpath)
                        verify(node is not None, f"사령부 원본 튜토리얼 {xpath}")
                        if node is not None:
                            parent = actual.find("CardLayouts") if "/" in xpath else actual
                            parent.remove(node)
                verify(actual is not None and record_shape(actual) == record_shape(record),
                       f"공유 카탈로그 {kind}:{rid}")

    def has(kind, rid, path):
        return local[kind].get(rid, ET.Element("Missing")).find(path) is not None

    verify(has("behavior", "MineralFieldMinerals", 'Flags[@index="RemoveWhenEmpty"][@value="0"]')
           and has("behavior", "MineralFieldMinerals", 'Capacity[@value="1950"]')
           and has("behavior", "HarvestableVespeneGeyserGasZerg", 'Capacity[@value="3000"]'),
           "광물 고갈 후 존속·추출장 매장량 상한")
    verify(has("abil", ADDON, f'InfoArray[@Unit="{TECH_LAB}"]')
           and has("unit", TECH_LAB, f'AddedOnArray[@UnitLink="{BARRACKS}"]')
           and has("unit", BARRACKS, f'CardLayouts/LayoutButtons[@AbilCmd="{ADDON},Build1"]'),
           "병영 기술실 부착 경로")
    for structure, slot in ((CC, 1), (BARRACKS, 2), (ENGINEERING, 3)):
        verify(has("abil", BUILD, f'InfoArray[@index="Build{slot}"][@Unit="{structure}"]')
               and has("unit", "SISCV", f'CardLayouts[@index="1"]/LayoutButtons[@AbilCmd="{BUILD},Build{slot}"]'),
               f"건설로봇 건설 탭 {structure}")
    for research_id, upgrades, structure in (
        (LAB_RESEARCH, tuple(RESEARCH)[:3], TECH_LAB),
        (BAY_RESEARCH, tuple(RESEARCH)[3:], ENGINEERING),
    ):
        for index, upgrade in enumerate(upgrades, 1):
            info = local["abil"][research_id].find(f'InfoArray[@index="Research{index}"]')
            req = "IH_Learn_" + upgrade
            verify(info is not None and info.get("Time") == "60" and info.get("Upgrade") == upgrade
                   and {node.get("index"): node.get("value") for node in info.findall("Resource")}
                   == {"Minerals": "100", "Vespene": "100"}
                   and info.find(f'Button[@Requirements="{req}"]') is not None
                   and has("requirement", req, f'NodeArray[@index="Show"][@Link="{req}Not"]')
                   and has("requirementnode", req + "Not", f'OperandArray[@value="{req}Count"]')
                   and has("requirementnode", req + "Count", f'Count[@State="QueuedOrBetter"][@Link="{upgrade}"]')
                   and has("unit", structure,
                           f'CardLayouts/LayoutButtons[@AbilCmd="{research_id},Research{index}"]'),
                   f"유료 연구 및 중복 방지 {upgrade}")
    for weapon, damage in RANGED_WEAPONS.items():
        hit = "IH_Plagued_" + weapon
        verify(has("upgrade", "SIMarineTrooperRange", f'EffectArray[@Reference="Weapon,{weapon},Range"][@Value="1"]')
               and has("weapon", weapon, f'Effect[@value="{hit}"]')
               and has("effect", hit, f'EffectArray[@value="{damage}"]')
               and has("effect", hit, 'EffectArray[@value="IH_ApplyPlague"]'),
               f"망막 증강·역병 탄약 {weapon}")
    verify(has("effect", "IH_ApplyPlague", 'ValidatorArray[@value="HavePlaguedMunitions"]')
           and has("effect", "IH_ApplyPlague", 'Behavior[@value="SIInfestedTrooperMarinePlaguedMunitions"]')
           and all(has("unit", unit, 'BehaviorArray[@Link="StukovInfestedCivilianSpawnBroodlingOnDeath"]')
                   for unit in ("InfestedCivilian", "InfestedCivilianBurrowed")),
           "연구 완료 후 원본 협동전 효과")
    verify(has("abil", "TrainQueen", 'InfoArray[@index="Train1"]/Button[@Requirements="HaveSpawningPool"]')
           and 'TechTreeAbilityAllow(1, AbilityCommand("TrainQueen", 0), true);' in script,
           "여왕 원본 생산 조건과 명령")
    for rid in BUILDINGS:
        verify(has("upgrade", "IH_BuildingArmor", f'EffectArray[@Reference="Unit,{rid},LifeArmor"][@Value="2"]')
               and has("upgrade", "IH_BuildingLife", f'EffectArray[@Reference="Unit,{rid},LifeMax"][@Value="150"]'),
               f"건물 연구 효과 {rid}")
    catalogs = {
        kind: {rid: [*external[kind].get(rid, []), *([local[kind][rid]] if rid in local[kind] else [])]
               for rid in external[kind].keys() | local[kind].keys()}
        for kind in ("abil", "actor", "model", "unit")
    }

    def resolves_model(rid):
        return bool(construction_model_path(catalogs["model"], rid))

    check_production(catalogs, local, lambda message: verify(False, message))
    check_construction_models({CC, BARRACKS, ENGINEERING, TECH_LAB}, catalogs["actor"], catalogs["model"],
                              lambda message: verify(False, message))
    for problem in check_infection_paths(local, external, resolves_model, True):
        verify(False, problem)
    check_spore_bolt(files, "", local, external, resolves_model, verify, True, True)


def check_spore_bolt(files, prefix, local, external, resolves_model, require, air_targeting, splash):
    from build_v0202 import (ATTACK_ICON, BOLT, BURROWED, EFFECTS, ENERGY_REGEN, HERO,
                            IMPACT_MODEL, LAUNCH_MODEL, MARK, MISSILE, MISSILE_ACTOR,
                            TEXT, WEAPON_ICON)

    def has(kind, rid, *paths):
        node = local[kind].get(rid)
        return node is not None and all(node.find(path) is not None for path in paths)

    for rid in (HERO, BURROWED):
        require(has("unit", rid, f'EnergyRegenRate[@value="{ENERGY_REGEN}"]'), f"{rid} 에너지 재생")
    require(has("unit", HERO, 'AbilArray[@Link="attack"]', f'WeaponArray[@Link="{BOLT}"]',
                f'CardLayouts/LayoutButtons[@Face="{BOLT}"][@AbilCmd="attack,Execute"][@Row="0"][@Column="4"]')
            and all(unit.find(f'WeaponArray[@Link="{BOLT}"]') is None
                    for rid, unit in local["unit"].items() if rid != HERO)
            and not has("unit", BURROWED, 'AbilArray[@Link="attack"]'), "지상형 전용 포자 탄과 공격 명령")
    target_filters = "Ground,Visible;Missile,Stasis,Dead,Hidden,Invulnerable"
    target_validator = BOLT + "GroundTarget"
    upgrade_amount = "1"
    if air_targeting:
        from build_v0203 import DURATION, IMPACT_ATTACH, SPAWN_SUFFIXES, TARGET_FILTERS, TEXT, TIMED_LIFE

        target_filters = TARGET_FILTERS
        target_validator = BOLT + "Target"
        life = local["behavior"].get(TIMED_LIFE)
        require(splash or (life is not None and life.get("parent") == "InfestedTerranTimedLife"
                and has("behavior", TIMED_LIFE, f'Duration[@value="{DURATION}"]',
                        'DurationRandomMax[@value="0"]')
                and any(parent.find('DisplayDuration[@index="Self"][@value="1"]') is not None
                        and parent.find('ExpireEffect[@value="TimedLifeFate"]') is not None
                        for parent in external["behavior"].get("InfestedTerranTimedLife", ()))),
                "포자 생성 해병 90초·타이머 바·시간 만료")
        require(has("effect", "IH_SporeSpawnMarine", 'SpawnEffect[@value="IH_SporeSpawnMarineLife"]')
                and has("effect", "IH_SporeSpawnMarineLife", f'Behavior[@value="{TIMED_LIFE}"]')
                and all(unit.find(f'BehaviorArray[@Link="{TIMED_LIFE}"]') is None
                        for unit in local["unit"].values()), "포자 생성 경로에만 시간 제한")
        for suffix in SPAWN_SUFFIXES:
            require(has("effect", "IH_SporeSpawn" + suffix,
                        'WhichLocation[@Effect="IH_ApplySporeMark"][@Value="TargetPoint"]',
                        'CreateFlags[@index="Placement"][@value="1"]',
                        'CreateFlags[@index="PlacementIgnoreCliffTest"][@value="1"]'),
                    f"포자 사망 지점과 인근 지상 배치 {suffix}")
        require(has("actor", BOLT + "Attack", f'ImpactAttachQuery[@Methods="{IMPACT_ATTACH}"]'),
                "포자 탄 공중 피격 부착점")

    if splash:
        from build_v0204 import (BOLT_VALIDATORS, EFFECTS as SPLASH_EFFECTS, IMPACT_MODEL,
                                IMPACT_PATH, IMPACT_SCALE, IMPACT_SOURCE_MODEL, LIFE,
                                TARGET_FILTERS, TEMP, TEXT, UPGRADE)

        target_filters = TARGET_FILTERS
        upgrade_amount = UPGRADE
        check_spore_marine_life(local, external, require, LIFE, TIMED_LIFE)
        for expected in ET.fromstring(f"<Catalog>{BOLT_VALIDATORS}</Catalog>"):
            actual = local["validator"].get(expected.get("id"))
            require(actual is not None and record_shape(actual) == record_shape(expected),
                    f"포자 탄 임시 표식 검증기 {expected.get('id')}")
        require(has("behavior", TEMP, 'MaxStackCount[@value="1"]', 'Duration[@value="0.0625"]'),
                "포자 탄 임시 표식 정리")
        blast = local["model"].get(IMPACT_MODEL)
        require(blast is not None and blast.get("parent") == IMPACT_SOURCE_MODEL
                and has("model", IMPACT_MODEL, f'ScaleMin[@value="{IMPACT_SCALE}"]',
                        f'ScaleMax[@value="{IMPACT_SCALE}"]')
                and any(node.find(f'Model[@value="{IMPACT_PATH}"]') is not None
                        for node in external["model"].get(IMPACT_SOURCE_MODEL, ())),
                "포자 탄 범위 폭발 원작 모델 경로")
        launch = next(iter(ET.fromstring(f"<Catalog>{EFFECTS}</Catalog>")))
        EFFECTS = ET.tostring(launch, encoding="unicode") + SPLASH_EFFECTS

    require(has("weapon", BOLT, f'Icon[@value="{WEAPON_ICON}"]', f'TargetFilters[@value="{target_filters}"]',
                f'DisplayEffect[@value="{BOLT}Damage"]', f'Effect[@value="{BOLT}Launch"]',
                'Range[@value="6"]', 'Period[@value="1.5"]')
            and has("validator", target_validator, f'Filters[@value="{target_filters}"]')
            and has("button", BOLT, f'Icon[@value="{ATTACK_ICON}"]'), "포자 탄 수치·대상 필터·아이콘")
    for expected in ET.fromstring(f"<Catalog>{EFFECTS}</Catalog>"):
        rid = expected.get("id")
        if air_targeting and rid == BOLT + "Launch":
            expected.find("ValidatorArray").set("value", target_validator)
            ET.SubElement(expected, "ImpactLocation", Value="TargetUnit")
        actual = local["effect"].get(rid)
        require(actual is not None and record_shape(actual) == record_shape(expected),
                f"포자 탄 피해·표식·생성 확률 효과 {rid}")
    search = local["effect"].get("IH_SporeSearch")
    filters = search.find("SearchFilters") if search is not None else None
    require(filters is not None
            and has("validator", BOLT + "Infectable", f'Filters[@value="{filters.get("value")}"]')
            and (splash or has("validator", BOLT + "HasMark", f'Behavior[@value="{MARK}"]',
                               'Compare[@value="GT"]', 'Value[@value="0"]'))
            and has("effect", "IH_ApplySporeMark", f'Behavior[@value="{MARK}"]')
            and has("behavior", MARK, 'MaxStackCount[@value="1"]',
                    'Modification/DeathResponse[@Effect="IH_SporeDeath"]'),
            "포자 탄 감염 대상·공유 사망 처리·표식 중복 방지")
    action = local["actor"].get(BOLT + "Attack")
    require(action is not None and action.get("effectLaunch") == BOLT + "Launch"
            and action.get("effectImpact") == BOLT + "Impact"
            and has("actor", BOLT + "Attack", f'Missile[@value="{MISSILE_ACTOR}"]',
                    f'LaunchAssets[@Model="{LAUNCH_MODEL}"]', f'ImpactMap[@Model="{IMPACT_MODEL}"]')
            and any(node.get("unitName") == MISSILE for node in external["actor"].get(MISSILE_ACTOR, ()))
            and MISSILE in external["unit"]
            and all(resolves_model(model) for model in (MISSILE, LAUNCH_MODEL, IMPACT_MODEL)),
            "포자 탄 투사체·발사·피격 모델 경로")
    for level in (1, 2, 3):
        upgrade = local["upgrade"].get(f"ZergMissileWeaponsLevel{level}", ET.Element("CUpgrade"))
        require([step.get("Value") for step in upgrade.findall(
                    f'EffectArray[@Reference="Effect,{BOLT}Damage,Amount"]')] == [upgrade_amount]
                and upgrade.find(f'EffectArray[@Reference="Weapon,{BOLT},Level"][@Value="1"]') is not None,
                f"저그 미사일 공격 {level}단계 연동")
    for lang in ("kokr", *LOCALES):
        root = f"{prefix}{lang}.sc2data/localizeddata/"
        entries = lines(files.get(root + "gamestrings.txt", b""))
        hotkeys = lines(files.get(root + "gamehotkeys.txt", b""))
        require(all(entries.get(key) == (f"{ko} /// {en}" if lang == "kokr" else en)
                    for key, (ko, en) in TEXT.items()) and hotkeys.get(f"Button/Hotkey/{BOLT}") == "A",
                f"{lang} 포자 탄 이름·툴팁·공격 단축키")



def check_spore_marine_life(local, external, require, life_xml, life_id):
    marine = "InfestedTerranCampaign"
    spawn_id = "IH_SporeSpawnMarine"
    apply_id = spawn_id + "Life"
    effect = local["effect"]
    spawn = effect.get(spawn_id, ET.Element("Missing"))
    apply_life = effect.get(apply_id)
    life = local["behavior"].get(life_id)
    require(life is not None and record_shape(life) == record_shape(ET.fromstring(life_xml)),
            "포자 생성 해병 독립 타이머 90초 하나")
    require(spawn.tag == "CEffectCreateUnit"
            and [unit.get("value") for unit in spawn.findall("SpawnUnit")] == [marine]
            and [link.get("value") for link in spawn.findall("SpawnEffect")] == [apply_id]
            and not spawn.get("parent")
            and apply_life is not None and record_shape(apply_life) == record_shape(ET.fromstring(
                f'<CEffectApplyBehavior id="{apply_id}"><Behavior value="{life_id}"/>'
                '<WhichUnit Value="Target"/></CEffectApplyBehavior>')),
            "포자 생성 해병에 원작 30초 없이 단일 행동 적용")
    # Inspect both ground and burrowed unit layers. Neither may carry a timer
    # before the creation effect runs, since paid training uses the same unit.
    for rid in (marine, marine + "Burrowed"):
        pending = [rid]
        visited = set()
        while pending:
            unit_id = pending.pop()
            if unit_id in visited:
                continue
            visited.add(unit_id)
            layers = [*external["unit"].get(unit_id, ())]
            if unit_id in local["unit"]:
                layers.append(local["unit"][unit_id])
            for layer in layers:
                if parent := layer.get("parent"):
                    pending.append(parent)
                for link in layer.findall("BehaviorArray"):
                    if link.get("removed") == "1":
                        continue
                    behavior = link.get("Link")
                    seen = set()
                    while behavior and behavior not in seen:
                        seen.add(behavior)
                        buffs = [*external["behavior"].get(behavior, ())]
                        if behavior in local["behavior"]:
                            buffs.append(local["behavior"][behavior])
                        require(all(buff.find('ExpireEffect[@value="TimedLifeFate"]') is None
                                    and buff.find('DisplayDuration[@value="1"]') is None for buff in buffs),
                                f"유료·포자 해병에 추가 시간 제한 {rid}/{behavior}")
                        behavior = next((buff.get("parent") for buff in reversed(buffs)
                                         if buff.get("parent")), None)
    require(all(local["abil"].get(ability, ET.Element("Missing")).find(
                    f'InfoArray[@index="{slot}"]/Unit[@value="{marine}"]') is not None
                for ability, slot in (("IH_InfestedBarracksTrain", "Train2"),
                                      ("IH_InfestedFactoryTrain", "Train1"))),
            "병영·군수공장 유료 해병 생산")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    parser.add_argument("--base", type=Path, default=Path("build/infested_heart/InfestedHeart_HotS_CCM_0.1.20.zip"))
    parser.add_argument("--reference", type=Path, required=True, help="SC2Mapster/SC2GameData 루트")
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    try:
        failures, notes = check(args.zip, args.base, args.reference, args.audit)
    except (OSError, ValueError, KeyError, ET.ParseError, BadZipFile, AssertionError) as error:
        print(f"검사 중단. {error}")
        return 2
    for item in failures:
        print(f"실패 {item}")
    for item in notes:
        print(f"참고 {item}")
    print(f"실패 {len(failures)}건")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
