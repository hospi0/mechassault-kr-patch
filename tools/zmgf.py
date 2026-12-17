# -*- coding: utf-8 -*-
r"""압축 mgf(미션·Common 등) 풀기 (2026-12-16)
  머리: +4 표식 0xC5735A0F · +8 조각 수 · +0x0C 푼 크기 · +0x14 조각 크기(0x20000) · +0x18 조각표 크기 · 조각표 +0x20: (위치, 압축 크기, 해시) 12 B
  각 조각 = zlib → 이어 붙이면 보통 mgf 묶음
  python tools/zmgf.py <압축 mgf> <출력>"""
import struct, sys, zlib


def unpack(d):
    assert struct.unpack_from('<I', d, 4)[0] == 0xC5735A0F
    n, total = struct.unpack_from('<2I', d, 8)
    out = bytearray()
    for i in range(n):
        o, s, h = struct.unpack_from('<3I', d, 0x20 + 12 * i)
        out += zlib.decompress(d[o:o + s])
    assert len(out) == total, (len(out), total)
    return bytes(out)


if __name__ == '__main__':
    open(sys.argv[2], 'wb').write(unpack(open(sys.argv[1], 'rb').read()))
