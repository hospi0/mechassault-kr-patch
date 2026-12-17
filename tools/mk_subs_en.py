# -*- coding: utf-8 -*-
r"""시험용 영어 자막 표 (2026-12-16) — work/asr.json 구간 → data/subs_en.tsv
  줄: 이름<TAB>시작ms-끝ms:첫 줄/둘째 줄|…   (한 구간 = 한 쪽, 52자 넘으면 두 줄로, 그래도 넘으면 쪽 나눔)"""
import json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = 52


def lines(t):
    w = t.split(); out = []; cur = ''
    for x in w:
        if cur and len(cur) + 1 + len(x) > W: out.append(cur); cur = x
        else: cur = (cur + ' ' + x).strip()
    if cur: out.append(cur)
    return out


if __name__ == '__main__':
    R = json.load(open(os.path.join(ROOT, 'work', 'asr.json'), encoding='utf-8')); o = []
    for k in sorted(R):
        seg = [s for s in R[k]['seg'] if s[2].strip()]; pg = []
        for i, (a, b, t, *_) in enumerate(seg):
            nb = seg[i + 1][0] if i + 1 < len(seg) else b + 0.6
            e = nb if nb - b < 1.0 else b + 0.6
            L = lines(t); chunks = [L[j:j + 2] for j in range(0, len(L), 2)]
            for j, c in enumerate(chunks):                                    # 쪽 여러 개면 시간을 글자 수로 나눔
                tot = sum(len(' '.join(x)) for x in chunks); pre = sum(len(' '.join(x)) for x in chunks[:j])
                s0 = a + (e - a) * pre / tot; s1 = a + (e - a) * (pre + len(' '.join(c))) / tot
                pg.append('%d-%d:%s' % (s0 * 1000, s1 * 1000, '/'.join(c).replace('|', ' ')))
        if pg: o.append(k + '\t' + '|'.join(pg))
    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    open(os.path.join(ROOT, 'data', 'subs_en.tsv'), 'w', encoding='utf-8').write('\n'.join(o) + '\n'); print(len(o), '줄')
