#!/usr/bin/env python3
"""0.17.8 -> 0.17.9 (TZeratul02): 풍부한 가스 복원·풍부한 융화소 이한리 외형, 재생 효과 아이콘, 연결체 시간 가속 (사용자 2026-11-29
"백인대장 목소리 잘나옴 시간가속 없음 … 광물 표시랑 가스는 왜 풍부하지 않지").
- 0.17.7 판단 정정: 자날 융화소(Assimilator)는 풍부한 가스 위에 지으면 AssimilatorRich로 지어진다(BuildOnAs). 0.17.6 문제는 그 AssimilatorRich가
  이한리 외형 대상이 아니었던 것 -> 본진 가스 2를 다시 RichVespeneGeyser로(매장량 x2 그대로), AssimilatorRich도 RM17_Skin + ModelSwap Assimilator_Ihanrii.
- 재생 받는 광물·융화소·연결체에 효과 아이콘 RM17_EternalShow '고갈되지 않는 자원 1단계'(다른 미션 RM6_EternalShow1과 같은 아이콘·설명).
- 연결체 시간 가속: 원본 맵이 Nexus 능력 목록에서 TimeWarp(시간 증폭)를 빼 두었다 -> 그 덮어쓰기를 지워 원작 TimeWarp 복원(에너지 25).
Usage: build_v0179.py <0.17.8 zip> <out>"""
import copy, sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.17.8', b'version=0.17.9'
G = 'TZeratul02.SC2Map/'
NEXUS = '''    <CUnit id="Nexus">
        <AbilArray index="1" Link="que5" />
        <AbilArray index="2" Link="NexusTrain" />
        <AbilArray index="3" Link="NexusTrainMothership" />
        <AbilArray index="4" Link="RallyNexus" />
        <AbilArray index="5" removed="1" />
    </CUnit>
'''
REPL = {
 'base.sc2data/gamedata/unitdata.xml': [(NEXUS, '')],
 'base.sc2data/gamedata/behaviordata.xml': [('</Catalog>', '''    <CBehaviorBuff id="RM17_EternalShow">
        <Alignment value="Positive" />
        <BehaviorFlags index="Permanent" value="1" />
        <InfoIcon value="Assets\\Textures\\btn-tips-richminerals.dds" />
    </CBehaviorBuff>
</Catalog>''')],
 'base.sc2data/gamedata/actordata.xml': [('</Catalog>', '''    <CActorUnit id="AssimilatorRich">
        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap Assimilator_Ihanrii" />
    </CActorUnit>
</Catalog>''')],
 'mapscript.galaxy': [
  ('|| ty == "Probe" ||', '|| ty == "Probe" || ty == "AssimilatorRich" ||'),
  ('''            cur = UnitGetPropertyInt(u, c_unitPropResources, c_unitPropCurrent);
            if (cur < 100) { cur = 100; }''', '''            if (!UnitHasBehavior2(u, "RM17_EternalShow")) { UnitBehaviorAdd(u, "RM17_EternalShow", u, 1); }
            cur = UnitGetPropertyInt(u, c_unitPropResources, c_unitPropCurrent);
            if (cur < 100) { cur = 100; }'''),
  ('''    for (i = UnitGroupCount(halls, c_unitCountAll); i > 0; i -= 1) {
        g = UnitGroup(null, c_playerAny,''', '''    for (i = UnitGroupCount(halls, c_unitCountAll); i > 0; i -= 1) {
        if (!UnitHasBehavior2(UnitGroupUnit(halls, i), "RM17_EternalShow")) { UnitBehaviorAdd(UnitGroupUnit(halls, i), "RM17_EternalShow", UnitGroupUnit(halls, i), 1); }
        g = UnitGroup(null, c_playerAny,''')],
}
KO = ('Behavior/Name/RM17_EternalShow=고갈되지 않는 자원 1단계 /// Inexhaustible Resources Level 1\n'
      'Behavior/Tooltip/RM17_EternalShow=연결체 근처 광물은 0.5초마다 2, 융화소 가스는 3씩 다시 찹니다 (광물 최대 10000, 가스 최대 50000). /// Minerals near the nexus regrow 2 and assimilator vespene 3 every 0.5 s (minerals up to 10000, vespene up to 50000).\n')


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        for f, pairs in REPL.items():
            t = z.read(G + f).decode('utf-8-sig')
            for a, b in pairs:
                if '\r\n' in t: a, b = a.replace('\n', '\r\n'), b.replace('\n', '\r\n')
                assert t.count(a) == 1, (f, a[:70], t.count(a)); t = t.replace(a, b)
            rep[G + f] = t.encode('utf-8')
        o = z.read(G + 'objects').decode('utf-8-sig')
        import re
        n = 0
        def geo(m):
            nonlocal n
            s = m.group(0); x, y = map(float, re.search(r'Position="([^,]+),([^,]+)', s).groups())
            if (x - 49.5) ** 2 + (y - 132.5) ** 2 >= 144: return s
            n += 1; return s.replace('UnitType="VespeneGeyser"', 'UnitType="RichVespeneGeyser"')
        o = re.sub(r'<ObjectUnit [^>]*UnitType="VespeneGeyser"[^>]*/>', geo, o); assert n == 2, n
        rep[G + 'objects'] = o.encode('utf-8')
        for i in z.infolist():
            nm = i.filename
            if nm.startswith(G) and nm.endswith('localizeddata/gamestrings.txt'):
                t = z.read(nm).decode('utf-8-sig').rstrip('\n') + '\n'
                if nm.startswith(G + 'kokr'): add = KO
                else: add = ''.join(l.split('=', 1)[0] + '=' + l.split(' /// ', 1)[1] + '\n' for l in KO.splitlines())
                rep[nm] = (t + add).encode('utf-8')
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist(): w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__': build(*sys.argv[1:])
