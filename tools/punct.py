# -*- coding: utf-8 -*-
r"""부호 뒤 공백 지우기(전프로젝트 규칙) — 한글 줄만, 조사 짝 괄호 «을(를)·와(과)·이(가)…» 뒤 공백은 보호"""
import re
P = re.compile(r'([,.!?;:…~)\]」』])[ 　]+')
JOSA = re.compile(r'\((?:을|를|이|가|은|는|과|와|으로|로|이랑|랑)\)$')


def strip(t):
    if not re.search('[가-힣]', t): return t
    t = re.sub(r'\.{3,}', '…', t)                    # ★«...» → «…» 한 글자(부호 폭 넓힘 때 점 사이가 벌어지지 않게, 12-17)
    return P.sub(lambda m: m.group(1) if not (m.group(1) == ')' and JOSA.search(t[:m.start() + 1])) else m.group(0), t)


if __name__ == '__main__':
    for s in ('좋아, 대위. 나쁜 소식', '<%s>을(를) 불러올 수 없습니다. A를 눌러', 'Okay, Captain.'): print(repr(strip(s)))
