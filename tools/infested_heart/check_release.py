#!/usr/bin/env python3
"""감염된 심장 배포 전 검사 (CLAUDE.md 8장). 실패가 하나라도 있으면 배포하지 않는다.

사용: python3 tools/infested_heart/check_release.py <InfestedHeart_HotS_CCM.zip> [게임 데이터 미러 폴더] [원본 zlab01 폴더]
원본 폴더를 주면 IH_ 레코드뿐 아니라 원본에 없던 레코드(다른 층에서 옮겨 온 기생 폭탄 등)도 참조를 검사한다.
미러 폴더: SC2Mapster/SC2GameData 체크아웃 (mods/, campaigns/ 가 있는 곳). 주면 새 IH_ 레코드가 가리키는 ID가
맵 또는 맵이 불러오는 층(core, liberty 모드·캠페인, swarm 모드·캠페인, swarmstory)에 정의되어 있는지 확인한다.

검사 항목
  1. 파일 이름, metadata 0.x 버전, campaign=HotS
  2. 맵 XML 구조
  3. 3-1 번역: kokr 표시 문자열이 '한국어 /// English' (빈 값 제외), 11개 언어 폴더
  4. 업적 끄기 AchievementsDisable
  5. 스크립트: IH 함수가 선언 전에 불리지 않는지
  6. (미러를 줄 때) IH_ 레코드의 참조 ID 정의 여부, 영웅 액터 부모가 실제 유닛 액터가 아닌지
  7. 사령관 레벨 ID(<사령관>LevelNN)가 없는지
  8. 감염된 건설로봇(SCV 액터)에 색 덧칠(SetTintColor)이 없고 스투코프 모델(SCV_Stukov_Coop)인지 (사용자 2026-12-13)
맵 documentinfo에 StarCoop 의존성이 있으면 협동전 층도 정의 확인에 넣는다.
Codex가 항목을 늘린다 (docs/infested_heart/WORKSPLIT_2026-12-13.md).
"""
import os, re, sys, zipfile
import xml.etree.ElementTree as ET

ZIP_NAME = 'InfestedHeart_HotS_CCM.zip'
MAPS = ['zlab01.SC2Map']
LOCALES = ['enus', 'dede', 'eses', 'esmx', 'frfr', 'itit', 'plpl', 'ptbr', 'ruru', 'zhcn', 'zhtw']
# 실험실 쥐(SwarmStory 의존성)가 실제로 불러오는 층. 자날 캠페인은 불러오지 않는다 (옛 0.1.28·이번 0.1.7 오류 구 원인).
LAYERS = ['mods/core.sc2mod', 'mods/liberty.sc2mod', 'mods/swarm.sc2mod',
          'campaigns/swarm.sc2campaign', 'campaigns/swarmstory.sc2campaign']
# documentinfo 의존성에 있을 때만 더하는 층
DEP_LAYERS = {'Liberty.SC2Campaign': ['campaigns/liberty.sc2campaign'],
              'StarCoop': ['mods/void.sc2mod', 'mods/voidmulti.sc2mod', 'mods/starcoop/starcoop.sc2mod']}
HANGUL = re.compile('[가-힣]')
# 필드 → 카탈로그 (참조 검사용)
FIELD_CAT = {
    'Effect': 'Effect', 'EffectArray': 'Effect', 'PeriodicEffect': 'Effect', 'CursorEffect': 'Effect',
    'Behavior': 'Behavior', 'DefaultButtonFace': 'Button', 'Face': 'Button',
    'Model': 'Model', 'PortraitModel': 'Model', 'ModelLink': 'Model',
    'SoundLink': 'Sound', 'Sound': 'Sound', 'SoundArray': 'Sound', 'GroupSoundArray': 'Sound',
    'AbilArray': 'Abil', 'AbilLink': 'Abil',
    'ImpactEffect': 'Effect', 'LaunchEffect': 'Effect', 'FinalEffect': 'Effect', 'ExpireEffect': 'Effect',
    'InitialEffect': 'Effect', 'RefreshEffect': 'Effect', 'PeriodicEffectArray': 'Effect', 'CaseDefault': 'Effect',
    'SpawnEffect': 'Effect', 'DisplayEffect': 'Effect',
    'ValidatorArray': 'Validator', 'CombineArray': 'Validator', 'Validator': 'Validator',
    'AmmoUnit': 'Unit', 'SpawnUnit': 'Unit', 'Movers': 'Mover', 'WeaponArray': 'Weapon',
}
CAT_FILE = {'Effect': 'effectdata', 'Behavior': 'behaviordata', 'Button': 'buttondata', 'Model': 'modeldata',
            'Sound': 'sounddata', 'Abil': 'abildata', 'Unit': 'unitdata', 'Actor': 'actordata',
            'Validator': 'validatordata', 'Mover': 'moverdata', 'Weapon': 'weapondata'}

fails = []


def fail(msg):
    fails.append(msg)
    print('실패:', msg)


