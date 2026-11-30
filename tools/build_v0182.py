#!/usr/bin/env python3
"""0.18.1 -> 0.18.2 (TZeratul02·TZeratul03): 매복자 차원 소환 오류 구, 차원 관문 외형, 제라툴 3번 시작 거신 -> 정수의 화신
(사용자 2026-11-30 "차원 소환할때 오류구 나는 친구들이 있음 추적자 같은애들", "차원관문좀 스킨 씌워죠 기본으로 바뀜",
"거신은 그거 없나" -> 선택 "정수의 화신").
- 오류 구: 젤나가 매복자(ZeratulStalker) 액터에 BuildModel이 없어 기본값(##unitName## = 없는 모델 ZeratulStalker)으로 차원 소환 모델을
  찾았다 -> 원작 추적자 차원 소환 모델 StalkerWarpIn (두 맵).
- 차원 관문: 관문만 협동전 제라툴 외형이고 WarpGate 액터는 원작 그대로였다. 또 관문이 차원 관문으로 바뀌어도 숨김 표식 RM17_Skin이 남아 있어
  On 이벤트가 다시 안 와 외형이 안 바뀐다 -> WarpGate도 Gateway_Zeratul_COOP로 바꾸고, 1초 주기 처리에서 관문/차원 관문 형태가 바뀐 걸
  보면(사용자 값 6번 칸) 표식을 뗐다 다시 붙여 외형을 다시 씌운다 (두 맵).
- 제라툴 3번 시작 거신 2기(오브젝트 154·455, 중반 연출에서 물속을 걸어 나옴): 협동전 제라툴 정수의 화신(ZeratulXelNagaConstruct, 거신 이동 방식)으로
  같은 ID 그대로 바꾼다(원작 연출 유지). tools/port_units.py로 이식, 협동전 소환 장치(지속시간·차원 소환 행동·되돌리기·레벨 잠금 버튼·
  행동 컨트롤러)와 부활 깃발(PreventDestroy)은 뺀다. 진화 오라(주변 아군 공속 x1.25·받는 피해 -10%)는 협동전 원본 그대로.
  로봇공학 시설에서 만드는 거신은 원작 그대로(정수의 화신은 영웅급이라 생산하지 않음). 한국어 이름 '정수의 화신'은 블리자드 제라툴 미리보기(코덱스 확인),
  '진화 오라'는 공식 번역 미확인.
Usage: build_v0182.py <0.18.1 zip> <out>"""
import shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
OLD, NEW = b'version=0.18.1', b'version=0.18.2'
MAPS = ['TZeratul02.SC2Map/', 'TZeratul03.SC2Map/']
GD = 'base.sc2data/gamedata/'
DROP = '^ZeratulXelNagaConstructDevolve$|^ZeratulXelNagaConstructDevolveSearch$|^ZeratulXelNagaConstructDevolveLocked$|ZeratulEntropicBlast|ZeratulXelNagaConstructTimedLife|ZeratulXelNagaConstruct_WarpIn|AllUnitBehaviorController|ZeratulLevel|HaveZeratulTalent'
WARPGATE = '''    <CActorUnit id="WarpGate">
        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap Gateway_Zeratul_COOP" />
        <On Terms="ActorCreation; ValidateUnit RM18_HasSkin" Send="ModelSwap Gateway_Zeratul_COOP" />
        <On Terms="AbilMorph.*.Finish; ValidateUnit RM18_HasSkin" Send="ModelSwap Gateway_Zeratul_COOP" />
    </CActorUnit>
'''
GATE_EXTRA = '''        <On Terms="ActorCreation; ValidateUnit RM18_HasSkin" Send="ModelSwap Gateway_Zeratul_COOP" />
        <On Terms="AbilMorph.*.Finish; ValidateUnit RM18_HasSkin" Send="ModelSwap Gateway_Zeratul_COOP" />
'''
VALIDATOR = '''    <CValidatorUnitCompareBehaviorCount id="RM18_HasSkin">
        <Compare value="GT" />
        <Behavior value="RM17_Skin" />
    </CValidatorUnitCompareBehaviorCount>
'''
TICK_OLD = '''        if ((ty == "Nexus" ||'''
TICK_NEW = '''        if ((ty == "Gateway" || ty == "WarpGate") && UnitHasBehavior2(u, "RM17_Skin")) {
            // 0.18.2: gateway <-> warp gate morph keeps the marker, so re-add it to fire the skin swap again
            if ((ty == "WarpGate" && UnitGetCustomValue(u, 6) != 2.0) || (ty == "Gateway" && UnitGetCustomValue(u, 6) != 1.0)) {
                UnitBehaviorRemove(u, "RM17_Skin", 1);
                UnitBehaviorAdd(u, "RM17_Skin", u, 1);
                if (ty == "WarpGate") { UnitSetCustomValue(u, 6, 2.0); } else { UnitSetCustomValue(u, 6, 1.0); }
            }
        }
        if ((ty == "Nexus" || ty == "WarpGate" ||'''
