# -*- coding: utf-8 -*-
r"""한글 text.mgf 만들기 (2026-12-17) — 글꼴 5종(English 자료, Japanese 가 같은 자료를 가리키면 함께) + 글 번역(FrontEnd·Persistent)
  · 글꼴: 마지막 장 그림을 넓혀 한글(번역 파일 전부의 음절) — 크기 = 높이 × 0.78, Eurostile(가는 글꼴)만 맑은 고딕 보통, 나머지 굵게
  · 글: data/frontend_kr.tsv · data/persistent_kr.tsv (번호 16진<TAB>한글, «\n» = 줄바꿈) → Text/English/*.mgText
  · 부호 뒤 공백 지우기(전프로젝트 규칙)는 글에도 적용(한글 줄만)
  python tools/build_text.py → work/build/text.mgf + work/check/font_*.png"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import punct
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import mgf, mkfont, mgtext, fontprev
BOLD, REG = r'C:\Windows\Fonts\malgunbd.ttf', r'C:\Windows\Fonts\malgun.ttf'
FONTS = [('ArialReg20', BOLD), ('ArialUnicodeMSBold10', BOLD), ('ArialUnicodeMSBold14', BOLD), ('EigenstateReg16', BOLD), ('EurostileXboxThin16', REG)]
TEXTS = [('FrontEnd', 'frontend_kr.tsv'), ('Persistent', 'persistent_kr.tsv')]
PUNCT_SP = re.compile(r'([,.!?;:…~)\]」』])[ \u3000]+')


def tr(f):
    out = {}
    for l in open(os.path.join(ROOT, 'data', f), encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        n, t = l.rstrip('\n').split('\t', 1); t = t.replace('\\n', '\n')
        t = punct.strip(t)                                  # ★부호 뒤 공백(조사 괄호 보호)
        out[int(n, 16)] = t
    return out


if __name__ == '__main__':
    src = os.path.join(ROOT, 'work', 'iso', 'text.mgf'); m = mgf.Mgf(src); R = {p: i for i, p in m.paths.items()}
    chars = ''.join(open(os.path.join(ROOT, 'data', f), encoding='utf-8').read() for f in os.listdir(os.path.join(ROOT, 'data')) if f.endswith('_kr.tsv')) + '…'
    repl = {}
    for name, ttf in FONTS:
        base = 'Fonts/English/' + name; mf = m.data(R[base + '.mgFont'])
        mats = re.findall(r'material\s*=\s*"([^"]+)"', mf.decode('latin-1')); tifs = {k: m.data(R['Fonts/English/' + p]) for k, p in enumerate(mats)}
        H = int(re.search(r'Height\s*=\s*(\d+)', mf.decode('latin-1')).group(1)); size = round(H * 0.78)
        nf, nt, prev, n = mkfont.build(mf, tifs, chars, size, ttf=ttf)
        repl[base + '.mgFont'] = nf
        for k, b in nt.items(): repl['Fonts/English/' + mats[k]] = b
        T = dict(tifs); T.update(nt); fontprev.line(nf, T, '미션 브리핑 메크 선택 Mission 1 — 포스터,피해 보고!', 2).save(os.path.join(ROOT, 'work', 'check', 'font_%s.png' % name))
        print('%-22s 크기 %2d 새 한글 %4d 장 %s' % (name, size, n, mkfont.parse_tif(list(nt.values())[0])[:2]))
    for name, f in TEXTS:
        p = 'Text/English/%s.mgText' % name; T = tr(f)
        repl[p] = mgtext.write(m.data(R[p]), T); print(name, '번역', len(T), '줄')
    out = mgf.rebuild(src, repl)
    open(os.path.join(ROOT, 'work', 'build', 'text.mgf'), 'wb').write(out); print('text.mgf', len(out))
