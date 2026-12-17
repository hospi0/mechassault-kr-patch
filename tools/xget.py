# -*- coding: utf-8 -*-
r"""원본 xiso 에서 파일 꺼내기 — python tools/xget.py 이름… → work/iso/<이름>"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import xiso
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = r'C:\claude\roms\xbox\MechAssault\MechAssault (USA, Europe) (En,Fr,De).xiso.iso'   # md5 5447C4D3…
if __name__ == '__main__':
    fs = xiso.Xiso(SRC).files(); f = open(SRC, 'rb')
    for n in sys.argv[1:]:
        o, s = fs[n]; f.seek(o); out = os.path.join(ROOT, 'work', 'iso', n)
        os.makedirs(os.path.dirname(out), exist_ok=True); open(out, 'wb').write(f.read(s)); print(n, s)
