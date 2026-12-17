# -*- coding: utf-8 -*-
r"""무전 자막 훅이 든 default.xbe 만들기 (2026-12-16, 크림슨 스카이 build_xbe 옮김) — docs §9~11

  훅 두 곳
  · Stream::Open 0x32610 입구(56 8B F1 F6 46 08 01): 인자 (위치 [esp+8], 크기 [esp+0xC]) 를 자막 표에서 찾으면
    지금 무전 = 그 항목, 시작 시각 = KeTickCount(가져오기 칸 0x2E7E24 → 변수, ms). 원래 명령 세 개 하고 0x32617 로.
  · 주 루프 0x146F4 «call 0x12190»(버전 글 찍기, BeginScene 뒤·EndScene 앞) → 우리 함수: 원래 것 부르고
    경과 ms 에 맞는 쪽을 기본 글꼴([[0x384978]+0x54], ArialReg20)로 0x7B2F0(x, y, 글꼴, 글) — 가운데 정렬은 0x7AD70(글꼴, 글) 폭.
  · 새 구역 .krsub: XBE 머리 0xF64 뒤 빈칸에 이름, XON_RD 와 .data1 을 합쳐 빈 구역 항목 하나 만듦(크림슨과 같은 수법)

  입력 data/subs_<언어>.tsv: 이름<TAB>시작ms-끝ms:첫 줄/둘째 줄|…
  python tools/build_xbe.py [en|ko] → work/build/default.xbe
"""
import sys, os, struct, hashlib, zlib, re
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import punct
import d1bank
BASE = 0x10000; NEWVA = int(os.environ.get('KR_VA', '0x53B000'), 16)
OPEN, OPEN_RET = 0x32610, 0x32617
FRAME, FRAME_RET = 0x48960, 0x48966        # ★그리기 루프 7곳(메뉴 0x14570·미션 0x12FE0·컷신 0x148F0·0x158C0·0x85000·0xCC840·0xDDD90)이 모두 Present 바로 앞에서 부름
LANGSEL = 0x201190
MENU_RA = 0x14713                           # 메뉴·브리핑 루프에서 부를 때의 반환 주소 → 메뉴 위치, 나머지는 게임 위치 (12-17 2차 실기: 컷신 루프 0x148F0 은 앞 두 훅을 안 지남)
DRAWSTR, STRW = 0x7B2F0, 0x7AD70
GAME, KTC = 0x384978, 0x2E7E24
SCR_W = 640
Y_MENU = (432, 454, 447)    # 두 줄 Y1·Y2, 한 줄 Y — 브리핑 단추 줄(y 417~430) 아래 (12-17 하스피 스샷 실측, 높이 23)
Y_GAME = (406, 430, 418)    # 게임 중: 아래 검은 띠(y 384~) 안
P = lambda b, o: struct.unpack_from('<I', b, o)[0]
PUNCT_SP = re.compile(r'([,.!?;:…~)\]」』])[ \u3000]+')


def keys():
    """음성 이름 → (묶음 안 위치, 크기) — Stream::Open 인자와 같은 값"""
    cbx = open(os.path.join(ROOT, 'work', 'common', 'Sound', 'SFX.cbx'), 'rb').read()
    names = {zlib.crc32(p.lower().encode()) ^ 0xFFFFFFFF: p.split('\\')[-1][:-4] for p in set(s.decode() for s in re.findall(rb'\\Sound\\Voice\\English\\[\x20-\x7e]+\.wav', cbx))}
    d = open(os.path.join(ROOT, 'work', 'iso', 'Audio', 'SFX_English.d1Bank'), 'rb').read(); out = {}
    for i, h, o, s, w, a, b in d1bank.entries(d):
        out[names.get(h, '_%03d_%08X' % (i, h))] = (o, s)
    return out


