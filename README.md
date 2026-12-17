# 맥어썰트 (MechAssault, Xbox USA/Europe판) 한글 패치

MechAssault(Xbox)의 시험 단계 한글 패치입니다. 배포 묶음(xdelta)은 릴리즈에 있습니다.

- 적용 대상: MechAssault (USA, Europe) (En,Fr,De).xiso.iso
- 원본 md5: `5447C4D3A0FE3911E0466C5BDD2900E1`

## 방식

- 글: `text.mgf` 묶음 안 영어 글(FrontEnd·Persistent mgText)을 한글로 바꾸고, 글꼴 5종(mgFont)의 그림 장을 넓혀 한글 음절을 넣습니다.
- 무전 자막: 원래 자막이 없어서 실행 파일에 훅을 넣었습니다. 음성 스트림을 여는 함수(Stream::Open)에서 어느 음성인지 알아내고,
  모든 그리기 루프가 지나는 자리에서 경과 시간에 맞는 쪽을 게임 글꼴로 찍습니다. 스트림 재생·멈춤 깃발을 보고 자막을 지우거나 시계를 멈춥니다.
- 동영상: Bink 동영상 5편(NTSC·PAL)에 자막을 구워 다시 만들고, 소리 4트랙은 원래 구성대로 넣습니다.

## 폴더

- `data/` — 한글 글(`frontend_kr.tsv`·`persistent_kr.tsv`)·무전(`radio_kr.tsv` → `subs_ko.tsv`)·동영상(`movie_kr.tsv`)·용어(`glossary.md`)
- `tools/` — 묶음(`mgf.py`·`zmgf.py`)·글(`mgtext.py`)·글꼴(`mkfont.py`)·자막 배치(`layout.py`)·훅(`build_xbe.py`)·동영상(`movsub.py`)·디스크(`xiso.py`·`build_iso.py`)·배포(`make_dist.py`)
- `docs/` — 조사·작업 기록

빌드: `build_text.py` → `layout.py` → `build_xbe.py ko` → (`movsub.py`) → `build_iso.py <원본> <출력>`

원본 게임 데이터(디스크·글·음성·영상)와 글꼴 파일은 들어 있지 않습니다.
