#!/usr/bin/env python3
"""감염된 심장 0.3.4의 세 맵에 불결한 존재 부활 고치를 연결한다."""

import argparse
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_v0160 import BURROWED, HERO, replace_once, strings, strings_bytes, xml_bytes
from build_v0301 import DATA_PATH
from build_v0304 import LANGUAGES

COCOON = "IH_RevivalCocoon"
# This Swarm catalog ID points at the original Kerrigan egg under every loaded layer.
MODEL = "DehakaReviveCocoon"
LIFE = "200"
DURATION = "60.0"
LABELS = {
    f"Unit/Name/{COCOON}": ("불결한 존재 부활 고치", "The Unclean One's Revival Cocoon"),
    f"Behavior/Name/{COCOON}": ("부화 중", "Hatching"),
    f"Behavior/Tooltip/{COCOON}": (
        "불결한 존재가 부활합니다.", "The Unclean One is reviving.",
    ),
}
INSERT = "void InitGlobals () {\r\n"
LAB_RAT_DEATH = """bool IH_LabRatHeroDied(bool testConds, bool runActions) {
    if (runActions) {
        IH_BeginRevival(EventUnit());
    }
    return true;
}

"""
LAB_RAT_SPAWN = 'IH_Spawn("IH_DefiledOne", IH_PLAYER, Point(48.5, 77.5), IH_SPAWN_RADIUS, 180.0);'
LAB_RAT_START = '''IH_InitRevival(IH_Spawn("IH_DefiledOne", IH_PLAYER, Point(48.5, 77.5), IH_SPAWN_RADIUS, 180.0));
    if (IH_revivalHero != null) {
        TriggerAddEventUnitDied(TriggerCreate("IH_LabRatHeroDied"), UnitRefFromUnit(IH_revivalHero));
        libSwaC_gf_SetHeroPanelUnit(1, IH_revivalHero);
    }'''.replace("\n", "\r\n")
PROTECTION_END = '    UnitBehaviorRemovePlayer(gv_kerrigan, "HeroDeathPrevention", gv_pLAYER_01_USER, 1);\r\n'
SADDLE_DEATH = """    if (IH_saddleFinalCombat && !gv_inCinematic && IH_BeginRevival(gv_kerrigan)) {
        return true;
    }

""".replace("\n", "\r\n")
DEFEAT_TEST = "        if (!((gv_gameOver == false))) {\r\n"
DEFEAT_PENDING = "        if (IH_revivalPending) {\r\n            return false;\r\n        }\r\n\r\n"


def revival_block(mission):
    block = Path(__file__).with_name("revival.galaxy").read_text() + "\n"
    if mission == 1:
        block += LAB_RAT_DEATH
    elif mission == 2:
        block = "bool IH_saddleFinalCombat;\n" + block
    return block.replace("\n", "\r\n")


def patch_function(script, function, old, new):
    start = script.index(f"bool {function}_Func (")
    end = script.index("\r\n}\r\n", start)
    return script[:start] + replace_once(script[start:end], old, new) + script[end:]


def patch_script(script, mission):
    if mission == 1:
        start = "void IH_Start() {\r\n"
        script = replace_once(script, start, revival_block(mission) + start)
        script = replace_once(script, LAB_RAT_SPAWN, LAB_RAT_START)
        return patch_function(script, "gt_DefeatAllUnitsKilled", DEFEAT_TEST, DEFEAT_PENDING + DEFEAT_TEST)

    script = replace_once(script, INSERT, revival_block(mission) + INSERT)
    panel = "    libSwaC_gf_SetHeroPanelUnit(1, gv_kerrigan);\r\n"
    script = replace_once(script, panel, panel + "    IH_InitRevival(gv_kerrigan);\r\n")
    if mission == 2:
        script = replace_once(script, PROTECTION_END, PROTECTION_END + "    IH_saddleFinalCombat = true;\r\n")
        return patch_function(script, "gt_DefeatKerriganDead", "    TriggerEnable(TriggerGetCurrent(), false);",
                              SADDLE_DEATH + "    TriggerEnable(TriggerGetCurrent(), false);")

    script = replace_once(script, "libSwaC_gf_StartKerriganReviveCooldown();", "IH_BeginRevival(gv_kerrigan);")
    script = replace_once(script, "libSwaC_gf_ReviveHeroInstantly(libSwaC_ge_HeroUnit_Kerrigan, false);",
                          "IH_HatchRevival();")
    return patch_function(script, "gt_DefeatBaseDead", DEFEAT_TEST, DEFEAT_PENDING + DEFEAT_TEST)