def ids_in(xml_text):
    return set(re.findall(r'<C\w+ [^>]*?\bid="([^"]+)"', xml_text))


def layer_ids(mirror, extra=()):
    out = {c: set() for c in CAT_FILE}
    for L in list(LAYERS) + list(extra):
        d = os.path.join(mirror, L, 'base.sc2data', 'GameData')
        if not os.path.isdir(d):
            continue
        for fn in os.listdir(d):
            for c, base in CAT_FILE.items():
                if fn.lower() == base + '.xml':
                    out[c] |= ids_in(open(os.path.join(d, fn), encoding='utf-8', errors='replace').read())
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    mirror = sys.argv[2] if len(sys.argv) > 2 else None
    orig = sys.argv[3] if len(sys.argv) > 3 else None
    orig_ids = set()
    if orig:
        od = os.path.join(orig, 'base.sc2data', 'gamedata')
        for fn in os.listdir(od):
            if fn.endswith('.xml'):
                orig_ids |= ids_in(open(os.path.join(od, fn), encoding='utf-8', errors='replace').read())
    if os.path.basename(path) != ZIP_NAME:
        fail(f'파일 이름 {os.path.basename(path)} != {ZIP_NAME}')
    z = zipfile.ZipFile(path)
    names = set(z.namelist())
    meta = dict(l.split('=', 1) for l in z.read('metadata.txt').decode('utf-8').splitlines() if '=' in l)
    if not re.fullmatch(r'0\.\d+\.\d+', meta.get('version', '')):
        fail(f'버전 {meta.get("version")} (0.x만)')
    if meta.get('campaign') != 'HotS':
        fail('campaign 값이 HotS가 아님')
    for m in MAPS:
        docinfo = z.read(f'{m}/documentinfo').decode('utf-8', 'replace')
        extra = [L for key, ls in DEP_LAYERS.items() if key in docinfo for L in ls]
        base_ids = layer_ids(mirror, extra) if mirror else None
        gd = f'{m}/base.sc2data/gamedata/'
        cats = {}
        for n in names:
            if n.startswith(gd) and n.endswith('.xml'):
                t = z.read(n).decode('utf-8')
                try:
                    ET.fromstring(t)
                except ET.ParseError as e:
                    fail(f'{n} XML: {e}')
                cats[os.path.basename(n)[:-4]] = t
        alltext = '\n'.join(cats.values())
        for scv in re.findall(r'<CActorUnit id="SCV"[^>]*>.*?</CActorUnit>', cats.get('actordata', ''), re.S):
            if 'SetTintColor' in scv:
                fail(f'{m}: 감염된 건설로봇(SCV)에 색 덧칠 — 스투코프 외형을 써야 함')
            if '<Model value="SCV_Stukov_Coop"' not in scv:
                fail(f'{m}: 감염된 건설로봇(SCV) 모델이 SCV_Stukov_Coop 아님')
            if 'StarCoop' not in docinfo:
                fail(f'{m}: SCV_Stukov_Coop 을 쓰는데 StarCoop 의존성 없음')
        if re.search(r'\b[A-Z][a-z]+Level\d\d\b', alltext):
            fail(f'{m}: 사령관 레벨 ID ' + ', '.join(sorted(set(re.findall(r'\b[A-Z][a-z]+Level\d\d\b', alltext)))[:5]))
        # 번역
        kok = f'{m}/kokr.sc2data/localizeddata/gamestrings.txt'
        for l in z.read(kok).decode('utf-8-sig').splitlines():
            if '=' not in l:
                continue
            k, v = l.split('=', 1)
            if not re.sub(r'<[^>]*>', '', v).replace('///', '').strip():
                continue  # 빈 값·태그만 있는 값 (예: <sp/> /// <sp/>)
            if '///' not in v:
                fail(f'{m} kokr 영어 없음: {k}')
            elif not HANGUL.search(v.split('///')[0]) and not k.startswith(('Param/', 'Hotkey/')):
                fail(f'{m} kokr 한국어 없음: {k}')
        for loc in LOCALES:
            if f'{m}/{loc}.sc2data/localizeddata/gamestrings.txt' not in names:
                fail(f'{m}: {loc} gamestrings 없음')
        # 스크립트
        s = z.read(f'{m}/mapscript.galaxy').decode('utf-8')
        if 'AchievementsDisable(' not in s:
            fail(f'{m}: AchievementsDisable 없음')
        for fn in set(re.findall(r'\b(g[ft]_IH_\w+)\s*\(', s)):
            decl = re.search(r'^(?:void|bool|int|unit|string|fixed|point)\s+' + fn + r'\s*\(', s, re.M)
            first = re.search(r'\b' + fn + r'\s*\(', s)
            if not decl:
                fail(f'{m}: {fn} 선언 없음')
            elif first.start() < decl.start():
                fail(f'{m}: {fn} 선언 전에 사용')
        # 참조 검사 (IH_ 레코드)
        if base_ids is not None:
            have = {c: base_ids[c] | ids_in(cats.get(CAT_FILE[c], '')) for c in CAT_FILE}
            for cat_name, t in cats.items():
                cat_of = next((c for c, f in CAT_FILE.items() if f == cat_name), None)
                for rec in re.finditer(r'<(C\w+) [^>]*?\bid="([^"]+)"[^>]*?(?:/>|>.*?</\1>)', t, re.S):
                    rid = rec.group(2)
                    new_rec = rid.startswith('IH_') or (orig and rid not in orig_ids and
                                                        (cat_of is None or rid not in base_ids.get(cat_of, ())))
                    if not new_rec:
                        continue
                    body = rec.group(0)
                    for field, cat in FIELD_CAT.items():
                        for v in re.findall(r'<' + field + r'\b[^>]*?(?:value|Link)="([^"]*)"', body):
                            if v and v not in have[cat]:
                                fail(f'{m}: {rec.group(2)}.{field} → 정의 없는 {cat} {v}')
                        for v in re.findall(r'\b' + field + r'="([^"]+)"', body):
                            if field in ('ModelLink', 'SoundLink', 'Effect', 'Face', 'Validator') and v not in have[cat]:
                                fail(f'{m}: {rec.group(2)}.{field} → 정의 없는 {cat} {v}')
                    for v in re.findall(r'AbilCmd="([^,"]+),', body):
                        if v not in have['Abil']:
                            fail(f'{m}: {rec.group(2)} 버튼 → 정의 없는 능력 {v}')
                    p = re.search(r'\bparent="([^"]+)"', body.split('>', 1)[0])
                    if p:
                        cat = {'CActor': 'Actor', 'CAbil': 'Abil', 'CButton': 'Button', 'CEffect': 'Effect',
                               'CBehavior': 'Behavior', 'CUnit': 'Unit'}
                        c = next((v for k, v in cat.items() if rec.group(1).startswith(k)), None)
                        if c and p.group(1) not in have[c]:
                            fail(f'{m}: {rec.group(2)} 부모 {p.group(1)} 정의 없음')
                        if c == 'Actor' and rec.group(1) == 'CActorUnit' and p.group(1) in have['Unit']:
                            fail(f'{m}: 액터 {rec.group(2)} 부모 {p.group(1)}가 실제 유닛 액터')
            # 스크립트가 만드는 유닛·행동
            for u in re.findall(r'gf_IH_Spawn\("([^"]+)", \d+, lv_p, "([^"]*)"\)', s):
                if u[0] not in have['Unit']:
                    fail(f'{m}: 스크립트 생성 유닛 {u[0]} 정의 없음')
                if u[1] and u[1] not in have['Behavior']:
                    fail(f'{m}: 스크립트 행동 {u[1]} 정의 없음')
            for u in re.findall(r'UnitCreate\(1, "([^"]+)"', s):
                if u not in have['Unit']:
                    fail(f'{m}: 스크립트 생성 유닛 {u} 정의 없음')
            # 만들거나 생산하는 유닛의 모델이 불러오는 층·맵에 있는지 (오류 구 방지, 2026-12-13)
            made = set(re.findall(r'UnitCreate\(1, "([^"]+)"', s)) | set(re.findall(r'gf_IH_Spawn\("([^"]+)"', s))
            made |= set(re.findall(r'CreateUnitsWithDefaultFacing\(\d+, "([^"]+)", 0, gv_pLAYER', s))
            for rec in re.finditer(r'<CAbil(?:Train|Build) [^>]*?id="(IH_[^"]+|TerranBuild)"[^>]*>.*?</CAbil\w+>', cats.get('abildata', ''), re.S):
                made |= set(re.findall(r'<Unit value="([^"]+)"', rec.group(0))) | set(re.findall(r'\bUnit="([^"]+)"', rec.group(0)))
            actor_txt = [cats.get('actordata', '')] + [open(os.path.join(mirror, L, 'base.sc2data', 'GameData', 'ActorData.xml'), encoding='utf-8', errors='replace').read()
                                                       for L in list(LAYERS) + extra if os.path.exists(os.path.join(mirror, L, 'base.sc2data', 'GameData', 'ActorData.xml'))]
            for u in sorted(x for x in made if x):
                models = []
                for at in actor_txt:
                    for a in re.finditer(r'<CActorUnit [^>]*?id="%s"[^>]*?(?:/>|>.*?</CActorUnit>)' % re.escape(u), at, re.S):
                        models += re.findall(r'<Model value="([^"]+)"', a.group(0))
                model = models[-1] if models else u
                if model not in have['Model']:
                    fail(f'{m}: 유닛 {u}의 모델 {model}이 불러오는 층·맵에 없음 (오류 구)')
            for a in re.findall(r'AbilityCommand\("([^"]+)"', s):
                if a not in have['Abil']:
                    fail(f'{m}: 스크립트 능력 {a} 정의 없음')
    print('실패', len(fails), '건')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
