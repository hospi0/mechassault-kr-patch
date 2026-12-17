# -*- coding: utf-8 -*-
r"""mgFont 에 한글 더하기 (2026-12-17) — docs §15
  · 글자표 = INI 글(…mgFont): 범위(시작, 끝(미포함), 길이)·글자(코드, 깃발, A, B, C, 전진, X/Y 어긋남, 폭, 높이, UV1, UV2, 장)
  · 그림 = …_NN.tif: MGIc → PIC(ver·flgs·wdth·hgt·mips·size·bits) → DXT3 자료(압축이라 줄 단위 꼬임 없음)
  · 방법: 지정한 장(기본 마지막 장)의 그림을 넓혀 원래 블록은 왼쪽 위에 그대로, 빈 자리에 한글을 채움 →
          그 장의 원래 글자 UV 는 비율대로 다시 계산, 한글 글자 줄 추가(코드 순서), 범위·NumCodes·LastChar 고침
  · 한글 = 맑은 고딕(보통) 을 4배로 그려 줄여 AA(알파 4비트), 흰색
  build(mgfont 글, {장 번호: tif}, 글자들, 크기) → (새 mgfont, {장: 새 tif}, 미리보기 그림)"""
import os, re, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import dxt
TTF = r'C:\Windows\Fonts\malgunbd.ttf'      # 맑은 고딕 굵게 18 = Arial 20 과 굵기·크기 맞음(12-17 비교 work/check/font_weight_cmp.png)
SS = 4


def parse_tif(b):
    i = b.find(b'wdth'); w = struct.unpack_from('<I', b, i + 8)[0]; h = struct.unpack_from('<I', b, b.find(b'hgt ') + 8)[0]
    j = b.find(b'bits'); n = struct.unpack_from('<I', b, j + 4)[0] - 8
    assert n == w * h, (w, h, n)                                         # DXT3 = 화소당 1 B
    return w, h, j + 8, b[j + 8:j + 8 + n]


def make_tif(old, w, h, data):
    """원래 tif 머리 그대로, wdth·hgt·size·bits·PIC·MGIc 크기만 고침"""
    ow, oh, p, od = parse_tif(old); head = bytearray(old[:p]); tail = old[p + len(od):]
    struct.pack_into('<I', head, head.find(b'wdth') + 8, w); struct.pack_into('<I', head, head.find(b'hgt ') + 8, h)
    struct.pack_into('<I', head, head.find(b'size') + 8, len(data)); struct.pack_into('<I', head, head.find(b'bits') + 4, len(data) + 8)
    out = bytearray(head + data + tail); d = len(data) - len(od)
    for tag in (b'PIC ', b'MGIc'):
        k = out.find(tag); struct.pack_into('<I', out, k + 4, struct.unpack_from('<I', out, k + 4)[0] + d)
    return bytes(out)


