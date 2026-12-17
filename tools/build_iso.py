# -*- coding: utf-8 -*-
"""원본 XISO 사본에 바뀐 파일들을 끝에 붙이고 폴더 항목(시작 섹터·크기)만 고침 (12-17: 하위 폴더 파일까지)
  build_iso.py <원본> <출력> — 있는 것만: work/build/default.xbe · work/build/text.mgf · work/movies/out/<NTSC|PAL>/<이름>.bik"""
import sys, os, struct, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xiso import Xiso, entry_offsets
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = lambda *p: os.path.join(ROOT, 'work', *p)
REPL = [('default.xbe', W('build', 'default.xbe'), W('iso', 'default.xbe')), ('text.mgf', W('build', 'text.mgf'), W('iso', 'text.mgf'))]
for r in ('NTSC', 'PAL'):
    for n in ('MAOpCin', 'Dropship_Crash', 'Grassland_Ambush', 'Wasteland_Tease', 'MAendCin'):
        REPL.append(('Movie\\%s\\English\\%s.bik' % (r, n), W('movies', 'out', r, n + '.bik'), W('iso', 'Movie', r, 'English', n + '.bik')))
src, dst = sys.argv[1:3]; assert os.path.abspath(src) != os.path.abspath(dst)
x = Xiso(src); E = entry_offsets(x); F = x.files()
size = os.path.getsize(src); assert size % 2048 == 0
shutil.copyfile(src, dst); end = size; done = []
with open(dst, 'r+b') as f:
    for path, newp, oldp in REPL:
        if not os.path.exists(newp): continue
        new = open(newp, 'rb').read(); old = open(oldp, 'rb').read()
        eo = E[path]; o, n = F[path]; x.f.seek(o); assert n == len(old) and x.f.read(n) == old, ('원본이 다름', path)
        f.seek(end); f.write(new + b'\0' * (-len(new) % 2048))
        f.seek(eo + 4); f.write(struct.pack('<II', end // 2048, len(new)))
        end += len(new) + (-len(new) % 2048); done.append((path, new))
a, b = Xiso(src).files(), Xiso(dst).files()
assert a.keys() == b.keys(); print('위치·크기 바뀐 파일', len([k for k in a if a[k] != b[k]]), [k.split('\\')[-1] for k in a if a[k] != b[k]], '전체', len(a))
with open(dst, 'rb') as f:
    for path, new in done:
        o, n = b[path]; f.seek(o); assert f.read(n) == new, path
print('검산 통과', os.path.getsize(dst))
