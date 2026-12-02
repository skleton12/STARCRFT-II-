#!/usr/bin/env python3
"""0.19.4 -> 0.19.5 (user 2026-12-02).

1) 암흑 속에서(TZeratul04) 저그 물량 크게 늦춤 ("그 몰려오는거 많이 늦춰줘 너무 많아서 2500인가 빨리 달아서 보조임무까지 버티기 힘듬").
   처치 목표(아주 어려움 2500)를 채우면 원작이 1단계 공세를 끊고 더 센 2단계로 넘어가는데, 0.19.1의 물량
   (원본 x1.5 x 난이도 1.25~1.8 x 시간 0.7->1.4)이 많아 목표가 너무 빨리 차서 기록 보관소 25분(보조 목표)까지 2단계를 오래 버텨야 했다.
   - 스크립트 공세 수 = 원본 수 x 시간 배수(0.7 -> 1.0, 24분에 원본 수, 그 뒤 원본 수). 저그 x1.5·난이도 배수는 이 임무에서 뺀다.
   - 공세 트리거(AttackWaves*·SwarmWave*)의 대기 시간 x1.5 (0.5초 생성 간격은 그대로). 시험값 gv_rm19Slow.
   임무 이벤트 시간표·AI 업그레이드 시간은 그대로.
2) 이한리 정화자 거신(TZeratul03·04) 지상 공격·불꽃에 중장갑 추가 피해 ("이한리 거신 지상공격에 중잡갑 추가뎀 넣어줘 불꽃이랑 공격에").
   열 창 피해(ColossusPurifierThermalLancesDamage, 20) 중장갑 +10, 화염 광선 바닥 불(ThermalLancesFireBeamDamage, 0.5초마다 10) 중장갑 +5.
   0.19.4의 플레이어 1 전용 숨은 업그레이드 RM19_ColAir에 붙인다(동맹 정화자 거신은 그대로). 시험값.
Game not run.

Usage: python3 tools/build_v0195.py <0.19.4 zip> <new output zip>
"""
import copy, re, sys, zipfile
from pathlib import Path

OLD, NEW = b'version=0.19.4', b'version=0.19.5'
M4 = 'TZeratul04.SC2Map/'
COL_MAPS = ['TZeratul03.SC2Map/', 'TZeratul04.SC2Map/']

OLD_WAVE = '''int gf_rm19Wave (int a, int b, int c, int d) {
    int n = CeilingI(IntToFixed(libNtve_gf_DifficultyValueInt(a, b, c, d)) * gv_rm19ZergMult);
    n = gf_rmWaveN(n, libNtve_gf_DifficultyValueFixed(gv_rmWaveMult3, gv_rmWaveMult4, gv_rmWaveMult5, gv_rmEliteWaveMult));
    if (n > gv_rm19WaveMax) { n = gv_rm19WaveMax; }
    return n;
}
'''
NEW_WAVE = '''// 0.19.5 (user 2026-12-02 "몰려오는거 많이 늦춰줘"): original count x time ramp 0.7 -> 1.0 over 24 minutes (no Zerg x1.5, no difficulty
// multiplier in this mission); wave-trigger waits x gv_rm19Slow (trial values).
const fixed gv_rm19Slow = 1.5;
int gf_rm19Wave (int a, int b, int c, int d) {
    int n = libNtve_gf_DifficultyValueInt(a, b, c, d);
    fixed m = GameGetMissionTime() / 60.0;
    fixed r;
    if (n <= 0) { return 0; }
    if (m > gv_rmRampMinutes) { m = gv_rmRampMinutes; }
    r = gv_rmRampStart + (1.0 - gv_rmRampStart) * m / gv_rmRampMinutes;
    n = CeilingI(IntToFixed(n) * r);
    if (n > gv_rm19WaveMax) { n = gv_rm19WaveMax; }
    return n;
}
'''
WAVE_FUNC = re.compile(r'^bool (gt_(?:AttackWaves|SwarmWave)\w*)_Func \(', re.M)


def slow_waits(body):
    out, i, n = [], 0, 0
    while True:
        j = body.find('Wait(', i)
        if j < 0:
            out.append(body[i:]); break
        k, depth = j + 5, 1
        while depth:
            depth += {'(': 1, ')': -1}.get(body[k], 0); k += 1
        inner = body[j + 5:k - 1]
        if inner.endswith(', c_timeAI') and inner[:-len(', c_timeAI')].strip() != '0.5':
            arg = inner[:-len(', c_timeAI')]
            out.append(body[i:j] + f'Wait(({arg}) * gv_rm19Slow, c_timeAI)'); n += 1
        else:
            out.append(body[i:k])
        i = k
    return ''.join(out), n


def script(raw):
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    assert t.count(OLD_WAVE) == 1; t = t.replace(OLD_WAVE, NEW_WAVE)
    starts = [m.start() for m in re.finditer(r'^(?:bool|void|int|fixed|string|unit|point) \w+ \(', t, re.M)] + [len(t)]
    pieces, last, total, funcs = [], 0, 0, 0
    for a, b in zip(starts, starts[1:]):
        if WAVE_FUNC.match(t, a):
            body, n = slow_waits(t[a:b])
            pieces.append(t[last:a] + body); last = b; total += n; funcs += 1
    pieces.append(t[last:]); t = ''.join(pieces)
    assert funcs == 19 and total >= 50, (funcs, total)
    print('wave funcs', funcs, 'waits slowed', total)
    return t.replace('\n', '\r\n').encode('utf-8')


COL_OLD = '''        <EffectArray Operation="Set" Reference="Weapon,RM19_ColAirBeam,Options[Hidden]" Value="0" />'''
COL_ADD = '''
        <EffectArray Reference="Effect,ColossusPurifierThermalLancesDamage,AttributeBonus[Armored]" Value="10" />
        <EffectArray Reference="Effect,ThermalLancesFireBeamDamage,AttributeBonus[Armored]" Value="5" />'''


def upgrades(raw):
    t = raw.decode('utf-8')
    assert t.count(COL_OLD) == 1, 'RM19_ColAir hidden line'
    t = t.replace(COL_OLD, COL_OLD + COL_ADD)
    return t.encode('utf-8')


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert z.testzip() is None and OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW), M4 + 'mapscript.galaxy': script(z.read(M4 + 'mapscript.galaxy'))}
        for m in COL_MAPS:
            p = m + 'base.sc2data/gamedata/upgradedata.xml'
            rep[p] = upgrades(z.read(p))
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist():
                    w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__':
    build(*sys.argv[1:])
