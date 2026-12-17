# -*- coding: utf-8 -*-
r"""mgFont + 장 그림으로 한 줄 찍어 보기(게임 방식: 펜 += A → 그림(xoff,yoff) → 펜 += 전진) — 크기·간격 확인용"""
import re, sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import dxt, mkfont


def line(mgfont, tifs, text, scale=3):
    t = mgfont.decode('latin-1'); H = int(re.search(r'Height\s*=\s*(\d+)', t).group(1))
    G = {}
    for m in re.finditer(r'glyph\s*=\s*([^\r\n;]+)', t):
        f = [x.strip() for x in m.group(1).split(',')]; G[int(f[0], 16)] = f
    pages = {}
    for k, b in tifs.items():
        w, h, _, d = mkfont.parse_tif(b); pages[k] = (w, h, dxt.decode(d, w, h, 3)[:, :, 3])
    W = 8 + sum(int(G.get(ord(c), G[0x1f])[5]) for c in text)
    out = np.zeros((H + 8, W), np.uint8); pen = 4
    for c in text:
        f = G.get(ord(c), G[0x1f]); A, B, C, adv, xo, yo, gw, gh = (int(x) for x in f[2:10]); u1, v1 = float(f[10]), float(f[11]); pg = int(f[14])
        if gw and gh:
            w, h, img = pages[pg]; x, y = round(u1 * w), round(v1 * h); sub = img[y:y + gh, x:x + gw]
            o = out[4 + yo:4 + yo + gh, pen + xo:pen + xo + gw]; np.maximum(o, sub[:o.shape[0], :o.shape[1]], out=o)
        pen += adv
    im = Image.fromarray(out); return im.resize((im.width * scale, im.height * scale), Image.NEAREST)
