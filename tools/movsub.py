# -*- coding: utf-8 -*-
r"""동영상 자막 굽기 (2026-12-17, 심슨 GC movsub.py 바탕) — docs §16
  data/movie_kr.tsv → work/movies/subs/<이름>.ass → 자막 구운 AVI(+앞 스테레오 트랙 0) → RAD Binkc /V100 →
  Binkmix 로 트랙 1(가운데 모노)·2(저음 모노)·3(뒤 스테레오) 붙임 → work/movies/out/<지역>/<이름>.bik
  · 원본 = work/iso/Movie/<NTSC|PAL>/English/<이름>.bik (소리 4트랙 ID 0~3, 48 kHz)
  · 검사: 프레임 ±2 · 해상도 · 트랙 수·ID·깃발 같아야 함
  ⛔ RAD: Git Bash 는 /V100 을 경로로 바꿈 → 파이썬 subprocess 목록으로 / 출력은 .bik / 창이 안 닫힘 → 크기 안정 12초면 끝으로 보고 죽임
  python tools/movsub.py [이름…] [--region NTSC|PAL]"""
import os, re, shutil, struct, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools')); import punct
FF = r'C:\claude\utils\ffmpeg-9.0.1-essentials_build\bin\ffmpeg.exe'
RAD = r'C:\Program Files (x86)\RADVideo\radvideo64.exe'
FONT = r'C:\Windows\Fonts\malgunbd.ttf'
MOVIES = ['MAOpCin', 'Dropship_Crash', 'Grassland_Ambush', 'Wasteland_Tease', 'MAendCin']
BASE = os.path.join(ROOT, 'work', 'movies'); SUBS = os.path.join(BASE, 'subs')
PUNCT_SP = re.compile(r'([,.!?;:…~)\]」』])[ \u3000]+')


def info(p):
    d = open(p, 'rb').read(0x80); fr, lf = struct.unpack_from('<II', d, 8); w, h, num, den, fl, ntr = struct.unpack_from('<6I', d, 20)
    q = 44 + 4 * ntr; rf = [struct.unpack_from('<HH', d, q + 4 * i) for i in range(ntr)]; ids = struct.unpack_from('<%dI' % ntr, d, q + 4 * ntr)
    return dict(frames=fr, maxf=lf, w=w, h=h, fps=num / den, ntr=ntr, tracks=list(zip([r for r, f in rf], [f for r, f in rf], ids)))


def ass(name):
    def ts(t): return '%d:%02d:%05.2f' % (t // 3600, t % 3600 // 60, t % 60)
    L = []
    for l in open(os.path.join(ROOT, 'data', 'movie_kr.tsv'), encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        n, a, b, t = l.rstrip('\n').split('\t')
        if n != name: continue
        t = punct.strip(t).replace('/', r'\N')
        t = re.sub(r'([,.!?:;])(?=[^\s,.!?:;…\\])', r'{\\fsp4}\1{\\fsp0}', t)   # ★부호 오른쪽 여백(게임 글꼴과 같은 공백 0.6배, 12-17) — 줄 끝·연속 부호·\N 앞은 안 줌
        L.append('Dialogue: 0,%s,%s,K,,0,0,0,,%s' % (ts(float(a)), ts(float(b)), t))
    head = ('[Script Info]\nScriptType: v4.00+\nPlayResX: 640\nPlayResY: 480\nWrapStyle: 2\n\n[V4+ Styles]\n'
            'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n'
            'Style: K,Malgun Gothic,24,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,2,20,20,22,1\n\n'
            '[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n')
    open(os.path.join(SUBS, name + '.ass'), 'w', encoding='utf-8-sig').write(head + '\n'.join(L) + '\n'); return len(L)


def rad(args, out, settle=4):
    for q in (out,):
        if os.path.exists(q): os.remove(q)
    p = subprocess.Popen([RAD] + args)
    for _ in range(300):
        if os.path.exists(out) and os.path.getsize(out) > 0: break
        time.sleep(1)
    else:
        p.kill(); raise SystemExit('⛔ RAD 가 출력을 안 만듦: %r' % args)
    last, still = -1, 0
    while still < settle:
        time.sleep(3); cur = os.path.getsize(out); still = still + 1 if cur == last else 0; last = cur
    p.kill(); time.sleep(1)


def burn(name, region):
    src = os.path.join(ROOT, 'work', 'iso', 'Movie', region, 'English', name + '.bik'); I = info(src)
    tmp = os.path.join(BASE, 'tmp'); out = os.path.join(BASE, 'out', region)
    for d in (tmp, out, SUBS): os.makedirs(d, exist_ok=True)
    if not os.path.exists(os.path.join(SUBS, 'malgunbd.ttf')): shutil.copy(FONT, SUBS)
    n = ass(name); rate = int(os.path.getsize(src) / (I['frames'] / I['fps']))
    avi = os.path.join(tmp, name + '.avi')
    subprocess.run([FF, '-hide_banner', '-loglevel', 'error', '-y', '-i', src, '-vf', "subtitles=%s.ass:fontsdir=." % name,
                    '-c:v', 'rawvideo', '-pix_fmt', 'bgr24', '-frames:v', str(I['frames']), '-map', '0:v', '-map', '0:a:0',
                    '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2', avi], cwd=SUBS, check=True)
    for k, ch in ((1, 1), (2, 1), (3, 2)):
        subprocess.run([FF, '-hide_banner', '-loglevel', 'error', '-y', '-i', src, '-map', '0:a:%d' % k, '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', str(ch),
                        os.path.join(tmp, '%s_a%d.wav' % (name, k))], check=True)
    cur = os.path.join(tmp, name + '_t0.bik')
    rad(['Binkc', avi, cur, '/V100', '/D%d' % rate, '/M2.0', '/K30', '/T0', '/R48000', '/B16', '/C2', '/L4', '/#'], cur)
    for k in (1, 2, 3):
        nxt = os.path.join(tmp, '%s_t%d.bik' % (name, k))
        rad(['Binkmix', cur, os.path.join(tmp, '%s_a%d.wav' % (name, k)), nxt, '/T%d' % k, '/L4', '/#'], nxt, settle=3); cur = nxt
    dst = os.path.join(out, name + '.bik'); shutil.copy(cur, dst)
    O = info(dst); ok = abs(O['frames'] - I['frames']) <= 2 and (O['w'], O['h']) == (I['w'], I['h']) and O['tracks'] == I['tracks']
    print('%-5s %-17s 자막 %2d줄 · %d→%d 프레임 · 트랙 %s · %.1f→%.1f MB · %s' % (region, name, n, I['frames'], O['frames'], O['tracks'] == I['tracks'],
          os.path.getsize(src) / 1e6, os.path.getsize(dst) / 1e6, '✅' if ok else '⛔'), flush=True)
    assert ok, (I, O)
    for f in os.listdir(tmp):
        if f.startswith(name): os.remove(os.path.join(tmp, f))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    names = [a for a in sys.argv[1:] if not a.startswith('--')] or MOVIES
    regs = [sys.argv[sys.argv.index('--region') + 1]] if '--region' in sys.argv else ['NTSC', 'PAL']
    for r in regs:
        for n in names: burn(n, r)
