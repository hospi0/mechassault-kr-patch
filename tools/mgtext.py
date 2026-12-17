# -*- coding: utf-8 -*-
r"""mgText 읽기 (2026-12-16): data +0x40 크기·개수·첫 번호·끝 번호·0x10 · (번호, 위치)×개수 · 문자열 = 0x44+위치 UTF-16
  python tools/mgtext.py <파일> [찾을 글]"""
import struct, sys


def load(p):
    d = open(p, 'rb').read(); size, cnt = struct.unpack_from('<2I', d, 0x40)
    out = []
    for i in range(cnt):
        n, o = struct.unpack_from('<2I', d, 0x54 + 8 * i); s = 0x44 + o; e = s
        while d[e:e + 2] != b'\0\0': e += 2
        out.append((n, d[s:e].decode('utf-16-le')))
    return out


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    for n, t in load(sys.argv[1]):
        if len(sys.argv) < 3 or sys.argv[2].lower() in t.lower(): print('%04X\t%s' % (n, t.replace('\n', '\\n')))


def write(orig, repl):
    """repl = {번호: 새 글} → 새 mgText. data 덩어리만 다시 만들고(문자열 4 B 맞춤), 뒤 덩어리(tuse)는 그대로, MGIc·TEXT·data 크기 고침"""
    d = bytes(orig); dsz, cnt, first, last, x10 = struct.unpack_from('<5I', d, 0x40)
    assert d[0x3C:0x40] == b'data' and d[0x24:0x28] == b'\0\0\0\0'
    ents = [struct.unpack_from('<2I', d, 0x54 + 8 * i) for i in range(cnt)]
    def old(o):
        s = 0x44 + o; e = s
        while d[e:e + 2] != b'\0\0': e += 2
        return d[s:e].decode('utf-16-le')
    pool = bytearray(); tab = bytearray(); base = 0x10 + 8 * cnt
    for n, o in ents:
        t = repl.get(n, old(o)); tab += struct.pack('<2I', n, base + len(pool)); pool += t.encode('utf-16-le') + b'\0\0'; pool += b'\0' * (-len(pool) % 4)
    body = struct.pack('<4I', cnt, first, last, x10) + tab + pool
    data = b'data' + struct.pack('<I', 8 + len(body)) + body
    tail = d[0x3C + dsz:]
    out = bytearray(d[:0x3C] + data + tail)
    struct.pack_into('<I', out, 0x28, len(out) - 0x20); struct.pack_into('<I', out, 0x08, len(out))
    return bytes(out)