KO_AVATAR = {
    'Unit/Name/ZeratulXelNagaConstruct': ('정수의 화신', 'Avatar of Essence'),
    'Button/Tooltip/ZeratulXelNagaConstructEssence': ('젤나가의 힘이 깃든 거대한 수호 구조물입니다. 지상과 공중을 함께 공격하고 절벽을 오르내립니다.',
                                                      'A massive Xel\'Naga construct. Attacks ground and air targets and can walk up and down cliffs.'),
    'Weapon/Name/ZeratulXelNagaConstructWeapon': ('정수 광선', 'Essence Beam'),
    'Button/Name/EvolutionAura': ('진화 오라', 'Evolution Aura'),
    'Button/Tooltip/EvolutionAura': ('주변 10 범위의 아군을 강화합니다. 공격 속도 +25%·받는 피해 -10%로 시작해 15초마다 한 단계씩 강해져 4단계에서 공격 속도 +100%·받는 피해 -40%가 됩니다. 범위를 벗어나면 15초마다 한 단계씩 약해집니다.',
                                     'Empowers nearby allies within 10. Starts at +25% attack speed and -10% damage taken, grows one stage every 15 s up to +100% attack speed and -40% damage taken at stage 4. Outside the aura it fades one stage every 15 s.'),
}
LOCS = ['dede', 'enus', 'eses', 'esmx', 'frfr', 'itit', 'plpl', 'ptbr', 'ruru', 'zhcn', 'zhtw']


def r1(t, a, b, n=1):
    if '\r\n' in t: a, b = a.replace('\n', '\r\n'), b.replace('\n', '\r\n')
    assert t.count(a) == n, (a[:70], t.count(a)); return t.replace(a, b)


