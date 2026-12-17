# -*- coding: utf-8 -*-
r"""음성 받아쓰기 (2026-12-16, 크림슨 스카이 asr.py 옮김) — 이어하기 됨
  C:\claude\utils\whisper-venv\Scripts\python.exe tools/asr.py → work/asr.json {이름: {dur, seg: [[시작, 끝, 글, logprob, no_speech]…]}}"""
import os, json, glob, wave, sys, numpy as np
from faster_whisper import WhisperModel
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, OUTN = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ('voice16/*.wav', 'asr.json')   # 동영상: tools/asr.py "movie16/*_t1.wav" asr_movie.json (가운데 트랙)
OUT = os.path.join(ROOT, 'work', OUTN)
R = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
m = WhisperModel('large-v3', device='cuda', compute_type='float16')
fs = sorted(glob.glob(os.path.join(ROOT, 'work', SRC)))
for i, p in enumerate(fs):
    k = os.path.basename(p)[:-4]
    if k in R: continue
    w = wave.open(p); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    s, _ = m.transcribe(a, language='en', beam_size=5, condition_on_previous_text=False, word_timestamps=True)
    R[k] = dict(dur=len(a) / 16000, seg=[[x.start, x.end, x.text.strip(), x.avg_logprob, x.no_speech_prob] for x in s])
    if i % 20 == 0: json.dump(R, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0); print(i, len(fs), flush=True)
json.dump(R, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0); print('끝', len(R))