def load(lang):
    L = []
    for l in open(os.path.join(ROOT, 'data', 'subs_%s.tsv' % lang), encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        n, pg = l.rstrip('\n').split('\t')[:2]; pages = []
        for p in pg.split('|'):
            t, txt = p.split(':', 1); a, b = (int(x) for x in t.split('-'))
            txt = punct.strip(txt)     # ★전프로젝트 규칙: 문장부호 뒤 공백은 빌더에서 지움(한글 줄만, 조사 괄호 보호)
            z = txt.split('/'); assert len(z) <= 2, l
            pages.append((a, b, z))
        L.append((n, pages))
    return L


def section(lang):
    ks = Ks(KS_ARCH_X86, KS_MODE_32); K = keys(); L = load(lang)
    V = NEWVA; CUR, T0, YA, YB, YC, OBJ, KOFF, PREV = V, V + 4, V + 8, V + 12, V + 16, V + 20, V + 24, V + 28; CODE = 0x500
    TAB = V + CODE; pool = bytearray(); tab = bytearray(); p0 = TAB + 12 * (len(L) + 1); seen = {}
    for n, pages in L:
        o, s = K[n]; e = struct.pack('<HH', len(pages), 0)
        for a, b, z in pages:
            q1 = z[0].encode('utf-16-le') + b'\0\0'; q2 = (z[1].encode('utf-16-le') + b'\0\0') if len(z) > 1 else b''
            q = q1 + q2; q += b'\0' * (-len(q) % 4)
            e += struct.pack('<IIHH', a, b, len(q), len(q1) if q2 else 0) + q          # 시작ms, 끝ms, 글 길이, 둘째 줄 자리(0 없음), 글
        if e not in seen: seen[e] = p0 + len(pool); pool += e
        tab += struct.pack('<III', o, s, seen[e])
    tab += b'\0' * 12
    k_open = f"""
 pushal
 mov eax, [esp+0x28]
 mov edx, [esp+0x2c]
 mov esi, {TAB}
L_find:
 mov ecx, [esi+8]
 test ecx, ecx
 jz L_no
 cmp eax, [esi]
 jne L_next
 cmp edx, [esi+4]
 jne L_next
 mov ebx, [{KTC}]
 mov ebx, [ebx]
 mov [{T0}], ebx
 mov [{PREV}], ebx
 mov [{CUR}], ecx
 mov ebx, [esp+0x18]
 mov [{OBJ}], ebx
 mov [{KOFF}], eax
 jmp L_no
L_next:
 add esi, 12
 jmp L_find
L_no:
 popal
 push esi
 mov esi, ecx
 test byte ptr [esi+8], 1
 push {OPEN_RET}
 ret
"""
    k_frame = f"""
 pushal
 cmp dword ptr [esp+0x20], {MENU_RA}
 jne F_game
 mov dword ptr [{YA}], {Y_MENU[0]}
 mov dword ptr [{YB}], {Y_MENU[1]}
 mov dword ptr [{YC}], {Y_MENU[2]}
 jmp F_draw
F_game:
 mov dword ptr [{YA}], {Y_GAME[0]}
 mov dword ptr [{YB}], {Y_GAME[1]}
 mov dword ptr [{YC}], {Y_GAME[2]}
F_draw:
 mov eax, {V + 0x300}
 call eax
 popal
 push esi
 mov esi, ecx
 lea ecx, [esi+0x28]
 push {FRAME_RET}
 ret
"""
    k_draw = f"""
 pushal
 mov esi, [{CUR}]
 test esi, esi
 jz D_end
 mov eax, [{GAME}]
 test eax, eax
 jz D_end
 mov ebp, [eax+0x54]
 test ebp, ebp
 jz D_end
 mov eax, [{KTC}]
 mov eax, [eax]
 mov edx, [{OBJ}]
 test dword ptr [edx+8], 0x40
 jz D_run
 mov ecx, eax
 sub ecx, [{PREV}]
 add [{T0}], ecx
D_run:
 mov [{PREV}], eax
 sub eax, [{T0}]
 cmp eax, 500
 jb D_live
 mov edx, [{OBJ}]
 test dword ptr [edx+8], 0x1000
 jz D_kill
 mov ecx, [edx+0x24]
 cmp ecx, [{KOFF}]
 jne D_kill
D_live:
 movzx ecx, word ptr [esi]
 lea edi, [esi+4]
 xor ebx, ebx
D_page:
 test ecx, ecx
 jz D_done
 cmp [edi+4], ebx
 jbe D_max
 mov ebx, [edi+4]
D_max:
 cmp eax, [edi]
 jb D_skip
 cmp eax, [edi+4]
 jae D_skip
 push eax
 push ecx
 movzx edx, word ptr [edi+10]
 test edx, edx
 jz D_one
 lea esi, [edi+12]
 push dword ptr [{YA}]
 call D_line
 add esp, 4
 movzx edx, word ptr [edi+10]
 lea esi, [edi+edx+12]
 push dword ptr [{YB}]
 call D_line
 add esp, 4
 jmp D_drawn
D_one:
 lea esi, [edi+12]
 push dword ptr [{YC}]
 call D_line
 add esp, 4
D_drawn:
 pop ecx
 pop eax
D_skip:
 movzx edx, word ptr [edi+8]
 lea edi, [edi+edx+12]
 dec ecx
 jmp D_page
D_done:
 cmp eax, ebx
 jb D_end
D_kill:
 mov dword ptr [{CUR}], 0
D_end:
 popal
 ret
D_line:
 push esi
 push ebp
 mov eax, {STRW}
 call eax
 add esp, 8
 mov edx, {SCR_W}
 sub edx, eax
 sar edx, 1
 push esi
 push ebp
 push dword ptr [esp+0xc]
 push edx
 mov eax, {DRAWSTR}
 call eax
 add esp, 16
 ret
"""
    b = bytearray(CODE); R = []
    for a, s in ((0x40, k_open), (0x100, k_frame), (0x300, k_draw)):     # k_draw 는 0x300 고정(call 로 부름)
        c = bytes(ks.asm(s, V + a)[0]); assert c == bytes(ks.asm(s, V + a)[0]), '어셈블 결과가 매번 다름'
        assert a + len(c) <= {0x40: 0x100, 0x100: 0x300, 0x300: CODE}[a], ('코드 자리 넘침', hex(a))
        b[a:a + len(c)] = c; R.append(V + a)
    b += tab + pool; b += b'\0' * (-len(b) % 0x1000)
    print('자막', len(L), '줄 · 글 묶음', len(pool), 'B · 구역', hex(len(b)))
    return bytes(b), R


def build(src, lang):
    b = bytearray(src); hp = P(b, 0x120) - BASE; n = P(b, 0x11C); E = {}
    for k in range(n):
        o = hp + 0x38 * k; nm = P(b, o + 0x14) - BASE; E.setdefault(bytes(b[nm:b.index(0, nm)]).decode(), o)

    def sec(o, fl, va, vs, raw):
        ra = len(b) + (-len(b) % 0x1000); b.extend(b'\0' * (ra - len(b))); b.extend(raw)
        struct.pack_into('<5I', b, o, fl, va, vs, ra, len(raw))
        b[o + 0x24:o + 0x38] = hashlib.sha1(struct.pack('<I', len(raw)) + raw).digest()
    x, y = E['XON_RD'], E['.data1']; xv, yv = P(b, x + 4), P(b, y + 4)
    assert xv + P(b, x + 8) <= yv and P(b, x) == 6 and P(b, y) == 7
    img = bytearray(yv + P(b, y + 8) - xv)
    img[:P(b, x + 16)] = b[P(b, x + 12):P(b, x + 12) + P(b, x + 16)]
    img[yv - xv:yv - xv + P(b, y + 16)] = b[P(b, y + 12):P(b, y + 12) + P(b, y + 16)]
    sec(x, 7, xv, len(img), bytes(img))
    s, (k_open, k_frame, k_draw) = section(lang); sec(y, 7, NEWVA, len(s), s)
    hs = P(b, 0x108); assert hs == 0xF64 and not any(b[0xF64:0x1000])
    b[0xF68:0xF6F] = b'.krsub\0'; struct.pack_into('<IIII', b, y + 0x14, BASE + 0xF68, 0, BASE + 0xF64, BASE + 0xF66)
    struct.pack_into('<I', b, 0x108, 0xF70)
    assert NEWVA >= BASE + P(b, 0x10C); struct.pack_into('<I', b, 0x10C, NEWVA + len(s) - BASE)
    t = E['.text']; f = P(b, t + 12) - P(b, t + 4)
    o = OPEN + f; assert b[o:o + 7] == bytes.fromhex('568bf1f6460801')
    b[o:o + 7] = b'\xe9' + struct.pack('<i', k_open - OPEN - 5) + b'\x90\x90'
    o = FRAME + f; assert b[o:o + 6] == bytes.fromhex('568bf18d4e28')
    b[o:o + 6] = b'\xe9' + struct.pack('<i', k_frame - FRAME - 5) + b'\x90'
    # ★언어 고르기 0x201190 → 항상 1(영어 = 한글 자리). 일본·아시아 본체 + 영어 아닌 언어면 한글을 안 넣은 Japanese 폴더를 읽던 문제(docs §18)
    o = LANGSEL + f; assert b[o:o + 7] == bytes.fromhex('5657e839ffffff')
    b[o:o + 6] = bytes.fromhex('b801000000c3')
    raw = bytes(b[P(b, t + 12):P(b, t + 12) + P(b, t + 16)]); b[t + 0x24:t + 0x38] = hashlib.sha1(struct.pack('<I', len(raw)) + raw).digest()
    return bytes(b)


if __name__ == '__main__':
    lang = sys.argv[1] if len(sys.argv) > 1 else 'en'
    out = build(open(os.path.join(ROOT, 'work', 'iso', 'default.xbe'), 'rb').read(), lang)
    os.makedirs(os.path.join(ROOT, 'work', 'build'), exist_ok=True)
    open(os.path.join(ROOT, 'work', 'build', os.environ.get('KR_OUT', 'default.xbe')), 'wb').write(out); print('실행 파일', hex(len(out)), hashlib.md5(out).hexdigest())