def port_avatar(z, m):
    """Run port_units on an extracted copy of the map and return the changed gamedata files."""
    tmp = Path(tempfile.mkdtemp())
    try:
        for n in z.namelist():
            if n.startswith(m):
                p = tmp / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(z.read(n))
        d = tmp / m.rstrip('/')
        subprocess.run([sys.executable, str(HERE / 'port_units.py'), '--liberty-base', '--with-zeratul', '--skip-existing',
                        '--drop=' + DROP, str(d), 'ZeratulXelNagaConstruct'], check=True, capture_output=True)
        out = {}
        for p in (d / GD).glob('*.xml'):
            n = m + GD + p.name
            if p.read_bytes() != z.read(n): out[n] = p.read_bytes()
        return out
    finally:
        shutil.rmtree(tmp)


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        rd = lambda n: rep[n].decode('utf-8-sig') if n in rep else z.read(n).decode('utf-8-sig')
        # 정수의 화신 (TZeratul03)
        m3 = 'TZeratul03.SC2Map/'
        rep.update(port_avatar(z, m3))
        n = m3 + GD + 'unitdata.xml'; t = rd(n)
        a = t.index('<CUnit id="ZeratulXelNagaConstruct">'); b = t.index('</CUnit>', a)
        blk = t[a:b]
        for line in ('        <FlagArray index="PreventDestroy" value="1" />\n',
                     '        <LayoutButtons Face="ZeratulXelNagaConstructDevolveLocked" Type="Passive" Requirements="ZeratulLevel14" Row="2" Column="0" />\n',
                     '        <AbilArray Link="WarpableZeratul" />\n'):
            l2 = line.replace('\n', '\r\n') if '\r\n' in t else line
            assert blk.count(l2) == 1, line; blk = blk.replace(l2, '')
        rep[n] = (t[:a] + blk + t[b:]).encode('utf-8')
        # the Avatar actor's spell animation events point at an ability the Avatar does not have (Codex): drop them
        n = m3 + GD + 'actordata.xml'; t = rd(n)
        for line in ('        <On Terms="Abil.ZeratulEntropicBlast.SourcePrepStart" Send="AnimBracketStart Work Stand,Work,B,Start Stand,Work,B Stand,Work,B,End" />\n',
                     '        <On Terms="Abil.ZeratulEntropicBlast.SourceChannelStop" Send="AnimBracketStop Work" />\n'):
            t = r1(t, line, '')
        rep[n] = t.encode('utf-8')
        n = m3 + 'objects'; t = rd(n)
        for i in ('154', '455'):
            t = r1(t, f'<ObjectUnit Id="{i}" ', f'<ObjectUnit Id="{i}" ')
        import re
        t, k = re.subn(r'(<ObjectUnit Id="(?:154|455)"[^>]*UnitType=")Colossus(")', r'\1ZeratulXelNagaConstruct\2', t)
        assert k == 2, k
        rep[n] = t.encode('utf-8')
        n = m3 + 'mapscript.galaxy'; t = rd(n)
        # the colossus scene: no colossus tip / colossus 'ready' voice for the Avatar (Codex)
        t = r1(t, '    TriggerExecute(gt_TipColossusQ, true, false);\n', '')
        t = r1(t, '    SoundPlay(SoundLink("Colossus_Ready", 0), PlayerGroupAll(), 100.0, 0.0);\n', '')
        t = r1(t, 'libCamp_gf_AddUnitTypeToUnitHelpPanel("Colossus", false, gv_p01_USER);', 'libCamp_gf_AddUnitTypeToUnitHelpPanel("ZeratulXelNagaConstruct", false, gv_p01_USER);')
        rep[n] = t.encode('utf-8')
        for loc in ['kokr'] + LOCS:
            n = m3 + loc + '.sc2data/localizeddata/gamestrings.txt'; t = rd(n)
            keys = {l.split('=', 1)[0] for l in t.splitlines() if '=' in l}
            nl = '\r\n' if '\r\n' in t else '\n'
            if t and not t.endswith('\n'): t += nl
            t += ''.join(f'{k}={ko + " /// " + en if loc == "kokr" else en}{nl}' for k, (ko, en) in KO_AVATAR.items() if k not in keys)
            rep[n] = t.encode('utf-8')
        # 두 맵: 매복자 차원 소환 모델, 차원 관문 외형
        for m in MAPS:
            n = m + GD + 'actordata.xml'; t = rd(n)
            t = r1(t, '<CActorUnit id="ZeratulStalker" parent="GenericUnitBase" unitName="ZeratulStalker">\n',
                   '<CActorUnit id="ZeratulStalker" parent="GenericUnitBase" unitName="ZeratulStalker">\n        <BuildModel value="StalkerWarpIn" />\n')
            assert '<CActorUnit id="WarpGate"' not in t
            t = r1(t, '</Catalog>', WARPGATE + '</Catalog>')
            # Liberty destroys the old actor and creates a new one on morph: re-skin on creation/morph end too (Codex)
            t = r1(t, '        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap Gateway_Zeratul_COOP" />\n    </CActorUnit>\n    <CActorUnit id="CyberneticsCore">',
                   '        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap Gateway_Zeratul_COOP" />\n' + GATE_EXTRA + '    </CActorUnit>\n    <CActorUnit id="CyberneticsCore">')
            rep[n] = t.encode('utf-8')
            n = m + GD + 'validatordata.xml'; t = rd(n)
            assert 'id="RM18_HasSkin"' not in t
            t = r1(t, '</Catalog>', VALIDATOR + '</Catalog>')
            rep[n] = t.encode('utf-8')
            n = m + 'mapscript.galaxy'; t = rd(n)
            t = r1(t, TICK_OLD, TICK_NEW)
            rep[n] = t.encode('utf-8')
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as o:
            for i in z.infolist():
                o.writestr(i, rep.get(i.filename, z.read(i.filename)))
    with zipfile.ZipFile(out) as o: assert o.testzip() is None
    print('ok', out, sorted(k for k in rep if 'gamedata' in k))


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
