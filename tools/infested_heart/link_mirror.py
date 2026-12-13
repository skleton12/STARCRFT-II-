#!/usr/bin/env python3
"""SC2Mapster/SC2GameData 체크아웃을 port_units.py가 읽는 source/ 모양(소문자 파일 이름)으로 연결한다.

사용: python3 tools/infested_heart/link_mirror.py <SC2GameData 체크아웃>
필요한 경로 (sparse-checkout): mods/{core,liberty,swarm,void,voidmulti}.sc2mod/base.sc2data/GameData,
campaigns/{liberty,swarm,swarmstory}.sc2campaign/base.sc2data/GameData, 각 enus GameStrings.txt.
source/ 는 저장소에 올리지 않는다 (.gitignore).
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LAYERS = {
    'core.sc2mod': 'mods/core.sc2mod', 'liberty.sc2mod': 'mods/liberty.sc2mod', 'swarm.sc2mod': 'mods/swarm.sc2mod',
    'void.sc2mod': 'mods/void.sc2mod', 'voidmulti.sc2mod': 'mods/voidmulti.sc2mod',
    'liberty.sc2campaign': 'campaigns/liberty.sc2campaign', 'swarm.sc2campaign': 'campaigns/swarm.sc2campaign',
    'swarmstory.sc2campaign': 'campaigns/swarmstory.sc2campaign',
}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    g = os.path.abspath(sys.argv[1])
    for name, rel in LAYERS.items():
        src = os.path.join(g, rel, 'base.sc2data', 'GameData')
        if not os.path.isdir(src):
            sys.exit(f'없음: {src}')
        dst = os.path.join(ROOT, 'source', name, 'base.sc2data', 'gamedata')
        os.makedirs(dst, exist_ok=True)
        for fn in os.listdir(src):
            p = os.path.join(dst, fn.lower())
            if fn.endswith('.xml') and not os.path.lexists(p):
                os.symlink(os.path.join(src, fn), p)
        es = os.path.join(g, rel, 'enus.sc2data', 'LocalizedData', 'GameStrings.txt')
        if os.path.exists(es):
            d = os.path.join(ROOT, 'source', name, 'enus.sc2data', 'localizeddata')
            os.makedirs(d, exist_ok=True)
            if not os.path.lexists(os.path.join(d, 'gamestrings.txt')):
                os.symlink(es, os.path.join(d, 'gamestrings.txt'))
    print('연결 완료')


if __name__ == '__main__':
    main()