def blocks(data, w, h):
    return np.frombuffer(data, np.uint8).reshape(h // 4, w // 4, 16)


def enc_white(alpha):
    """알파(0~255, 4의 배수 크기) → DXT3(색 흰색 고정)"""
    h, w = alpha.shape; a4 = np.clip(np.round(alpha / 17), 0, 15).astype(np.uint8); out = np.zeros((h // 4, w // 4, 16), np.uint8)
    for by in range(h // 4):
        for bx in range(w // 4):
            q = a4[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4].ravel()
            out[by, bx, :8] = q[0::2] | (q[1::2] << 4)
            out[by, bx, 8:12] = 0xFF                                       # c0 = c1 = 0xFFFF(흰색), 색인 0
    return out


def render(ch, size, asc, ttf=None):
    F = ImageFont.truetype(ttf or TTF, size * SS); W = size * 2 * SS
    im = Image.new('L', (W, W)); ImageDraw.Draw(im).text((size * SS // 2, asc * SS), ch, 255, F, anchor='ls')
    a = np.array(im, np.float32); ys, xs = np.nonzero(a > 8)
    t, b = ys.min() // SS * SS, (ys.max() // SS + 1) * SS; l, r = xs.min() // SS * SS, (xs.max() // SS + 1) * SS
    g = a[t:b, l:r].reshape((b - t) // SS, SS, (r - l) // SS, SS).mean(axis=(1, 3))
    return g, (l - size * SS // 2) // SS, t // SS                       # 알파, x 어긋남(펜 기준), y 어긋남(줄 위 기준)


GL = re.compile(r'^glyph\s*=\s*(.*)$')
PUNCT_PAD = {ord(c) for c in ',.!?:;'}


def build(mgfont, tifs, chars, size, page=None, width=512, ttf=None):
    t = mgfont.decode('latin-1'); L = t.split('\r\n')
    hd = {m.group(1): m.group(2) for m in (re.match(r'^(\w+)\s*=\s*([^\t;]+)', x) for x in L) if m}
    asc = int(hd['Ascent']); H = int(hd['Height']); npg = int(hd['NumPages']); page = npg - 1 if page is None else page
    gl = [(i, [x.strip() for x in GL.match(x).group(1).split(';')[0].split(',')]) for i, x in enumerate(L) if GL.match(x)]
    have = {int(f[0], 16) for _, f in gl}; new = sorted(set(c for c in chars if ord(c) not in have and ord(c) > 0xFF))
    ow, oh, _, od = parse_tif(tifs[page]); ob = blocks(od, ow, oh)
    G = [(c,) + render(c, size, asc, ttf) for c in new]
    cw = max(g.shape[1] for _, g, _, _ in G) + 1 if G else 1; ch = H + 1
    # 자리: 원래 그림(ow×oh)은 왼쪽 위, 그 오른쪽 + 아래 줄에 한글 칸
    slots = []; y = 0
    while len(slots) < len(G):
        x0 = ow if y < oh else 0                                       # ★걸치는 줄도 오른쪽(원래 블록 덮어쓰기로 윗부분 지워짐, 12-17 «량»→«_»)
        for x in range(x0, width - cw + 1, cw):
            slots.append((x, y))
        y += ch
    hgt = 1 << max(oh, y).bit_length() if max(oh, y) & (max(oh, y) - 1) else max(oh, y)
    alpha = np.zeros((hgt, width), np.float32); rows = []
    for (c, g, xo, yo), (x, yy) in zip(G, slots):
        gh, gw = g.shape; alpha[yy:yy + gh, x:x + gw] = g
        adv = gw + max(1, round(size * 0.08)) + max(0, xo)
        rows.append((ord(c), '0x%04x, 0x0002, %d, %d, %d, %d, %d, %d, %d, %d, %.10f, %.10f, %.10f, %.10f, %d' % (
            ord(c), max(0, xo), gw, adv - gw - max(0, xo), adv, max(0, xo), yo, gw, gh, x / width, yy / hgt, (x + gw) / width, (yy + gh) / hgt, page)))
    nb = enc_white(alpha); nb[:oh // 4, :ow // 4] = ob                   # 원래 블록 그대로
    ntif = make_tif(tifs[page], width, hgt, nb.tobytes())
    # 원래 글자 중 이 장 것 UV 비율 고침, 한글 줄 추가(코드 순)
    out = list(L); sx, sy = ow / width, oh / hgt
    for i, f in gl:
        if int(f[-1]) == page:
            f = f[:10] + ['%.10f' % (float(f[10]) * sx), '%.10f' % (float(f[11]) * sy), '%.10f' % (float(f[12]) * sx), '%.10f' % (float(f[13]) * sy)] + f[14:]
            out[i] = 'glyph\t  = ' + ', '.join(f)
    last = gl[-1][0]; out[last + 1:last + 1] = ['glyph\t  = ' + r for _, r in rows]
    codes = sorted(have | {ord(c) for c in new})
    rg = []
    for c in codes:
        if rg and rg[-1][1] == c: rg[-1][1] += 1
        else: rg.append([c, c + 1])
    ri = [i for i, x in enumerate(out) if re.match(r'^range\s*=', x)]
    out[ri[0]:ri[-1] + 1] = ['range\t  = %d, %d, %d' % (a, b, b - a) for a, b in rg]
    def setk(k, v):
        for i, x in enumerate(out):
            m = re.match(r'^(%s\s*=\s*)([^\t;]+)(.*)$' % k, x)
            if m: out[i] = m.group(1) + v + m.group(3); return
        raise KeyError(k)
    setk('NumCodes', str(len(codes))); setk('Ranges', str(len(rg))); setk('LastChar', '0x%04x' % codes[-1])
    # ★부호 오른쪽 여백(12-17 하스피): 부호 뒤 공백을 지우므로 영문 원본의 좁은 , . ! ? : ; 전진폭에 공백 폭 0.6 만큼 더함
    sp = next(int(x.split('=')[1].split(',')[5]) for x in out if re.match(r'^glyph\s*=\s*0x0020,', x))
    pad = max(2, round(sp * 0.6))
    for i, x in enumerate(out):
        mm = GL.match(x)
        if mm:
            f = [y.strip() for y in mm.group(1).split(';')[0].split(',')]
            if int(f[0], 16) in PUNCT_PAD:
                f[4] = str(int(f[4]) + pad); f[5] = str(int(f[5]) + pad); out[i] = 'glyph\t  = ' + ', '.join(f)
    prev = Image.fromarray(np.clip(alpha, 0, 255).astype(np.uint8))
    return '\r\n'.join(out).encode('latin-1'), {page: ntif}, prev, len(new)