def patch_data(files, prefix):
    def load(kind):
        path = prefix + DATA_PATH + kind + "data.xml"
        return path, ET.fromstring(files[path])

    path, units = load("unit")
    for rid in (HERO, BURROWED):
        hero = units.find(f'CUnit[@id="{rid}"]')
        assert hero is not None and hero.find("DeathTime") is None
        ET.SubElement(hero, "DeathTime", value="-1")
        ET.SubElement(hero, "FlagArray", index="PreventDestroy", value="1")
    egg = ET.SubElement(units, "CUnit", id=COCOON)
    for field, value in (("Race", "Zerg"), ("LifeStart", LIFE), ("LifeMax", LIFE),
                         ("Radius", "0.625"), ("SeparationRadius", "0.625"), ("Sight", "7")):
        ET.SubElement(egg, field, value=value)
    for flag in ("Invulnerable", "NoScore", "UseLineOfSight"):
        ET.SubElement(egg, "FlagArray", index=flag, value="1")
    ET.SubElement(egg, "Attributes", index="Heroic", value="1")
    ET.SubElement(egg, "PlaneArray", index="Ground", value="1")
    ET.SubElement(egg, "Collide", index="Ground", value="1")
    ET.SubElement(egg, "BehaviorArray", Link=COCOON)
    files[path] = xml_bytes(units)

    path, actors = load("actor")
    hero_actor = actors.find(f'CActorUnit[@id="{HERO}"]')
    for terms, action in (
        (f"UnitRevive.{BURROWED}", "Create"),
        (f"UnitRevive.{BURROWED}", "AnimBracketStart Burrow Burrow IGNORE Unburrow ClosingFull,OpeningPlayForever,Instant"),
    ):
        ET.SubElement(hero_actor, "On", Terms=terms, Send=action)
    egg = ET.SubElement(actors, "CActorUnit", id=COCOON, parent="GenericUnitBase", unitName=COCOON)
    ET.SubElement(egg, "Model", value=MODEL)
    ET.SubElement(egg, "PortraitModel", value="Zerus02ChrysalisPortrait")
    icon = r"Assets\Textures\Wireframe-Zerg-KerriganSwarmEgg.dds"
    ET.SubElement(egg, "UnitIcon", value=icon)
    ET.SubElement(egg, "HeroIcon", value=icon)
    ET.SubElement(egg, "DeathArray", index="Normal", ModelLink=MODEL + "Death", SoundLink="OverlordEgg_Explode")
    files[path] = xml_bytes(actors)

    path, behaviors = load("behavior")
    timer = ET.SubElement(behaviors, "CBehaviorBuff", id=COCOON)
    ET.SubElement(timer, "Duration", value=DURATION)
    ET.SubElement(timer, "DisplayDuration", index="Self", value="1")
    ET.SubElement(timer, "InfoIcon", value=icon)
    files[path] = xml_bytes(behaviors)


def main(src, out):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    metadata = strings(files["metadata.txt"])
    if (metadata.get("version"), metadata.get("campaign")) != ("0.3.4", "HotS"):
        raise ValueError("입력은 군심 0.3.4 ZIP이어야 함")
    metadata["version"] = "0.3.5"
    files["metadata.txt"] = strings_bytes(metadata)
    for mission in (1, 2, 3):
        prefix = f"zlab{mission:02}.SC2Map/"
        patch_data(files, prefix)
        for locale in LANGUAGES:
            path = prefix + f"{locale}.sc2data/localizeddata/gamestrings.txt"
            entries = strings(files[path])
            entries.update({key: f"{ko} /// {en}" if locale == "kokr" else en
                            for key, (ko, en) in LABELS.items()})
            files[path] = strings_bytes(entries)
        path = prefix + "mapscript.galaxy"
        files[path] = patch_script(files[path].decode("utf-8"), mission).encode("utf-8")
    with ZipFile(out, "w", ZIP_DEFLATED) as release:
        for name, data in files.items():
            release.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    main(args.src, args.out)
