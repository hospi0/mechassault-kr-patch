# -*- coding: utf-8 -*-
r"""d1Bank(소리 묶음) 풀기 (2026-12-16)
  머리: '\x01\x021d' · +8 항목 수 · +0x18 데이터 시작 · 항목표 +0x20, 48 B:
    u32 이름 해시 · u32 위치 · u32 ? · u32 ? · u32 크기 · 8 B 0 · WAVEFORMATEX 20 B(0x69 = Xbox ADPCM 36 B 블록)
  python tools/d1bank.py <d1Bank> <출력 폴더>  → <해시>.wav (ffmpeg 로 16bit PCM)"""
import os, struct, subprocess, sys


def entries(d):
    n = struct.unpack_from('<I', d, 8)[0]
    for i in range(n):
        h, o, a, b, s = struct.unpack_from('<5I', d, 0x20 + 48 * i)
        yield i, h, o, s, d[0x20 + 48 * i + 28:0x20 + 48 * i + 48], a, b


def riff(wfx, data):
    fmt = wfx[:18] if len(wfx) >= 18 else wfx
    return b'RIFF' + struct.pack('<I', 4 + 8 + len(wfx) + 8 + len(data)) + b'WAVEfmt ' + struct.pack('<I', len(wfx)) + wfx + b'data' + struct.pack('<I', len(data)) + data


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    only = set(int(x) for x in sys.argv[3:])
    for i, h, o, s, wfx, a, b in entries(d):
        if only and i not in only: continue
        raw = os.path.join(out, '%03d_%08X.raw.wav' % (i, h)); open(raw, 'wb').write(riff(wfx, d[o:o + s]))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, os.path.join(out, '%03d_%08X.wav' % (i, h))], check=True); os.remove(raw)
