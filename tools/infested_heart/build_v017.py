#!/usr/bin/env python3
"""감염된 심장 0.1.7 — 감염된 건설로봇을 스투코프 협동전 외형으로 (초록 덧칠 제거).

사용자 지적 (2026-12-13): "왜 감염된 SCV가 초록색 색깔 덮힌 걸로 나오냐"
  0.1.4가 원작 SCV에 초록 색조(SetTintColor)만 입혔다. 이전 시도에서도 사용자가 거부한 방식이다
  (옛 0.1.43 녹색 SCV → 0.1.44 스투코프 외형 복귀). 다시 쓰지 않는다.

바꾼 것
  - 맵 의존성에 StarCoop(협동전) 추가. 스투코프 감염된 건설로봇 모델 SCV_Stukov_Coop·초상화·아이콘이 이 묶음에만 있고,
    모델 파일은 드라이브에도 없어 맵 안에 넣을 수 없다 (옛 0.1.42: 의존성 없이 정보만 옮기면 보라색 SCV).
  - 이 맵의 건설로봇(SCV) 액터: 초록 덧칠 제거, 모델·초상화·사망 모델·아이콘·와이어프레임을 스투코프 SISCV와 같게.
    유닛 데이터는 원작 SCV 그대로 (채취·병영 건설 동작 유지).
  - 메뉴바: StarCoop 레이아웃이 화면 위 메뉴 버튼을 가린다 (옛 0.1.44에서 확인, F10은 작동).
    옛 0.1.45 방식대로 UIContainer/FullscreenUpperContainer 의 MutatorSelectionState 를 Inactive 로 돌린다.
    연출이 UI를 다시 켤 때마다 되돌아갈 수 있어 1초마다(실시간) 다시 건다.

사용: python3 tools/infested_heart/build_v017.py <0.1.6 zip> <출력 zip>
"""
import os, re, shutil, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_v011 as v011

OLD, NEW = '0.1.6', '0.1.7'
MAP = v011.MAP
STARCOOP_DEP = '<Value>file:Mods/StarCoop/StarCoop.SC2Mod</Value>'

SCV_ACTOR = '''    <CActorUnit id="SCV">
        <Model value="SCV_Stukov_Coop"/>
        <PortraitModel value="InfestedGenericUnit_Portrait_Stukov"/>
        <DeathArray index="Normal" ModelLink="SCV_Stukov_Coop_Death" SoundLink="SCV_Explode"/>
        <UnitIcon value="Assets\\Textures\\btn-unit-zerg-infestedscv.dds"/>
        <HeroIcon value="Assets\\Textures\\btn-unit-zerg-infestedscv.dds"/>
        <GroupIcon>
            <Image value="Assets\\Textures\\Wireframe-zerg-stukov-infestedscv.dds"/>
        </GroupIcon>
        <Wireframe>
            <Image value="Assets\\Textures\\Wireframe-zerg-stukov-infestedscv.dds"/>
        </Wireframe>
    </CActorUnit>
'''

SCRIPT = '''//-- StarCoop 의존성이 가리는 메뉴바 복구 (0.1.7, 옛 0.1.45 방식)
int gv_IH_menuContainer = c_invalidDialogControlId;
trigger gt_IH_MenuBar;

bool gt_IH_MenuBar_Func (bool testConds, bool runActions) {
    if (!runActions) {
        return true;
    }
    if (gv_IH_menuContainer == c_invalidDialogControlId) {
        gv_IH_menuContainer = DialogControlHookupStandard(c_triggerControlTypePanel, "UIContainer/FullscreenUpperContainer");
    }
    if (gv_IH_menuContainer != c_invalidDialogControlId) {
        DialogControlSetAnimationState(gv_IH_menuContainer, PlayerGroupAll(), "MutatorSelectionState", "Inactive");
    }
    return true;
}

'''


def once(text, old, new):
    assert text.count(old) == 1, (old[:80], text.count(old))
    return text.replace(old, new)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = sys.argv[1], sys.argv[2]
    stage = tempfile.mkdtemp()
    with zipfile.ZipFile(src) as z:
        z.extractall(stage)
    meta = os.path.join(stage, 'metadata.txt')
    m = once(open(meta, encoding='utf-8').read(), f'version={OLD}\n', f'version={NEW}\n')
    with open(meta, 'w', encoding='utf-8', newline='\n') as f:
        f.write(m)
    mapdir = os.path.join(stage, MAP)
    # 의존성
    p = os.path.join(mapdir, 'documentinfo')
    d = open(p, encoding='utf-8').read()
    d = once(d, '    <Dependencies>\n', '    <Dependencies>\n        ' + STARCOOP_DEP + '\n')
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(d)
    # SCV 액터: 0.1.4의 초록 덧칠 블록을 스투코프 외형으로 바꾼다
    p = os.path.join(mapdir, 'base.sc2data', 'gamedata', 'actordata.xml')
    t = open(p, encoding='utf-8').read()
    t, n = re.subn(r'    <CActorUnit id="SCV">\s*<On Terms="ActorCreation" Send="SetTintColor [^"]*"\s*/>\s*</CActorUnit>\n', lambda _m: SCV_ACTOR, t)
    assert n == 1
    assert 'SetTintColor 130,255,110' not in t
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)
    # 메뉴바 복구 스크립트
    p = os.path.join(mapdir, 'mapscript.galaxy')
    s = open(p, encoding='utf-8').read()
    s = once(s, 'bool gt_IH_Init_Func (bool testConds, bool runActions) {', SCRIPT + 'bool gt_IH_Init_Func (bool testConds, bool runActions) {')
    s = once(s, '    TriggerAddEventMapInit(gt_IH_Init);\n',
             '    TriggerAddEventMapInit(gt_IH_Init);\n'
             '    gt_IH_MenuBar = TriggerCreate("gt_IH_MenuBar_Func");\n'
             '    TriggerAddEventTimePeriodic(gt_IH_MenuBar, 1.0, c_timeReal);\n')
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(meta, 'metadata.txt')
        for base, _, files in os.walk(mapdir):
            for fn in sorted(files):
                q = os.path.join(base, fn)
                z.write(q, os.path.relpath(q, stage))
    shutil.rmtree(stage)
    print(out)


if __name__ == '__main__':
    main()
