# -*- coding: utf-8 -*-
r"""DXT3/DXT5 풀기·묶기(알파 글꼴용, 2026-12-17)"""
import numpy as np, struct


def c565(c): return ((c >> 11 & 31) * 255 // 31, (c >> 5 & 63) * 255 // 63, (c & 31) * 255 // 31)


def decode(data, w, h, kind):
    out = np.zeros((h, w, 4), np.uint8); p = 0
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            a = data[p:p + 8]; c = data[p + 8:p + 16]; p += 16
            if kind == 3:
                al = [((a[i // 2] >> (4 * (i & 1))) & 15) * 17 for i in range(16)]
            else:
                a0, a1 = a[0], a[1]; bits = int.from_bytes(a[2:8], 'little')
                pal = [a0, a1] + ([(a0 * (7 - i) + a1 * i) // 7 for i in range(1, 7)] if a0 > a1 else [(a0 * (5 - i) + a1 * i) // 5 for i in range(1, 5)] + [0, 255])
                al = [pal[(bits >> (3 * i)) & 7] for i in range(16)]
            c0, c1, idx = struct.unpack('<HHI', c); C0, C1 = np.array(c565(c0)), np.array(c565(c1))
            cols = [C0, C1, (2 * C0 + C1) // 3, (C0 + 2 * C1) // 3]
            for i in range(16):
                y, x = by + i // 4, bx + i % 4; out[y, x, :3] = cols[(idx >> (2 * i)) & 3]; out[y, x, 3] = al[i]
    return out
