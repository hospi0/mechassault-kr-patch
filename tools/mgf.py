# -*- coding: utf-8 -*-
r"""MechAssault .mgf 묶음 읽기 (2026-12-16)
  머리: 'mgf ' · +0x0C 파일 수 · +0x10 파일표 크기 · +0x14 파일표 위치 · +0x18 노드 수 · +0x1C 노드표 크기 · +0x20 노드표 위치
        · +0x24 이름표 크기 · +0x28 이름표 위치 · +0x30 맞춤(0x800)
  파일 28 B: u32 ? · u32 노드 번호 · u32 시각 · u64 해시 · u32 크기 · u32 위치
  노드 24 B: u32 해시 · i32 부모 · i32 첫 자식 · i32 다음 형제 · u32 이름 위치 · i32 파일 번호
  python tools/mgf.py list <mgf> · python tools/mgf.py x <mgf> <출력 폴더>"""
import os, struct, sys


class Mgf:
    def __init__(self, path):
        self.d = d = open(path, 'rb').read()
        assert d[:4] == b'mgf '
        nf, fsz, fo, nn, nsz, no, msz, mo = struct.unpack_from('<8I', d, 0x0C)
        self.files = [struct.unpack_from('<3I Q 2I', d, fo + 28 * i) for i in range(nf)]
        self.nodes = [struct.unpack_from('<I3iIi', d, no + 24 * i) for i in range(nn)]
        def nm(o): return d[mo + o:d.index(b'\0', mo + o)].decode('latin-1')
        self.paths = {}
        for i, (h, par, ch, sib, nmo, fi) in enumerate(self.nodes):
            if fi >= 0:
                p, j = [], i
                while j >= 0: p.append(nm(self.nodes[j][4])); j = self.nodes[j][1]
                self.paths[fi] = '/'.join(x for x in reversed(p) if x not in ('\\',))
        self.nmo = mo

    def items(self):
        for i, f in enumerate(self.files):
            yield i, self.paths.get(i, '?%d' % i), f[5], f[4]          # 번호, 경로, 위치, 크기

    def data(self, i):
        f = self.files[i]; return self.d[f[5]:f[5] + f[4]]


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    m = Mgf(sys.argv[2])
    if sys.argv[1] == 'list':
        for i, p, o, s in m.items(): print('%4d %-60s @%08X %9d' % (i, p, o, s))
    else:
        for i, p, o, s in m.items():
            out = os.path.join(sys.argv[3], p.replace('/', os.sep)); os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'wb').write(m.data(i))
        print(len(m.files), '개 →', sys.argv[3])


def rebuild(src, repl, align=0x800):
    """repl = {경로: 새 자료} → 바뀐 자료는 끝에 붙이고(맞춤 0x800), 같은 위치를 가리키던 항목(예: Japanese = English)도 모두 새 자리로.
    항목 해시 = (crc32(«\\경로» 소문자)^FFFFFFFF) << 32 | crc32(자료)^FFFFFFFF  (12-17 실측)"""
    import zlib
    m = Mgf(src); d = bytearray(m.d); fo = struct.unpack_from('<I', d, 0x14)[0]
    byoff = {}
    for i, f in enumerate(m.files): byoff.setdefault(f[5], []).append(i)
    rev = {p: i for i, p in m.paths.items()}
    for p, new in repl.items():
        i = rev[p]; old = m.files[i][5]
        d += b'\0' * (-len(d) % align); no = len(d); d += new
        lo = zlib.crc32(new) ^ 0xFFFFFFFF
        for j in byoff[old]:
            a, node, t, h, s, o = m.files[j]
            struct.pack_into('<3I Q 2I', d, fo + 28 * j, a, node, t, (h & ~0xFFFFFFFF) | lo, len(new), no)
    d += b'\0' * (-len(d) % align)
    return bytes(d)
