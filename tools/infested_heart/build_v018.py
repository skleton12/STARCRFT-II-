#!/usr/bin/env python3
"""감염된 심장 0.1.8 — 자날 캠페인 의존성 추가 (오류 구·건물 감염 고장 수정).

사용자 보고 (2026-12-13): 오류 구.
원인: 실험실 쥐(SwarmStory 의존성)는 자날 캠페인(Liberty.SC2Campaign)을 불러오지 않는다. 그런데
  - 감염된 해병(InfestedTerranCampaign)·감염된 거주민(InfestedCivilian)의 모델,
  - 건물 감염이 부모로 쓰는 바이로파지 ColonyInfestation 능력·채널·행동·포자 투사체·감염 덩어리 연출
이 자날 캠페인에만 있다. 유닛 정보는 군심·협동전 층에 있어 유닛은 생기지만 모델이 없어 빨간 오류 구로 나왔고,
건물 감염은 부모 데이터가 없어 작동하지 않았을 것이다. 옛 시도(0.1.28)에서도 같은 원인이 기록돼 있었다.
검사 도구가 자날 캠페인을 불러온다고 잘못 가정해 못 잡았다 → 검사 도구 수정(불러오는 층을 documentinfo로 판단,
만들거나 생산하는 유닛의 모델 존재 확인).

바꾼 것
  - documentinfo 의존성 맨 앞에 자날 캠페인(자날 모드 맵과 같은 줄)을 넣는다. 군심 스토리가 뒤에 와서 군심 값이 이긴다.
    순서: Liberty 캠페인 → StarCoop → SwarmStory.

사용: python3 tools/infested_heart/build_v018.py <0.1.7 zip> <출력 zip>
"""
import os, shutil, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_v011 as v011

OLD, NEW = '0.1.7', '0.1.8'
MAP = v011.MAP
LIBERTY_DEP = '<Value>bnet:Liberty (Campaign)/0.0/999,file:Campaigns/Liberty.SC2Campaign</Value>'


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
    p = os.path.join(mapdir, 'documentinfo')
    d = open(p, encoding='utf-8').read()
    d = once(d, '    <Dependencies>\n', '    <Dependencies>\n        ' + LIBERTY_DEP + '\n')
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(d)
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
