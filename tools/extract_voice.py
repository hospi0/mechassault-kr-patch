# -*- coding: utf-8 -*-
r"""영어 대사 음성 꺼내기 (2026-12-16) — SFX_English.d1Bank 항목 해시 = crc32(소문자 경로) ^ 0xFFFFFFFF
  이름은 common.mgf Sound/SFX.cbx 의 \Sound\Voice\English\*.wav 경로 → work/voice/<이름>.wav(원래 22 kHz) + work/voice16/<이름>.wav(받아쓰기용 16 kHz)
  python tools/extract_voice.py"""
import os, re, struct, subprocess, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import d1bank
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FF = r'C:\claude\utils\ffmpeg-9.0.1-essentials_build\bin\ffmpeg.exe'


def names():
    cbx = open(os.path.join(ROOT, 'work', 'common', 'Sound', 'SFX.cbx'), 'rb').read()
    P = sorted(set(s.decode() for s in re.findall(rb'\\Sound\\[\x20-\x7e]+\.wav', cbx)))
    return {zlib.crc32(p.lower().encode()) ^ 0xFFFFFFFF: p for p in P}


if __name__ == '__main__':
    N = names(); d = open(os.path.join(ROOT, 'work', 'iso', 'Audio', 'SFX_English.d1Bank'), 'rb').read()
    for k in ('voice', 'voice16'): os.makedirs(os.path.join(ROOT, 'work', k), exist_ok=True)
    got = 0; other = []
    for i, h, o, s, wfx, a, b in d1bank.entries(d):
        p = N.get(h)
        if p and '\\Voice\\' not in p: other.append((i, '%08X' % h, p)); continue
        if not p: other.append((i, '%08X' % h, None))
        nm = p.split('\\')[-1][:-4] if p else '_%03d_%08X' % (i, h)       # 이름 모를 항목(3~20번)도 꺼냄
        raw = os.path.join(ROOT, 'work', nm + '.raw.wav')
        open(raw, 'wb').write(d1bank.riff(wfx, d[o:o + s]))
        subprocess.run([FF, '-v', 'error', '-y', '-i', raw, os.path.join(ROOT, 'work', 'voice', nm + '.wav')], check=True)
        subprocess.run([FF, '-v', 'error', '-y', '-i', raw, '-ar', '16000', '-ac', '1', os.path.join(ROOT, 'work', 'voice16', nm + '.wav')], check=True)
        os.remove(raw); got += 1
    print('음성', got, '개 · 음성 아닌 항목', len(other))
    for x in other: print('  ', x)
