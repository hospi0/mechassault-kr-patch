# -*- coding: utf-8 -*-
r"""무전 자막 조판 (2026-12-17): data/radio_kr.tsv(구간별 한글) + work/en_master.tsv(구간 시각) → data/subs_ko.tsv
  · 폭은 실제 글꼴(work/build/text.mgf 의 ArialReg20 글자표 전진폭)로 잼, 한 줄 ≤ MAXW px, 한 쪽 ≤ 2줄
  · 부호 뒤 공백은 먼저 지우고(전프로젝트 규칙) 잼, 줄은 낱말 경계에서 고르게(두 줄 길이 차 최소), 넘치면 쪽 나눔(문장 끝 우선)
  · 쪽 시각 = 구간 시각을 글자 수 비례로 나눔, 구간 끝은 다음 구간 시작이 1초 안이면 거기까지, 아니면 +0.6초
  · «-» = 자막 없음(환청·소리)
  python tools/layout.py  (먼저 build_text.py 로 글꼴을 만들어 둘 것)"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import punct
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import mgf
MAXW = 600
PUNCT_SP = re.compile(r'([,.!?;:…~)\]」』])[ 　]+')


def metrics():
    m = mgf.Mgf(os.path.join(ROOT, 'work', 'build', 'text.mgf')); R = {p: i for i, p in m.paths.items()}
    t = m.data(R['Fonts/English/ArialReg20.mgFont']).decode('latin-1'); A = {}
    for g in re.finditer(r'glyph\s*=\s*([^\r\n;]+)', t):
        f = [x.strip() for x in g.group(1).split(',')]; A[int(f[0], 16)] = int(f[5])
    return A


def width(s, A): return sum(A.get(ord(c), A[0x1f]) for c in s)


def wrap2(s, A):
    """한 쪽에 들어가면 [줄1] 또는 [줄1, 줄2], 아니면 None"""
    if width(s, A) <= MAXW: return [s]
    best = None
    for m in re.finditer(' ', s):
        a, b = s[:m.start()], s[m.end():]
        wa, wb = width(a, A), width(b, A)
        if wa <= MAXW and wb <= MAXW:
            score = abs(wa - wb) - (40 if re.search(r'[,.!?]$', a) else 0)
            if best is None or score < best[0]: best = (score, [a, b])
    return best[1] if best else None


def pages(s, A):
    """쪽 목록 — 문장 단위로 묶어 2줄에 들어가게, 안 되면 낱말 단위"""
    if wrap2(s, A): return [wrap2(s, A)]
    sent = [x for x in re.split(r'(?<=[.!?])(?=\S)', s) if x]                # 공백 지운 뒤라 부호 바로 뒤가 문장 경계
    out = []; cur = ''
    for x in sent:
        if cur and wrap2(cur + x, A) is None: out.append(cur); cur = x
        else: cur += x
    if cur: out.append(cur)
    res = []
    for p in out:
        if wrap2(p, A): res.append(wrap2(p, A)); continue
        w = p.split(' '); cur = ''                                       # 한 문장이 2줄을 넘음 → 낱말로 채움
        for x in w:
            y = (cur + ' ' + x).strip()
            if cur and wrap2(y, A) is None: res.append(wrap2(cur, A)); cur = x
            else: cur = y
        if cur: res.append(wrap2(cur, A))
    assert all(res), s
    return res


if __name__ == '__main__':
    A = metrics()
    en = {}
    for l in open(os.path.join(ROOT, 'work', 'en_master.tsv'), encoding='utf-8'):
        n, i, a, b, t = l.rstrip('\n').split('\t'); en.setdefault(n, []).append((int(i), int(a), int(b)))
    ko = {}
    for l in open(os.path.join(ROOT, 'data', 'radio_kr.tsv'), encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        n, i, t = l.rstrip('\n').split('\t'); ko[(n, int(i))] = t.strip()
    out = []; npg = 0; over = 0
    for n in sorted(en):
        segs = sorted(en[n]); P = []
        for k, (i, a, b) in enumerate(segs):
            t = ko[(n, i)]
            if t == '-': continue
            nb = segs[k + 1][1] if k + 1 < len(segs) else b + 600
            e = nb if nb - b < 1000 else b + 600
            t = punct.strip(t); pg = pages(t, A); tot = sum(len(''.join(p)) for p in pg); acc = 0
            for p in pg:
                s0 = a + (e - a) * acc // tot; acc += len(''.join(p)); s1 = a + (e - a) * acc // tot
                P.append('%d-%d:%s' % (s0, s1, '/'.join(p)))
                over += any(width(x, A) > MAXW for x in p)
        if P: out.append(n + '\t' + '|'.join(P)); npg += len(P)
    open(os.path.join(ROOT, 'data', 'subs_ko.tsv'), 'w', encoding='utf-8').write('# tools/layout.py 가 만듦 — 직접 고치지 말 것(data/radio_kr.tsv 를 고칠 것)\n' + '\n'.join(out) + '\n')
    print('무전', len(out), '· 쪽', npg, '· 폭 넘침', over)
