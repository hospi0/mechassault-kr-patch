# -*- coding: utf-8 -*-
r"""번역 기준표 (2026-12-17): work/asr.json → work/en_master.tsv  이름<TAB>구간 번호<TAB>시작ms<TAB>끝ms<TAB>영어
  번역은 data/radio_kr.tsv 에 «이름<TAB>구간 번호<TAB>한글» (구간 하나 = 자막 한 덩어리, 조판 도구가 줄·쪽을 나눔)"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(ROOT, 'work', 'asr.json'), encoding='utf-8')); o = []
for k in sorted(R, key=lambda k: (k.lstrip('_')[:3] if not k.startswith('_') else 'M01', k)):
    for i, (a, b, t, lp, ns) in enumerate(s for s in R[k]['seg'] if s[2].strip()):
        o.append('%s\t%d\t%d\t%d\t%s' % (k, i, a * 1000, b * 1000, t.strip()))
open(os.path.join(ROOT, 'work', 'en_master.tsv'), 'w', encoding='utf-8').write('\n'.join(o) + '\n'); print(len(o), '구간')
