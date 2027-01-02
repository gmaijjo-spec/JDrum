#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""JDrum 독립 PWA(GitHub Pages) 빌더 — https://gmaijjo-spec.github.io/jdrum/

입력
  work/abcdrump-miniapp/songs.json                       (ABC채널 643곡 수집 목록, rank 1~643)
  work/abcdrump-miniapp/assets/songs-data.js             (오늘의 아카이브 원본 — 복사해서 씀)
  work/abcdrump-miniapp/data/channels_full.json          (인기 채널 6곳 롱폼 5,648편)
  work/abcdrump-miniapp/data/pad_videos.json             (패드 연습 유튜브 196편)
  work/abcdrump-miniapp/assets/scores/*.webp             (채보 악보 이미지 — 복사해서 씀)
  work/jdrum-pwa/src/{template.html,app.css,app.js}      (화면 원본)
출력
  work/jdrum-pwa/index.html                              (독립 PWA 1장 — GitHub Pages 루트)
  work/jdrum-pwa/{songs-data.js,channels-data.js,pad-data.js}
  work/jdrum-pwa/scores/*.webp
  work/jdrum-pwa/songs_backlog.json

피클 미니앱과 다른 점(PWA)
  · 링크 한도(서로 다른 a[href] 100개)가 없다 → 6,487곡·편 전부가 진짜 <a href="https://youtu.be/{id}" target="_blank" rel="noopener">.
  · prompt: 버튼·하단 시트 없음. 행 자체의 원탭 유튜브 열기 + 연습 상태(연습 중/완곡) + 채보 완료 곡의 PDF ✓ 악보 보기.
  · 유료 악보 구매 링크 없음. 구글 드라이브 PDF 링크는 🔒 회원 전용 모달 안의 '🔑 관리자 PDF 열기' 하나뿐이며,
    드라이브 폴더 자체가 비공개(소유자 전용)라 소유자 구글 계정으로 로그인한 사람만 열 수 있다(drive_links.json).
  · 표기: 'JDrum · JDrum 연습실' (2027-01-01 브랜드 분리 — 드럼 관련은 JDrum만, '존스뮤직라이브카페'는 2층 라이브카페 전용). '다나존스' 금지. 개인 전화번호·이메일·키 없음.
"""
import datetime
import html
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path("/workspace")
WORK = ROOT / "work" / "jdrum-pwa"                 # PWA 저장소 루트 (git root = GitHub Pages root)
SRC_MINI = ROOT / "work" / "abcdrump-miniapp"
# 2027-01-01 19:00: 피클 미니앱 폴더(80파일 한도)에는 런처 index.html 만 두고,
# songs-data.js·scores/*.webp 원본은 work/abcdrump-miniapp/assets/ 로 분리했다.
SRC_MINI_APP = ROOT / "work" / "abcdrump-miniapp" / "assets"
SONGS_JSON = SRC_MINI / "songs.json"
SONGS_DATA_JS = WORK / "songs-data.js"             # mini-apps/abcdrum-practice/songs-data.js 에서 복사
TEMPLATE = WORK / "src" / "template.html"
CSS = WORK / "src" / "app.css"
APPJS = WORK / "src" / "app.js"
DRIVE_LINKS_FILE = WORK / "drive_links.json"  # video_id → 비공개 드라이브 PDF fileId (소유자 전용)
OUT_HTML = WORK / "index.html"
OUT_BACKLOG = WORK / "songs_backlog.json"
SCORES_DIR = WORK / "scores"
SCORES_SRC_DIR = SRC_MINI_APP / "scores"
ORIG_SAMPLE_DIR = ROOT / "work" / "jdrum-orig-samples"   # JDrum 연습실 오리지널 연습곡 3종 (저작권 0%)

VOL_SIZE = 92                 # 권당 곡 수 (1~6권 92곡, 7권 91곡)
FILL_BOOK_URL = "https://www.rittor-music.co.jp/r/3122217112/0/"  # 《드럼 필인 대사전 413 New Edition》 공식 YouTube 재생목록 95편
PAD_REF_URL = "https://youtu.be/47adS7JIj4c"  # 패드 연습 참고 영상: Sight Read Drums — Snare rhythm workout (0:29)
# ── 패드 연습 유튜브 영상 196편 (data/pad_videos.json → pad-data.js) ──
PAD_VIDEOS_JSON = SRC_MINI / "data" / "pad_videos.json"
OUT_PAD_JS = WORK / "pad-data.js"
PAD_VIDEOS_TOTAL = 196
PAD_GRADE_EXPECTED = {"exact_workout": 126, "playalong_rudiment": 23, "structured_lesson": 47}
PAD_LANG_EXPECTED = {"KO": 37, "EN": 98, "JA": 25}   # 나머지 36편(ES·FR·ZH·DE·IT·PT)은 앱에서 '기타'
PAD_CAT_EXPECTED = {"rhythm_reading": 61, "rudiment": 55, "speed_endurance": 35, "warm_up": 27, "accent_flam": 18}

GENRE_CLASS = {"가요": "g-kayo", "트로트": "g-trot", "팝·록": "g-pop"}
RHYTHM_SHORT = {
    "beat8": "8비트 기본",
    "beat8_sync": "싱코 8비트",
    "ballad16": "16비트 발라드",
    "slowrock": "슬로우락",
    "shuffle": "셔플",
    "trot": "트로트 8비트",
    "disco": "디스코",
    "bossa": "보사노바",
    "rumba": "룸바",
    "fill8_16": "16분음표 필인",
}
REQUIRED_ARCHIVE_FIELDS = ["id", "title", "artist", "genre", "url", "added_date", "rhythm_key", "bpm_est", "tip"]

# ── 무료 맛보기: JDrum 연습실 오리지널 연습곡 3종 (2027-01-01 사용자 결정 · 저작권 리스크 0%) ──
# 2026-12-31 밤 공개 정책으로 기성곡 3곡(빗속에서·Ob-La-Di, Ob-La-Da·서울의 달)을 맛보기로 열었는데,
# 2027-01-01 재오 님 결정으로 그 3곡도 공개에서 내려 **기성곡 채보 81곡 전원 '🔒 레슨·회원 전용'**으로 잠근다.
#   · 기성곡(TRANSCRIBED): PUBLIC_SAMPLE_IDS 는 빈 튜플 → 81/81 전부 JDRUM_LOCKED (이미지 경로 없음 · 제목/아티스트/쪽수만)
#     공개 scores/ 에서도 기성곡 webp 를 모두 지운다(직접 URL 404). 원본은 assets/scores·비공개 드라이브에 보존.
#   · 무료 맛보기    : 자체 제작 오리지널 연습곡 3종(ORIG_SAMPLES) → JDRUM_ORIG_SAMPLES 로 따로 내보낸다.
#     기성곡 채보 카운트(81곡·343쪽)와 섞지 않고 앱의 '무료 맛보기 · 오리지널 맛보기 3종' 섹션에 3장으로 보여 준다.
PUBLIC_SAMPLE_IDS = ()
ORIG_SAMPLES = [
    {"id": "sample_orig_01", "no": "01", "title": "기본 8비트 그루브 & 4마디 필인",
     "meta": "초급 · 4/4 · ♩=90 · 16마디", "level": "초급", "meter": "4/4", "bpm": "♩=90", "bars": 16,
     "pages": 1, "src": "scores/sample_orig_01.webp", "badge": "JDrum 연습실 오리지널"},
    {"id": "sample_orig_02", "no": "02", "title": "16비트 펑크 & 리듬 변형 연습",
     "meta": "중급 · 4/4 · ♩=100 · 16마디", "level": "중급", "meter": "4/4", "bpm": "♩=100", "bars": 16,
     "pages": 1, "src": "scores/sample_orig_02.webp", "badge": "JDrum 연습실 오리지널"},
    {"id": "sample_orig_03", "no": "03", "title": "12/8 슬로우 록 & 셔플 연습",
     "meta": "입문~중급 · 12/8 · ♩.=66 · 16마디", "level": "입문~중급", "meter": "12/8", "bpm": "♩.=66", "bars": 16,
     "pages": 1, "src": "scores/sample_orig_03.webp", "badge": "JDrum 연습실 오리지널"},
]

# 채보 완료 곡: video_id → 표기 정보 (green PDF ✓ → 인앱 악보 뷰어 모달).
# 매일 14:00 'JDrum 매일 5곡 전곡 채보 PDF' 작업은 여기 TRANSCRIBED에 곡을 더하고
# `python3 work/abcdrump-miniapp/make_scores.py`(scores/*.webp 생성) → `python3 work/abcdrump-miniapp/build_miniapp.py`
# → `mini-app update` 하면 된다.
#   · pages  : PDF 쪽 수 (= scores/{id}_p1..pN.webp 파일 수)
#   · prefix : 인앱 뷰어 이미지 경로 prefix (항상 "scores/{video_id}")
#   · pdf    : documents/drum-standard/ 의 원본 PDF (구글 드라이브 공유 폴더에도 업로드)
# 4odee6N7Ze0 은 643곡 재생목록(songs.json)에 없는 곡이라 목록이 아니라
# 아카이브 맨 위 'Long Train Runnin' 추천 채보' 카드(template.html)에서 PDF ✓ 로 표시된다.
TRANSCRIBED = {
    "4odee6N7Ze0": {
        "title": "Long Train Runnin' (Doobie Brothers); Drum cover by Sina",
        "artist": "sina-drums",
        "pdf": "documents/drum-standard/채보_LongTrainRunnin_4odee6N7Ze0_v2.0.pdf",
        "version": "v2.0 · 2026-12-28 · 전곡 완곡판 자체 편성 (악보 오버레이 없는 Sina 드럼커버 · A4 5쪽 · 100마디 · 9섹션 · 4마디 1줄 · ♩ = 116 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/4odee6N7Ze0",
    },
    # 1권 #1 (dLhU9HIj67w) — 사용자가 PDF 버튼을 눌러 채보 완료 (2026-12-27) → 전곡 완곡판 v2.0
    "dLhU9HIj67w": {
        "title": "Ob-La-Di, Ob-La-Da",
        "artist": "The Beatles",
        "pdf": "documents/drum-standard/채보_ObLaDiObLaDa_dLhU9HIj67w_v2.0.pdf",
        "version": "v2.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 수정판 · 전곡 완곡판 (A4 4쪽 · 71마디 · 7섹션 · 4마디 1줄 · ♩ = 112 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/dLhU9HIj67w",
    },
    # 1권 #2 (jwi9P5NL8rU) — 사용자가 PDF 버튼을 눌러 채보 완료 (2026-12-27) → 전곡 완곡판 v2.0
    "jwi9P5NL8rU": {
        "title": "사랑이 비를 맞아요",
        "artist": "배금성",
        "pdf": "documents/drum-standard/채보_사랑이비를맞아요_jwi9P5NL8rU_v2.0.pdf",
        "version": "v2.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 수정판 · 전곡 완곡판 (A4 2쪽 · 29마디 · 5섹션 · 4마디 1줄 · ♩ = 61 · 마디별 가사 큐)",
        "pages": 2,
        "prefix": "scores/jwi9P5NL8rU",
    },
    # ── 매일 5곡 전곡 채보 1회차 (2026-12-27, 1권 #3~#7) ──
    # 1권 #3 (XPsVfi_uJ-c) — 사랑했지만 · 김광석
    "XPsVfi_uJ-c": {
        "title": "사랑했지만",
        "artist": "김광석",
        "pdf": "documents/drum-standard/채보_사랑했지만_XPsVfi_uJ-c_v2.0.pdf",
        "version": "v2.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 수정판 · 전곡 완곡판 (A4 4쪽 · 14~80마디 · 6섹션 · 4마디 1줄 · ♩ = 74 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/XPsVfi_uJ-c",
    },
    # 1권 #4 (S9soXN5u-Dk) — 서울의 달 · 김건모
    "S9soXN5u-Dk": {
        "title": "서울의 달",
        "artist": "김건모",
        "pdf": "documents/drum-standard/채보_서울의달_S9soXN5u-Dk_v2.0.pdf",
        "version": "v2.0 · 2026-12-28 · 12/8 수정판 · 전곡 완곡판 (A4 4쪽 · 68마디 · 8섹션 · 4마디 1줄 · 12/8 · ♩. = 82 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/S9soXN5u-Dk",
    },
    # 1권 #5 (oXfl07kBv3w) — 나는 못난이 · 딕훼밀리 → v2.0 유튜브 대조 수정판 (2026-12-28)
    "oXfl07kBv3w": {
        "title": "나는 못난이",
        "artist": "딕훼밀리",
        "pdf": "documents/drum-standard/채보_나는못난이_oXfl07kBv3w_v2.0.pdf",
        "version": "v2.0 · 2026-12-28 · 유튜브 대조 수정판 · 전곡 완곡판 (A4 4쪽 · 68마디 · 8섹션 · 4마디 1줄 · ♩ = 118 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/oXfl07kBv3w",
    },
    # 1권 #6 (DfGmAqzeGyo) — You Give Love A Bad Name · Bonjovi → v2.0 유튜브 대조 수정판 (2026-12-28)
    "DfGmAqzeGyo": {
        "title": "You Give Love A Bad Name",
        "artist": "Bonjovi",
        "pdf": "documents/drum-standard/채보_YouGiveLoveABadName_DfGmAqzeGyo_v2.0.pdf",
        "version": "v2.0 · 2026-12-28 · 유튜브 대조 수정판 · 전곡 완곡판 (A4 5쪽 · 86마디 · 13섹션 · 4마디 1줄 · ♩ = 123 · 44마디 2/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/DfGmAqzeGyo",
    },
    # 1권 #7 (SMxbu_5U6S8) — 달빛 창가에서 · 도시아이들
    "SMxbu_5U6S8": {
        "title": "달빛 창가에서",
        "artist": "도시아이들",
        "pdf": "documents/drum-standard/채보_달빛창가에서_SMxbu_5U6S8_v2.0.pdf",
        "version": "v2.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 수정판 · 전곡 완곡판 (A4 4쪽 · 60마디 · 9섹션 · 4마디 1줄 · ♩ = 107 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/SMxbu_5U6S8",
    },
    # ── 매일 5곡 전곡 채보 2회차 (2026-12-28, 1권 #8~#12) ──
    # 1권 #8 (NYYkFP-WF7w) — 남자의 인생 · 나훈아 → v2.0 유튜브 대조 수정판 (2026-12-28)
    "NYYkFP-WF7w": {
        "title": "남자의 인생",
        "artist": "나훈아",
        "pdf": "documents/drum-standard/채보_남자인생_NYYkFP-WF7w_v2.0.pdf",
        "version": "v2.0 · 2026-12-28 · 유튜브 대조 수정판 · 전곡 완곡판 (A4 5쪽 · 87마디 · 9섹션 · 4마디 1줄 · ♩ = 126 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/NYYkFP-WF7w",
    },
    # 1권 #9 (0D8QjtPOJAo) — Diana · Paul anka → v2.0 유튜브 대조 수정판 (2026-12-28)
    "0D8QjtPOJAo": {
        "title": "Diana",
        "artist": "Paul anka",
        "pdf": "documents/drum-standard/채보_Diana_0D8QjtPOJAo_v2.0.pdf",
        "version": "v2.0 · 2026-12-28 · 유튜브 대조 수정판 · 전곡 완곡판 (A4 3쪽 · 56마디 · 8섹션 · 4마디 1줄 · ♩ = 143 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/0D8QjtPOJAo",
    },
    # 1권 #10 (iFXbAJizZeQ) — Good Goodbye · 화사(HWASA) → v2.0 유튜브 대조 수정판 (2026-12-28)
    "iFXbAJizZeQ": {
        "title": "Good Goodbye",
        "artist": "화사(HWASA)",
        "pdf": "documents/drum-standard/채보_GoodGoodbye_iFXbAJizZeQ_v2.0.pdf",
        "version": "v2.0 · 2026-12-28 · 유튜브 대조 수정판 · 전곡 완곡판 (A4 4쪽 · 62마디 · 15섹션 · 4마디 1줄 · ♩ = 99 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/iFXbAJizZeQ",
    },
    # 1권 #11 (C4lvishF9HI) — 입춘 · 한로로 → v2.0 유튜브 대조 수정판 (2026-12-28)
    "C4lvishF9HI": {
        "title": "입춘",
        "artist": "한로로",
        "pdf": "documents/drum-standard/채보_입춘_C4lvishF9HI_v2.0.pdf",
        "version": "v2.0 · 2026-12-28 · 유튜브 대조 수정판 · 전곡 완곡판 (A4 4쪽 · 69마디 · 16섹션 · 4마디 1줄 · ♩ = 80 · 50마디 3/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/C4lvishF9HI",
    },
    # 1권 #12 (638BDPkSpf8) — 빗속의 여인 · 김건모 → v2.0 유튜브 대조 수정판 (2026-12-28)
    "638BDPkSpf8": {
        "title": "빗속의 여인",
        "artist": "김건모",
        "pdf": "documents/drum-standard/채보_빗속의여인_638BDPkSpf8_v2.0.pdf",
        "version": "v2.0 · 2026-12-28 · 유튜브 대조 수정판 · 전곡 완곡판 (A4 5쪽 · 88마디 · 8섹션 · 4마디 1줄 · ♩ = 144 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/638BDPkSpf8",
    },
    # ── 매일 5곡 전곡 채보 3회차 (2026-12-29, 1권 #13~#17) ──
    # 1권 #13 (fYAehmmuhH4) — 인생아 고마웠다 · 조항조
    "fYAehmmuhH4": {
        "title": "인생아 고마웠다",
        "artist": "조항조",
        "pdf": "documents/drum-standard/채보_인생아고마웠다_fYAehmmuhH4_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 대조 재검수판(가사 큐 재배치, 24마디 필인 oH 4.25 복원) · 전곡 완곡판 (A4 4쪽 · 72마디 · 10섹션 · 4마디 1줄 · ♩ = 73 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/fYAehmmuhH4",
    },
    # 1권 #14 (ykgdQ2sLSAM) — You Got It · Roy Orbison
    "ykgdQ2sLSAM": {
        "title": "You Got It",
        "artist": "Roy Orbison",
        "pdf": "documents/drum-standard/채보_YouGotIt_ykgdQ2sLSAM_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 대조 재검수판(5마디 kick 2.75 삭제, 17~20·45~48 B 재기보, 20마디 필인, 61~65 Bridge·C″ 이동, 66 Fine) · 전곡 완곡판 (A4 4쪽 · 66마디 · 10섹션 · 4마디 1줄 · ♩ = 115 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/ykgdQ2sLSAM",
    },
    # 1권 #15 (Bvl8vE6_kag) — 사랑해요 · 고은희,이정란
    "Bvl8vE6_kag": {
        "title": "사랑해요",
        "artist": "고은희,이정란",
        "pdf": "documents/drum-standard/채보_사랑해요_Bvl8vE6_kag_v2.0.pdf",
        "version": "v2.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 수정판 · 전곡 완곡판 (A4 4쪽 · 67마디 · 10섹션 · 4마디 1줄 · ♩ = 72 · 슬로우 고고 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/Bvl8vE6_kag",
    },
    # 1권 #16 (vVx5bvQAnrQ) — Losing My Religion · R.E.M
    "vVx5bvQAnrQ": {
        "title": "Losing My Religion",
        "artist": "R.E.M",
        "pdf": "documents/drum-standard/채보_LosingMyReligion_vVx5bvQAnrQ_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 대조 재검수판(10~25·34~45 반복 구조 마디별 명시 · 오픈 하이햇 4.5 위치 정정 · 25마디 필인형) · 전곡 완곡판 (A4 5쪽 · 97마디 · 10섹션 · 4마디 1줄 · ♩ = 125 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/vVx5bvQAnrQ",
    },
    # 1권 #17 (jtRWuKXH1V0) — 꿈속의 사랑 · 현인
    "jtRWuKXH1V0": {
        "title": "꿈속의 사랑",
        "artist": "현인",
        "pdf": "documents/drum-standard/채보_꿈속의사랑_jtRWuKXH1V0_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 대조 재검수판(셔플 3연음 하이햇 기본형 14마디 → 원본 2:1 셔플 + snare 2·4 + kick 1·3 재기보) · 전곡 완곡판 (A4 4쪽 · 79마디 · 12섹션 · 4마디 1줄 · ♩ = 96 · 4/4 셔플 3연음 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/jtRWuKXH1V0",
    },
    # ── 매일 5곡 전곡 채보 4회차 (2026-12-29 19:00, 1권 #19~#22 · #18 n2gS47XnMBg 는 한국 지역차단으로 이월) ──
    # 1권 #19 (30HsNvHgyoI) — EVERYTHING · 검정치마
    "30HsNvHgyoI": {
        "title": "EVERYTHING",
        "artist": "검정치마",
        "pdf": "documents/drum-standard/채보_EVERYTHING_30HsNvHgyoI_v2.0.pdf",
        "version": "v2.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 수정판 · 전곡 완곡판 (A4 4쪽 · 66마디 · 8섹션 · 4마디 1줄 · ♩ = 60 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/30HsNvHgyoI",
    },
    # 1권 #20 (t0HumHC2C8M) — 고향역 · 나훈아
    "t0HumHC2C8M": {
        "title": "고향역",
        "artist": "나훈아",
        "pdf": "documents/drum-standard/채보_고향역_t0HumHC2C8M_v2.0.pdf",
        "version": "v2.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 수정판 · 전곡 완곡판 (A4 4쪽 · 60마디 · 9섹션 · 4마디 1줄 · ♩ = 124 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/t0HumHC2C8M",
    },
    # 1권 #21 (nCtwN7xubX4) — 허공 · 조용필
    "nCtwN7xubX4": {
        "title": "허공",
        "artist": "조용필",
        "pdf": "documents/drum-standard/채보_허공_nCtwN7xubX4_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 대조 재검수판(3/4 기본형 x 1·2·3·3.5 · snare 1.5·2·3 · kick 1.0 정정, 7마디 변형·8마디 필인, 16마디 필인 추가) · 전곡 완곡판 (A4 3쪽 · 56마디 · 9섹션 · 4마디 1줄 · ♩ = 84 · 3/4 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/nCtwN7xubX4",
    },
    # 1권 #22 (bBY0vWTTKZw) — Love Hurts · Nazareth
    "bBY0vWTTKZw": {
        "title": "Love Hurts",
        "artist": "Nazareth",
        "pdf": "documents/drum-standard/채보_LoveHurts_bBY0vWTTKZw_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 대조 재검수판(8·24·25·41마디 ⊗+기본 그루브, 9·17·33·70마디 kick 2.5, 73마디 크래시·킥) · 전곡 완곡판 (A4 4쪽 · 73마디 · 10섹션 · 4마디 1줄 · ♩ = 80 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/bBY0vWTTKZw",
    },    # 1권 #23 (p7txARLADFE) — 살다보면 · 권진원
    "p7txARLADFE": {
        "title": "살다보면",
        "artist": "권진원",
        "pdf": "documents/drum-standard/채보_살다보면_p7txARLADFE_v1.0.pdf",
        "version": "v1.0 · 2026-12-30 · 유튜브 오버레이 시작부·마지막 시스템 대조 · 전곡 완곡판 (A4 5쪽 · 89마디 · 10섹션 · 4마디 1줄 · 2/4 픽업 · ♩ = 90 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/p7txARLADFE",
    },
    # 1권 #24 (yU8VO_ii1e4) — 고백 · 델리스파이스
    "yU8VO_ii1e4": {
        "title": "고백",
        "artist": "델리스파이스",
        "pdf": "documents/drum-standard/채보_고백_yU8VO_ii1e4_v2.0.pdf",
        "version": "v2.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 수정판 · 전곡 완곡판 (A4 6쪽 · 104마디 · 13섹션 · 4마디 1줄 · ♩ = 80 · 마디별 가사 큐)",
        "pages": 6,
        "prefix": "scores/yU8VO_ii1e4",
    },
    # 1권 #25 (eRU0d0gpICU) — 목포의 눈물 · 조용필
    "eRU0d0gpICU": {
        "title": "목포의 눈물",
        "artist": "조용필",
        "pdf": "documents/drum-standard/채보_목포의눈물_eRU0d0gpICU_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 대조 재검수판(In II 4~7마디 16분 스네어 필인 제거 → 기본 라이드 그루브 복원) · 전곡 완곡판 (A4 4쪽 · 74마디 · 9섹션 · 4마디 1줄 · ♩ = 123 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/eRU0d0gpICU",
    },
    # 1권 #26 (KHAE02wsKmk) — Listen · Beyoncé
    "KHAE02wsKmk": {
        "title": "Listen",
        "artist": "Beyoncé",
        "pdf": "documents/drum-standard/채보_Listen_KHAE02wsKmk_v2.0.pdf",
        "version": "v2.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 수정판 · 전곡 완곡판 (A4 3쪽 · 54마디 · 9섹션 · 4마디 1줄 · ♩ = 65 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/KHAE02wsKmk",
    },
    # 1권 #27 (k08WaPk7NUs) — Sweet Chaos · DAY6(데이식스)
    "k08WaPk7NUs": {
        "title": "Sweet Chaos",
        "artist": "DAY6(데이식스)",
        "pdf": "documents/drum-standard/채보_SweetChaos_k08WaPk7NUs_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 대조 재검수판(스윙 8분 트리플렛 feel 적용, 전 마디 오프비트·16분 셔플 격자 재조판) · 전곡 완곡판 (A4 6쪽 · 122마디 · 12섹션 · 4마디 1줄 · ♩ = 200 스윙 · 4/4 · 마디별 가사 큐)",
        "pages": 6,
        "prefix": "scores/k08WaPk7NUs",
    },
    # ── 매일 5곡 전곡 채보 6회차 (2026-12-30 19:00, 1권 #28~#32 · #18 n2gS47XnMBg 는 한국 지역차단 이월 유지) ──
    # 1권 #28 (SUFGSmWC7jM) — Golden · HUNTR/X(헌트릭스)
    "SUFGSmWC7jM": {
        "title": "Golden",
        "artist": "HUNTR/X(헌트릭스)",
        "pdf": "documents/drum-standard/채보_Golden_SUFGSmWC7jM_v1.0.pdf",
        "version": "v1.0 · 2026-12-30 · 유튜브 오버레이 1~53·58~89마디 대조 · 전곡 완곡판 (A4 5쪽 · 89마디 · 17섹션 · 4마디 1줄 · ♩ = 123 · 8분 3연음(트리플렛) · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/SUFGSmWC7jM",
    },
    # 1권 #29 (x0QnnuP1PDE) — 새벽기차 · 다섯손가락
    "x0QnnuP1PDE": {
        "title": "새벽기차",
        "artist": "다섯손가락",
        "pdf": "documents/drum-standard/채보_새벽기차_x0QnnuP1PDE_v1.0.pdf",
        "version": "v1.0 · 2026-12-30 · 유튜브 오버레이 14·18·22·30·34·42·46·50·54·62~65마디 대조 · 전곡 완곡판 (A4 4쪽 · 65마디 · 14섹션 · 4마디 1줄 · ♩ = 73 · 16분/8분 하이햇 · Fade Out)",
        "pages": 4,
        "prefix": "scores/x0QnnuP1PDE",
    },
    # 1권 #30 (K0gY_WGEu9k) — 하늘색 꿈 · 로커스트
    "K0gY_WGEu9k": {
        "title": "하늘색 꿈",
        "artist": "로커스트",
        "pdf": "documents/drum-standard/채보_하늘색꿈_K0gY_WGEu9k_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 대조 재검수판(8·10·12·13마디 하이햇 8분 8개, kick 4.75 복원) · 전곡 완곡판 (A4 4쪽 · 68마디 · 15섹션 · 4마디 1줄 · ♩ = 126 (1~15마디 ♩ = 54) · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/K0gY_WGEu9k",
    },
    # 1권 #31 (9xIiaioONIo) — Won't Go Home Without You · Maroon5
    "9xIiaioONIo": {
        "title": "Won't Go Home Without You",
        "artist": "Maroon5",
        "pdf": "documents/drum-standard/채보_WontGoHomeWithoutYou_9xIiaioONIo_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 대조 재검수판(B II kick 2.75→2.5 10곳 정정) · 전곡 완곡판 (A4 5쪽 · 79마디 · 19섹션 · 4마디 1줄 · ♩ = 110 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/9xIiaioONIo",
    },
    # 1권 #32 (jlitkHABQ1I) — Congratulations · DAY6(데이식스)
    "jlitkHABQ1I": {
        "title": "Congratulations",
        "artist": "DAY6(데이식스)",
        "pdf": "documents/drum-standard/채보_Congratulations_jlitkHABQ1I_v1.0.pdf",
        "version": "v1.0 · 2026-12-30 · 유튜브 오버레이 3·15·23·39·43·60·64~67마디 대조 · 전곡 완곡판 (A4 4쪽 · 67마디 · 17섹션 · 4마디 1줄 · ♩ = 90 · 스파스/8분 하이햇 · Fine)",
        "pages": 4,
        "prefix": "scores/jlitkHABQ1I",
    },
    # 단곡 (2026-12-31 사용자 요청) — 무당 "멈추지 말아요"
    "98AsWOh-Nug": {
        "title": "멈추지 말아요",
        "artist": "무당",
        "pdf": "documents/drum-standard/채보_멈추지말아요_98AsWOh-Nug_v2.0.pdf",
        "version": "v2.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 재대조(60마디 전수 — 크래시 없음 · 킥 1/2.75/3/3.5 + 점8분 쉼표 · 마디 끝 변형 A~E · 16분 3연음 필인 · 오픈 하이햇(21·49) · 60마디 페르마타 Fine) · 전곡 완곡판 (A4 3쪽 · 60마디 · 15섹션 · 4마디 1줄 · ♩ = 70)",
        "pages": 3,
        "prefix": "scores/98AsWOh-Nug",
    },
    # CCM·찬양 (드럼을부탁해 김영만 채널 · rladudaks) — 사용자 JDrum PDF 요청 버튼으로 접수 (2026-12-31)
    # 인쇄 악보 없는 실연 드럼캠 → 오디오 온셋 자기상관(♩≈108) · 자동 자막 구간 시각으로 135마디 구조 대조
    "Ra_uCzyNRfE": {
        "title": "빛으로 비추시네",
        "artist": "만나워십",
        "pdf": "documents/drum-standard/채보_빛으로비추시네_Ra_uCzyNRfE_v1.0.pdf",
        "version": "v1.0 · 2026-12-31 · 인쇄 악보 없는 실연 드럼캠 — 연주/오디오 대조(온셋 자기상관 ♩≈108 · 4/4 · 자동 자막 구간 시각) · 전곡 완곡판 (A4 7쪽 · 135마디 · 10섹션 · 4마디 1줄 · G→A 후렴 하프타임 · 마디별 가사 큐)",
        "pages": 7,
        "prefix": "scores/Ra_uCzyNRfE",
    },
    # 세영드럼채널(세영드럼) — 사용자 JDrum PDF 요청 버튼으로 접수 (2026-12-31)
    # 유튜브 1080p 인쇄 악보 스트립 17시스템(72마디) 1:1 판독 · 6연음(16분 트리플렛) 필인
    "50MSofrFuaA": {
        "title": "Endless",
        "artist": "플라워",
        "pdf": "documents/drum-standard/채보_Endless_50MSofrFuaA_v1.0.pdf",
        "version": "v1.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 판독(1080p 스트립 17시스템 · 72마디) · 전곡 완곡판 (A4 4쪽 · 72마디 · 18섹션 · 4마디 1줄 · ♩ ≈ 74 · 4/4 · 6연음(16분 트리플렛) 필인 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/50MSofrFuaA",
    },
    # ── 매일 5곡 전곡 채보 (2026-12-31 14:00, 7회차 #33~#37) ──
    # #33 · 영상 인쇄 악보 오버레이 대조(4/4 · ♩123 · In II 1~8 드럼 휴지 · 하프 오픈 9~16·33~40·73~80 · 라이드 후렴 41~56·81~89 · 89마디 Fade Out)
    "Rb5yqp1b2K0": {
        "title": "Livin' On A Prayer",
        "artist": "Bonjovi",
        "pdf": "documents/drum-standard/채보_LivinOnAPrayer_Rb5yqp1b2K0_v1.0.pdf",
        "version": "v1.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 · 전곡 완곡판 (A4 5쪽 · 89마디 · 8섹션 · 4마디 1줄 · ♩ = 123 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/Rb5yqp1b2K0",
    },
    # #34 · 영상 인쇄 악보 오버레이 대조(4/4 · ♩129 · 인트로 픽업 1마디 · 메인 그루브 킥 1·2.5·3.5 · 스파스 브레이크(킥 4온더플로어) 25~40·65~80 · 라이드 후렴 49~64·81~96 · 106마디 Fine)
    "23w4RxO8-P8": {
        "title": "Dreams",
        "artist": "The Cranberries",
        "pdf": "documents/drum-standard/채보_Dreams_23w4RxO8-P8_v1.0.pdf",
        "version": "v1.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 · 전곡 완곡판 (A4 5쪽 · 106마디 · 12섹션 · 4마디 1줄 · ♩ = 129 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/23w4RxO8-P8",
    },
    # #35 · 영상 인쇄 악보 오버레이 대조(4/4 · ♩87 · In II 1~12 드럼 휴지 · A II 13~28·45~60 · 라이드 후렴 29~40·61~64 · 41~43 드럼 브레이크 · 68마디 Fine)
    "DuxWgyuDMcw": {
        "title": "Yellow",
        "artist": "Coldplay",
        "pdf": "documents/drum-standard/채보_Yellow_DuxWgyuDMcw_v1.0.pdf",
        "version": "v1.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 · 전곡 완곡판 (A4 4쪽 · 68마디 · 7섹션 · 4마디 1줄 · ♩ = 87 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/DuxWgyuDMcw",
    },
    # #36 · v2.0 유튜브 인쇄 차트 24시스템 직접 판독 재채보(4/4 · ♩82 · In 1~4 피아노 인트로(3마디 휴지+4마디 픽업) · A 5~12 · B 13~20 · C(프리코러스) 21~24 · (Ride) C 25~88(A′·B′·C′·BR·C″·C(3) 경유) · Out 89~96 · 96마디 rit./Fine · 2027-01-02 B·B′·BR 1박 크래시 마디 플로어탐 제거)
    "p4_ejKpszs8": {
        "title": "Don't Look Back In Anger",
        "artist": "Oasis",
        "pdf": "documents/drum-standard/채보_DontLookBackInAnger_p4_ejKpszs8_v2.0.pdf",
        "version": "v2.0 · 2027-01-02 · 유튜브 인쇄 차트 1:1 대조 재채보(B·B′·BR 1박 크래시 마디 플로어탐 제거) · 전곡 완곡판 (A4 6쪽 · 96마디 · 24섹션 · 4마디 1줄 · ♩ = 82 · 4/4 · 마디별 가사 큐)",
        "pages": 6,
        "prefix": "scores/p4_ejKpszs8",
    },
    # #37 · 영상 인쇄 악보 오버레이 대조(4/4 · ♩115 · In II 1~8 하이햇 2·4박만 · A II 9~24 메인 그루브 · 브레이크다운 25~32·89~96 · 후렴 41~56·73~88·97~112 · 112마디 Fine)
    "uyhBmrAc04s": {
        "title": "Uptown Funk",
        "artist": "Mark Ronson(ft.Bruno Mars)",
        "pdf": "documents/drum-standard/채보_UptownFunk_uyhBmrAc04s_v1.0.pdf",
        "version": "v1.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 · 전곡 완곡판 (A4 5쪽 · 112마디 · 9섹션 · 4마디 1줄 · ♩ = 115 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/uyhBmrAc04s",
    },

    # ── 매일 5곡 전곡 채보 (2026-12-31 19:00, 8회차 #38~#42) ──
    # #38 · 영상 인쇄 악보 오버레이 대조(4/4 · ♩82 · 8분 하이햇·스네어 2·4·킥 1·3 · 3번째 마디 싱코페이션 킥 · A/ C/ BR(Ride)/ Out(Ride) 9섹션 · 72마디 Fine)
    "I8q9VMu9fpA": {
        "title": "I'm Not The Only One",
        "artist": "Sam Smith",
        "pdf": "documents/drum-standard/채보_ImNotTheOnlyOne_I8q9VMu9fpA_v1.0.pdf",
        "version": "v1.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 · 전곡 완곡판 (A4 4쪽 · 72마디 · 9섹션 · 4마디 1줄 · ♩ = 82 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/I8q9VMu9fpA",
    },
    # #39 · 영상 인쇄 악보 오버레이 대조(4/4 · ♩105 · In II 1~10 드럼 휴지 · A′ II 11~18 킥 4온더플로어 · B II 19~26 · 후렴 27~34 · BR 75~82 브레이크다운 · C‴ II (Ride) 83~90 · 99마디 Fine)
    "Z1y5eXzJTiY": {
        "title": "Rolling In The Deep",
        "artist": "Adele",
        "pdf": "documents/drum-standard/채보_RollingInTheDeep_Z1y5eXzJTiY_v1.0.pdf",
        "version": "v1.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 · 전곡 완곡판 (A4 5쪽 · 99마디 · 12섹션 · 4마디 1줄 · ♩ = 105 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/Z1y5eXzJTiY",
    },
    # #40 · 영상 인쇄 악보 오버레이 대조(4/4 ♩70 → 20마디부터 12/8 · In II 1~10 드럼 휴지 · B II 11~19(16마디 2/4) · C II 20~29 · D II 30~33 브레이크 · A′ II 34~41 · D′ II 42~49 · 49마디)
    "JFhtuomfOJM": {
        "title": "Beautiful Things",
        "artist": "Benson Boone",
        "pdf": "documents/drum-standard/채보_BeautifulThings_JFhtuomfOJM_v1.0.pdf",
        "version": "v1.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 · 전곡 완곡판 (A4 3쪽 · 49마디 · 6섹션 · 4마디 1줄 · ♩ = 70 · 4/4 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/JFhtuomfOJM",
    },
    # #41 · 영상 인쇄 악보 오버레이 대조(4/4 · ♩160 · In II 1~5(1마디 휴지) · A II 6~21 · B II 22~33 · 46~57 오픈 하이햇 · C′ II 74~85 오픈 하이햇 쿼터 · Out II 92~95 · 95마디 Fine)
    "TSZeMHSU8a0": {
        "title": "HAPPY",
        "artist": "DAY6(데이식스)",
        "pdf": "documents/drum-standard/채보_HAPPY_TSZeMHSU8a0_v1.0.pdf",
        "version": "v1.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 · 전곡 완곡판 (A4 5쪽 · 95마디 · 9섹션 · 4마디 1줄 · ♩ = 160 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/TSZeMHSU8a0",
    },
    # #42 · v2.0 유튜브 인쇄 악보 1:1 재대조 수정판(4/4 · ♩72 · In 1~16(1~14 휴지 · 15 크래시+킥 진입 · 16 S+FT 필인) · B 17~24 · BR 25~41 · C(Half Open) 42~45 · B′ 46~57 · Out(Ride) 58~64 · 64마디 Fine · 2027-01-02)
    "PS7m1N0pMGY": {
        "title": "나는 반딧불",
        "artist": "황가람",
        "pdf": "documents/drum-standard/채보_나는반딧불_PS7m1N0pMGY_v2.0.pdf",
        "version": "v2.0 · 2027-01-02 · 유튜브 인쇄 악보 1:1 재대조 수정판(1~14 휴지 · 15 진입 · BR 25~41 · 64 Fine) · 전곡 완곡판 (A4 4쪽 · 64마디 · 6섹션 · 4마디 1줄 · ♩ = 72 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/PS7m1N0pMGY",
    },

    # ── 뮤즈 채보 검수 배치 1 (2026-12-31, #44·#45·#46·#48·#49 → 유튜브 인쇄 악보 1:1 대조 v2.0 재채보) ──
    # #44 · 뮤즈 자동 채보(90마디·가사 큐 없음) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 · ♩84 · 98마디 · A II 9~12 드럼 휴지 · B II 13~20 · C II (Half Open) 21~28 · Out II 93~98 휴지·Fine)
    "mwW44xT9XXI": {
        "title": "예뻤어",
        "artist": "DAY6(데이식스)",
        "pdf": "documents/drum-standard/채보_예뻤어_mwW44xT9XXI_v2.0.pdf",
        "version": "v2.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 5쪽 · 98마디 · 13섹션 · 4마디 1줄 · ♩ = 84 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/mwW44xT9XXI",
    },
    # #45 · 뮤즈 자동 채보(104마디) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 · ♩112 · 98마디 · In II 1~8 드럼 휴지 · A II 9~28 · C II (Half Open) 29~36 · D II 65~72 라이드벨 16분 · BR II 73~80 · C'' II 81~88 휴지 · 95~98 Fine)
    "qgCraedAoE8": {
        "title": "Drowning",
        "artist": "WOODZ",
        "pdf": "documents/drum-standard/채보_Drowning_qgCraedAoE8_v2.0.pdf",
        "version": "v2.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 5쪽 · 98마디 · 11섹션 · 4마디 1줄 · ♩ = 112 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/qgCraedAoE8",
    },
    # #46 · 뮤즈 자동 채보(91마디) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 · ♩105 · 90마디 · In II 1~2 · B II 19~34 · BR II 59~65 휴지/66 필인 · Out II 83~90 킥만 · 90마디 Fine)
    "f3gSg3PkScA": {
        "title": "BIRDS OF A FEATHER",
        "artist": "Billie Eilish",
        "pdf": "documents/drum-standard/채보_BirdsOfAFeather_f3gSg3PkScA_v2.0.pdf",
        "version": "v2.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 4쪽 · 90마디 · 7섹션 · 4마디 1줄 · ♩ = 105 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/f3gSg3PkScA",
    },
    # #48 · 뮤즈 자동 채보(4/4 98마디) → 유튜브 인쇄 악보 1:1 대조 v2.0(12/8 · ♩.70 · 45마디 · C II (Ride) 11~17 · In' II 18~19 · A' II 20~27 · D II 28~35 휴지 · C'' II 36~39 휴지 · 40~43 피날레 · 45마디)
    "w_lkohE05E0": {
        "title": "Die With A Smile",
        "artist": "Lady GaGa,Bruno Mars",
        "pdf": "documents/drum-standard/채보_DieWithASmile_w_lkohE05E0_v2.0.pdf",
        "version": "v2.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 3쪽 · 45마디 · 8섹션 · 4마디 1줄 · ♩. = 70 · 12/8 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/w_lkohE05E0",
    },
    # #49 · 뮤즈 자동 채보(102마디) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 · ♩149 · 92마디 · In II 1~4 · A II 9~24(24 휴지) · C'' II 41~48 · BR II (Half Open) 49~56 · C''' II (Half Open) 69~76 · Out II (Half Open) 77~92 · 92마디 Fine)
    "qVP3MUKVcoc": {
        "title": "APT.",
        "artist": "ROSÉ & Bruno Mars",
        "pdf": "documents/drum-standard/채보_APT_qVP3MUKVcoc_v2.0.pdf",
        "version": "v2.0 · 2026-12-31 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 5쪽 · 92마디 · 8섹션 · 4마디 1줄 · ♩ = 149 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/qVP3MUKVcoc",
    },

    # ── 뮤즈 채보 검수 배치 2 (2027-01-01, #50·#52·#53·#54·#55 → 유튜브 인쇄 악보 1:1 대조 v2.0 재채보) ──
    # #50 · 뮤즈 자동 채보(96마디·96? 섹션 추정) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 · ♩110 · 72마디 · In II (Half Open) 1~10 · A II 11~26 · B II 27~42 · C II 43~49 · 2/4 1마디 50 · 간주 II (Ride) 52~63 · Out II 64~72 Fine)
    "ImipZjkK9EA": {
        "title": "불꽃처럼",
        "artist": "이선희",
        "pdf": "documents/drum-standard/채보_불꽃처럼_ImipZjkK9EA_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 4쪽 · 72마디 · 8섹션 · 4마디 1줄 · ♩ = 110 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/ImipZjkK9EA",
    },
    # #52 · 뮤즈 자동 채보 → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 · ♩95 · 63마디 · In II 1~8 · A II 9~22 · D II 23~26 · A' II 27~42 · BR II 43~50(50 rit.) · Out II 51~63 Fine · 16분 하이햇·스네어 3박)
    "MkTJOXHPR5E": {
        "title": "Wonderful Tonight",
        "artist": "Eric Clapton",
        "pdf": "documents/drum-standard/채보_Wonderful Tonight_MkTJOXHPR5E_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 4쪽 · 63마디 · 6섹션 · 4마디 1줄 · ♩ = 95 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/MkTJOXHPR5E",
    },
    # #53 · 뮤즈 자동 채보 → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 · ♩128 · 72마디 · In II (Ride) 1~4 · A II 5~18 · B II 19~26 · A' II 27~40 · 간주 II (Ride) 41~50 · A'' II 51~68 · Out II 69~72 Fine)
    "BRwNSwry-yQ": {
        "title": "첨밀밀",
        "artist": "등려군",
        "pdf": "documents/drum-standard/채보_첨밀밀_BRwNSwry-yQ_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 4쪽 · 72마디 · 7섹션 · 4마디 1줄 · ♩ = 128 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/BRwNSwry-yQ",
    },
    # #54 · 뮤즈 자동 채보(♩92) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 · ♩184 · 82마디 · In II 1~10 · A II 11~34 · C II 35~50 · D II 51~66(16분 스네어 리프) · C' II 67~78(스톱타임 히트) · Fade Out 79~82)
    "asInwK-VLXA": {
        "title": "Karma Chameleon",
        "artist": "Culture Club",
        "pdf": "documents/drum-standard/채보_Karma Chameleon_asInwK-VLXA_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 4쪽 · 82마디 · 6섹션 · 4마디 1줄 · ♩ = 184 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/asInwK-VLXA",
    },
    # #55 · 뮤즈 자동 채보(♩143) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 · ♩72 · 60마디 · In II 1~4 · In II (Ride) 5~12 · A II 13~20 · C II (Ride) 21~28 · A' II 29~36 · 간주 II 37~44 · C'' II (Ride) 45~52 · A'' II 53~60 Fade Out)
    "54e66Q5w2J8": {
        "title": "옛 시인의 노래",
        "artist": "한경애",
        "pdf": "documents/drum-standard/채보_옛 시인의 노래_54e66Q5w2J8_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 3쪽 · 60마디 · 8섹션 · 4마디 1줄 · ♩ = 72 · 4/4 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/54e66Q5w2J8",
    },

    # ── 뮤즈 채보 검수 배치 (#57~#61, 2027-01-01 → 유튜브 인쇄 악보 1:1 대조 v2.0 재채보) ──
    # #57 · 뮤즈 자동 채보 → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 · ♩89 · 78마디 · In 1~8 휴지 · A 9~24 · C 25~41 · 간주 42~49(Ride) · A' 50~65 · C'' 66~70 · Out 71~78 Fade Out)
    "fghN9OPEePA": {
        "title": "눈이 내리네",
        "artist": "이선희",
        "pdf": "documents/drum-standard/채보_눈이내리네_fghN9OPEePA_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 4쪽 · 78마디 · 7섹션 · 4마디 1줄 · ♩ = 89 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/fghN9OPEePA",
    },
    # #58 · 뮤즈 자동 채보 → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 · ♩99 · 72마디 · A 1~12(1~8 휴지) · A' 13~20 · C 21~28 · BR 29~36(Ride) · A'' 37~44 · D 45~52 · C'' 53~60 · C' 61~72 Fine)
    "PoOkCwgE8OE": {
        "title": "I Want It That Way",
        "artist": "Backstreet Boys",
        "pdf": "documents/drum-standard/채보_IWantItThatWay_PoOkCwgE8OE_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 4쪽 · 72마디 · 8섹션 · 4마디 1줄 · ♩ = 99 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/PoOkCwgE8OE",
    },
    # #59 · 뮤즈 자동 채보 → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 · ♩80 · 78마디 · A 1~12(1~8 휴지) · A' 13~20 · C 21~36(Ride) · A'' 37~52 · C' 53~66(Ride) · Out 67~78(Ride) Fade Out)
    "iFIpxEOMJxQ": {
        "title": "How Can I Tell Her",
        "artist": "Lobo",
        "pdf": "documents/drum-standard/채보_HowCanITellHer_iFIpxEOMJxQ_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 4쪽 · 78마디 · 6섹션 · 4마디 1줄 · ♩ = 80 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/iFIpxEOMJxQ",
    },
    # #60 · 뮤즈 자동 채보 → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 · ♩72 · 69마디 · In 1~3(2마디 2/4) · A 4~11 · B 12~15 · C 16~24 · A' 25~32 · B' 33~36 · C' 37~44 · BR 45~48(Ride) · 간주 49~52 · C'' 53~60 · C'' (Ride) 61~69 Fine)
    "FqM0ha9TJTI": {
        "title": "My Love",
        "artist": "Westlife",
        "pdf": "documents/drum-standard/채보_MyLove_FqM0ha9TJTI_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 5쪽 · 69마디 · 13섹션 · 4마디 1줄 · ♩ = 72 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/FqM0ha9TJTI",
    },
    # #61 · 뮤즈 자동 채보 → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 · ♩118 · 92마디 · In 1~8 · A 9~20 · A' 21~32 · B (Ride) 33~40 · A'' 41~56 · 간주 (Ride) 57~64 · C' 65~76 · A''' 77~84 · Out (Ride) 85~92 Fade Out)
    "zMYPuD5MAEA": {
        "title": "It's A Heartache",
        "artist": "Bonnie Tyler",
        "pdf": "documents/drum-standard/채보_ItsAHeartache_zMYPuD5MAEA_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 5쪽 · 92마디 · 9섹션 · 4마디 1줄 · ♩ = 118 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/zMYPuD5MAEA",
    },

    # ── 피클 독자 채보 2027-01-01 (2차 #102~#106 등 — #87·#88은 2027-01-02 14회차 v1.0로 대체) ──
    # #89 흔적 (UJLg_9kny7w, 최유나) · 4/4 ♩=76 · 63마디 · 11섹션 · A4 4쪽 · Fine (63마디, rit.·페르마타) · 인쇄 차트 판독
    "UJLg_9kny7w": {
        "title": "흔적",
        "artist": "최유나",
        "pdf": "documents/drum-standard/채보_흔적_UJLg_9kny7w_v1.0.pdf",
        "version": "v1.0 · 2027-01-01 · 유튜브 인쇄 차트 프레임 판독 · 전곡 완곡판 (A4 4쪽 · 63마디 · 11섹션 · 4마디 1줄 · ♩ = 76 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/UJLg_9kny7w",
    },
    # #90 너무 아픈 사랑은 사랑이 아니었음을 (A4A0GjXa-9Y, 김광석) · 4/4 ♩=70 · 88마디 · 10섹션 · A4 5쪽 · Fade Out (88마디) · 인쇄 차트 판독
    "A4A0GjXa-9Y": {
        "title": "너무 아픈 사랑은 사랑이 아니었음을",
        "artist": "김광석",
        "pdf": "documents/drum-standard/채보_너무아픈사랑은사랑이아니었음을_A4A0GjXa-9Y_v1.0.pdf",
        "version": "v1.0 · 2027-01-01 · 유튜브 인쇄 차트 프레임 판독 · 전곡 완곡판 (A4 5쪽 · 88마디 · 10섹션 · 4마디 1줄 · ♩ = 70 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/A4A0GjXa-9Y",
    },
    # #91 그대는 나는 (4NLwMm7rsk8, 송골매) · 4/4 ♩=69 · 68마디 · 10섹션 · A4 4쪽 · Fine (68마디, rit.·페르마타) · 인쇄 차트 판독
    "4NLwMm7rsk8": {
        "title": "그대는 나는",
        "artist": "송골매",
        "pdf": "documents/drum-standard/채보_그대는나는_4NLwMm7rsk8_v1.0.pdf",
        "version": "v1.0 · 2027-01-01 · 유튜브 인쇄 차트 프레임 판독 · 전곡 완곡판 (A4 4쪽 · 68마디 · 10섹션 · 4마디 1줄 · ♩ = 69 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/4NLwMm7rsk8",
    },
    # #102 Going Back West (WUHh0R-1rqI, Boney M) · 4/4 ♩=120 · 117마디 · 10섹션 · A4 6쪽 · Fade Out (117마디) · 인쇄 차트 판독
    "WUHh0R-1rqI": {
        "title": "Going Back West",
        "artist": "Boney M",
        "pdf": "documents/drum-standard/채보_GoingBackWest_WUHh0R-1rqI_v1.0.pdf",
        "version": "v1.0 · 2027-01-01 · 유튜브 인쇄 차트 프레임 판독 · 전곡 완곡판 (A4 6쪽 · 117마디 · 10섹션 · 4마디 1줄 · ♩ = 120 · 4/4 · 마디별 가사 큐)",
        "pages": 6,
        "prefix": "scores/WUHh0R-1rqI",
    },
    # #103 아니벌써 (-XvZGNdaNTU, 산울림) · 4/4 ♩=135 · 96마디 · 9섹션 · A4 5쪽 · Fade Out (96마디) · 인쇄 차트 판독
    "-XvZGNdaNTU": {
        "title": "아니벌써",
        "artist": "산울림",
        "pdf": "documents/drum-standard/채보_아니벌써_-XvZGNdaNTU_v1.0.pdf",
        "version": "v1.0 · 2027-01-01 · 유튜브 인쇄 차트 프레임 판독 · 전곡 완곡판 (A4 5쪽 · 96마디 · 9섹션 · 4마디 1줄 · ♩ = 135 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/-XvZGNdaNTU",
    },
    # #104 Help Me Make It Through the Night (3eJC9agF1_0, Kris Kristofferson) · 4/4 ♩=78 · 44마디 · 7섹션 · A4 3쪽 · Fade Out (44마디) · 인쇄 차트 판독
    "3eJC9agF1_0": {
        "title": "Help Me Make It Through the Night",
        "artist": "Kris Kristofferson",
        "pdf": "documents/drum-standard/채보_HelpMeMakeItThroughTheNight_3eJC9agF1_0_v1.0.pdf",
        "version": "v1.0 · 2027-01-01 · 유튜브 인쇄 차트 프레임 판독 · 전곡 완곡판 (A4 3쪽 · 44마디 · 7섹션 · 4마디 1줄 · ♩ = 78 · 4/4 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/3eJC9agF1_0",
    },
    # #105 기장갈매기 (c9sq5lEgGxA, 나훈아) · 4/4 ♩=98 · 64마디 · 10섹션 · A4 3쪽 · Fine (64마디) · 인쇄 차트 판독
    "c9sq5lEgGxA": {
        "title": "기장갈매기",
        "artist": "나훈아",
        "pdf": "documents/drum-standard/채보_기장갈매기_c9sq5lEgGxA_v1.0.pdf",
        "version": "v1.0 · 2027-01-01 · 유튜브 인쇄 차트 프레임 판독 · 전곡 완곡판 (A4 3쪽 · 64마디 · 10섹션 · 4마디 1줄 · ♩ = 98 · 4/4 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/c9sq5lEgGxA",
    },
    # #106 화등 (AWvRXjD9w3s, 김수희) · 4/4 ♩=92 · 73마디 · 17섹션 · A4 4쪽 · Fine (73마디) · 인쇄 차트 판독
    "AWvRXjD9w3s": {
        "title": "화등",
        "artist": "김수희",
        "pdf": "documents/drum-standard/채보_화등_AWvRXjD9w3s_v1.0.pdf",
        "version": "v1.0 · 2027-01-01 · 유튜브 인쇄 차트 프레임 판독 · 전곡 완곡판 (A4 4쪽 · 73마디 · 17섹션 · 4마디 1줄 · ♩ = 92 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/AWvRXjD9w3s",
    },

    # ── 매일 5곡 전곡 채보 9회차 (#62~#66, 2027-01-01 14:00 → 뮤즈 자동 채보 검수·유튜브 인쇄 악보 1:1 대조 v2.0 재채보) ──
    # #62 · 뮤즈 자동 채보(88마디) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 ♩98 · 88마디 · In 1~8 스파스 카운트인 · A 9~24 · C 25~32 · A′ 33~40 · C′ 41~48 · 간주 49~56(Ride) · D 57~68 · C″ 69~76 · C''' 77~84(Ride) · Out/Fine 85~88)
    "lwVZt5xCkCs": {
        "title": "As Long as You Love Me",
        "artist": "Backstreet Boys",
        "pdf": "documents/drum-standard/채보_AsLongAsYouLoveMe_lwVZt5xCkCs_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 4쪽 · 88마디 · 10섹션 · 4마디 1줄 · ♩ = 98 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/lwVZt5xCkCs",
    },
    # #63 · 뮤즈 자동 채보(123마디) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 ♩149 · 87마디 · In 1~10(Ride) · A 11~28 · B 29~44 · Break 45~46 · C 47~55 · 간주 56~63(Ride) · 계속 64~71 · C′ 72~83 · Out 84~86(3연음) · Fine 87)
    "VEy7fFeJFRk": {
        "title": "나는 너 좋아",
        "artist": "조용필",
        "pdf": "documents/drum-standard/채보_나는너좋아_VEy7fFeJFRk_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 5쪽 · 87마디 · 10섹션 · 4마디 1줄 · ♩ = 149 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/VEy7fFeJFRk",
    },
    # #64 · 뮤즈 자동 채보(112마디) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 ♩125 · 64마디 · In 1~8(Ride) · A 9~16 · C 17~24 · A′ 25~32 · C′ 33~40 · 계속 41~48 · 간주 45~52(Ride) · C′ 53~56 · Out 57~64 Fade Out)
    "He233k9_fLo": {
        "title": "Physical",
        "artist": "Olivia Newton John",
        "pdf": "documents/drum-standard/채보_Physical_He233k9_fLo_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 4쪽 · 64마디 · 9섹션 · 4마디 1줄 · ♩ = 125 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/He233k9_fLo",
    },
    # #65 · 뮤즈 자동 채보(64마디) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 ♩74 · 48마디 · In 1~4 드럼 휴지 · A 5~12 · A′ 13~20 · B 21~28 · C 29~36 · 간주 37~44(Ride) · Out/Fine 45~48)
    "wYmFNkekSDM": {
        "title": "영원히 내게",
        "artist": "안상수",
        "pdf": "documents/drum-standard/채보_영원히내게_wYmFNkekSDM_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 3쪽 · 48마디 · 7섹션 · 4마디 1줄 · ♩ = 74 · 4/4 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/wYmFNkekSDM",
    },
    # #66 · 뮤즈 자동 채보(76마디) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 ♩84 · 76마디 · In 1~4 · A 5~20 · A′ 21~36 · C 37~40(Ride) · 전환 41~42 · 간주 43~46 · 계속 47~58 · A″ 59~74 · Out/Fine 75~76)
    "KywLbOMSnQo": {
        "title": "Alone Again (Naturally)",
        "artist": "Gilbert O'Sullivan",
        "pdf": "documents/drum-standard/채보_AloneAgainNaturally_KywLbOMSnQo_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 4쪽 · 76마디 · 9섹션 · 4마디 1줄 · ♩ = 84 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/KywLbOMSnQo",
    },

    # ── 매일 5곡 전곡 채보 10회차 (#67~#71, 2027-01-01 19:00 → 유튜브 인쇄 악보 1:1 대조 판독 v2.0 재채보) ──
    # #67 · 뮤즈 자동 채보(83마디) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 ♩125 · 63마디 · In 1~8 · A 9~16 · C 17~24 · A″ 25~32 · 간주 33~40 · C′ 41~48(♩=65 휴지) · A″ 49~56 · 계속 57~59 · Out 60~63 Fine)
    "rZDQp4A1JEA": {
        "title": "깊은 밤을 날아서",
        "artist": "이문세",
        "pdf": "documents/drum-standard/채보_깊은밤을날아서_rZDQp4A1JEA_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 3쪽 · 63마디 · 9섹션 · 4마디 1줄 · ♩ = 125 · 4/4 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/rZDQp4A1JEA",
    },
    # #68 · 뮤즈 자동 채보(141마디) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 ♩118 · 80마디 · In 1~14 · A 15~29 · 2/4 30 · A(계속) 31~32 · C 33~52 · 간주 53~60 · 브레이크 61~63 · C′ 64~75 · Out 76~80)
    "uUKz6BTPnHg": {
        "title": "Tragedy",
        "artist": "Bee Gees",
        "pdf": "documents/drum-standard/채보_Tragedy_uUKz6BTPnHg_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 5쪽 · 80마디 · 9섹션 · 4마디 1줄 · ♩ = 118 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/uUKz6BTPnHg",
    },
    # #69 · 뮤즈 자동 채보(120마디) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 ♩114 · 70마디 · (Ride) In 1~8 · A 9~20 · (Ride) 21~24 · A′ 25~32 · 계속 33~40 · C 41~48 · (Ride) 49~54 · (H.H) 55~56 · 간주(Ride) 57~64 · Out(Ride) 65~68 · rit. 69 · Fine 70)
    "f9rSBSNtZLQ": {
        "title": "길",
        "artist": "김윤아",
        "pdf": "documents/drum-standard/채보_길_f9rSBSNtZLQ_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 4쪽 · 70마디 · 12섹션 · 4마디 1줄 · ♩ = 114 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/f9rSBSNtZLQ",
    },
    # #70 · 뮤즈 자동 채보(64마디) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 ♩85 · 64마디 · In 1~4 · C(Ride) 5~8 · 계속 9~12 · A 13~18 · B 19~20 · (Ride) 21~22 · (H.H) 23~24 · (Ride) 25~26 · C′(Ride) 27~30 · 계속 31~34 · A′ 35~40 · B′ 41~42 · (Ride) 43~44 · (H.H) 45~46 · (Ride) 47~48 · C″(Ride) 49~54 · Out(H.H) 55~62 · (Ride) 63~64 Fine)
    "dlhlPXjqjUA": {
        "title": "Heart of Gold",
        "artist": "Neil Young",
        "pdf": "documents/drum-standard/채보_HeartofGold_dlhlPXjqjUA_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 4쪽 · 64마디 · 18섹션 · 4마디 1줄 · ♩ = 85 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/dlhlPXjqjUA",
    },
    # #71 · 뮤즈 자동 채보(63마디) → 유튜브 인쇄 악보 1:1 대조 v2.0(4/4 1~4 → 12/8 5~56 · ♩. = 70 · 56마디 · In 1~4(4/4) · A 5~8(휴지) · A′ 9~16 · C 17~24 · A″ 25~32 · (Ride) 간주 33~40 · C′ 41~48 · A‴ 49~56(55 rit. · 56 Fine))
    "IELlGX859No": {
        "title": "빗속에서",
        "artist": "이문세",
        "pdf": "documents/drum-standard/채보_빗속에서_IELlGX859No_v2.0.pdf",
        "version": "v2.0 · 2027-01-01 · 유튜브 인쇄 악보 1:1 대조 재채보(뮤즈 자동 채보 검수 수정) · 전곡 완곡판 (A4 3쪽 · 56마디 · 8섹션 · 4마디 1줄 · ♩. = 70 · 12/8 (1~4마디 4/4) · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/IELlGX859No",
    },

    # 요청곡(JDrum 웹앱 요청 · 2027-01-01) · 유튜브 1080p 인쇄 악보 1:1 대조 채보 v1.0 (4/4 ♩112 · 101마디 · In 1~5 · A 6~13 · B 14~21 · C 22~29 · D 30~37 · A′ 38~45 · B′ 46~53 · C′ 54~61 · D′ 62~69 · Br 70~80 · C″ 81~88 · D″ 89~92 · E 93~101)
    "0iqrR--ZkOo": {
        "title": "꽃길만 걷게 해줄게",
        "artist": "데이브레이크 (DAYBREAK)",
        "pdf": "documents/drum-standard/채보_꽃길만걷게해줄게_0iqrR--ZkOo_v1.0.pdf",
        "version": "v1.0 · 2027-01-01 · JDrum 웹앱 요청곡 · 유튜브 1080p 인쇄 악보 1:1 대조 채보 · 전곡 완곡판 (A4 5쪽 · 101마디 · 13섹션 · 4마디 1줄 · ♩ = 112 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/0iqrR--ZkOo",
    },
    "qNjiCVl8gB8": {
        "title": "Suzie Q",
        "artist": "CCR",
        "pdf": "documents/drum-standard/채보_SuzieQ_qNjiCVl8gB8_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 3쪽 · 58마디 · 6섹션 · 4마디 1줄 · ♩ = 124 · 4/4 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/qNjiCVl8gB8",
    },
    "VNTZpiTk8k4": {
        "title": "비와 외로움",
        "artist": "바람꽃",
        "pdf": "documents/drum-standard/채보_비와외로움_VNTZpiTk8k4_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 4쪽 · 68마디 · 12섹션 · 4마디 1줄 · ♩ = 72 · 4/4 · 63마디 2/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/VNTZpiTk8k4",
    },
    "FUOPxHdEJfA": {
        "title": "한번쯤",
        "artist": "송창식",
        "pdf": "documents/drum-standard/채보_한번쯤_FUOPxHdEJfA_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 3쪽 · 54마디 · 8섹션 · 4마디 1줄 · ♩ = 107 · 4/4 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/FUOPxHdEJfA",
    },
    "6eidAIdxIAI": {
        "title": "너에게로 또 다시",
        "artist": "변진섭",
        "pdf": "documents/drum-standard/채보_너에게로또다시_6eidAIdxIAI_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 4쪽 · 61마디 · 9섹션 · 4마디 1줄 · ♩ = 106 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/6eidAIdxIAI",
    },
    "oPOqE0Gm4JU": {
        "title": "연모(디스코버전)",
        "artist": "박우철",
        "pdf": "documents/drum-standard/채보_연모디스코버전_oPOqE0Gm4JU_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 3쪽 · 60마디 · 9섹션 · 4마디 1줄 · ♩ = 132 · 4/4 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/oPOqE0Gm4JU",
    },
    "fTCgmXtNMps": {
        "title": "그날",
        "artist": "김연숙",
        "pdf": "documents/drum-standard/채보_그날_fTCgmXtNMps_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 3쪽 · 47마디 · 12섹션 · 4마디 1줄 · 12/8 ♩ = 72 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/fTCgmXtNMps",
    },
    "htjzbxs_KSk": {
        "title": "종이학",
        "artist": "전영록",
        "pdf": "documents/drum-standard/채보_종이학_htjzbxs_KSk_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 5쪽 · 92마디 · 22섹션 · 4마디 1줄 · ♩ = 131 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/htjzbxs_KSk",
    },
    "UvSijshk6o4": {
        "title": "미련 때문에",
        "artist": "최진희",
        "pdf": "documents/drum-standard/채보_미련때문에_UvSijshk6o4_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 6쪽 · 107마디 · 27섹션 · 4마디 1줄 · ♩ = 137 · 4/4 · 마디별 가사 큐)",
        "pages": 6,
        "prefix": "scores/UvSijshk6o4",
    },
    "filaf1Z9RgU": {
        "title": "같이 있게 해주세요",
        "artist": "동그라미",
        "pdf": "documents/drum-standard/채보_같이있게해주세요_filaf1Z9RgU_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 4쪽 · 59마디 · 15섹션 · 4마디 1줄 · ♩ = 82 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/filaf1Z9RgU",
    },
    "rdMZuwYukUE": {
        "title": "어디서 무엇이 되어 다시 만나랴",
        "artist": "유심초",
        "pdf": "documents/drum-standard/채보_어디서무엇이되어다시만나랴_rdMZuwYukUE_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 6쪽 · 100마디 · 25섹션 · 4마디 1줄 · ♩ = 126 · 4/4 · 마디별 가사 큐)",
        "pages": 6,
        "prefix": "scores/rdMZuwYukUE",
    },
    "nanZWkHN9uI": {
        "title": "나는 당신께 사랑을 원하지 않았어요",
        "artist": "홍서범",
        "pdf": "documents/drum-standard/채보_나는당신께사랑을원하지않았어요_nanZWkHN9uI_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 3쪽 · 52마디 · 12섹션 · 4마디 1줄 · ♩ ≈ 55 · 4/4 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/nanZWkHN9uI",
    },
    "Vo5xecRLZaE": {
        "title": "전화받어",
        "artist": "미나",
        "pdf": "documents/drum-standard/채보_전화받어_Vo5xecRLZaE_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 5쪽 · 78마디 · 18섹션 · 4마디 1줄 · ♩ = 108 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/Vo5xecRLZaE",
    },
    "aO8cstHDqmk": {
        "title": "In Your Letter",
        "artist": "REO Speedwagon",
        "pdf": "documents/drum-standard/채보_InYourLetter_aO8cstHDqmk_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 5쪽 · 88마디 · 22섹션 · 4마디 1줄 · ♩ = 132 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/aO8cstHDqmk",
    },
    "0Y62Tx6Bwl4": {
        "title": "아가에게",
        "artist": "송골매",
        "pdf": "documents/drum-standard/채보_아가에게_0Y62Tx6Bwl4_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 4쪽 · 59마디 · 14섹션 · 4마디 1줄 · ♩ = 93 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/0Y62Tx6Bwl4",
    },
    "OgkWgaVGRE0": {
        "title": "숲바다 섬마을",
        "artist": "윤수일",
        "pdf": "documents/drum-standard/채보_숲바다섬마을_OgkWgaVGRE0_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 6쪽 · 94마디 · 24섹션 · 4마디 1줄 · ♩ = 103 · 4/4 · 마디별 가사 큐)",
        "pages": 6,
        "prefix": "scores/OgkWgaVGRE0",
    },
    "6_2hYl1dMnc": {
        "title": "Hotel California",
        "artist": "The Eagles",
        "pdf": "documents/drum-standard/채보_HotelCalifornia_6_2hYl1dMnc_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 5쪽 · 108마디 · 7섹션 · 4마디 1줄 · ♩ = 74 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/6_2hYl1dMnc",
    },
    "P42MPwQs-rw": {
        "title": "내게 남은 사랑을 드릴께요",
        "artist": "장혜리",
        "pdf": "documents/drum-standard/채보_내게남은사랑을드릴께요_P42MPwQs-rw_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 3쪽 · 59마디 · 8섹션 · 4마디 1줄 · ♩ = 74 · 4/4 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/P42MPwQs-rw",
    },
    "2I6KP8TnwIU": {
        "title": "그때 그 사람",
        "artist": "심수봉",
        "pdf": "documents/drum-standard/채보_그때그사람_2I6KP8TnwIU_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 5쪽 · 88마디 · 12섹션 · 4마디 1줄 · ♩ = 137 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/2I6KP8TnwIU",
    },
    "KsDvQqgV38Y": {
        "title": "기쁜 우리 사랑은",
        "artist": "최성수",
        "pdf": "documents/drum-standard/채보_기쁜우리사랑은_KsDvQqgV38Y_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 4쪽 · 76마디 · 9섹션 · 4마디 1줄 · ♩ = 126 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/KsDvQqgV38Y",
    },
    "O6kOhCeNwkc": {
        "title": "Heart Of Glass",
        "artist": "Blondie",
        "pdf": "documents/drum-standard/채보_HeartOfGlass_O6kOhCeNwkc_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 6쪽 · 84마디 · 16섹션 · 4마디 1줄 · ♩ = 113 · 4/4 · C′ 3/4 교대 · 마디별 가사 큐)",
        "pages": 6,
        "prefix": "scores/O6kOhCeNwkc",
    },
    "wpx_MYK4AYU": {
        "title": "Lose Control(Live)",
        "artist": "Teddy Swims",
        "pdf": "documents/drum-standard/채보_LoseControl_wpx_MYK4AYU_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 3쪽 · 53마디 · 10섹션 · 4마디 1줄 · ♩. = 53 · 12/8 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/wpx_MYK4AYU",
    },
    "nBoZmSfMIt4": {
        "title": "슬퍼하지마",
        "artist": "여정인",
        "pdf": "documents/drum-standard/채보_슬퍼하지마_nBoZmSfMIt4_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 4쪽 · 62마디 · 12섹션 · 4마디 1줄 · ♩ = 75 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/nBoZmSfMIt4",
    },
    "dstygM7S4Cs": {
        "title": "남남",
        "artist": "최성수",
        "pdf": "documents/drum-standard/채보_남남_dstygM7S4Cs_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 2쪽 · 40마디 · 5섹션 · 4마디 1줄 · ♩ = 93 · 4/4 · 8분 3연음 셔플 · 마디별 가사 큐)",
        "pages": 2,
        "prefix": "scores/dstygM7S4Cs",
    },
    "NsB5WxnUwT0": {
        "title": "잊을래",
        "artist": "양수경",
        "pdf": "documents/drum-standard/채보_잊을래_NsB5WxnUwT0_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 3쪽 · 52마디 · 10섹션 · 4마디 1줄 · ♩ = 102 · 4/4 · 마디별 가사 큐)",
        "pages": 3,
        "prefix": "scores/NsB5WxnUwT0",
    },
    "huOFE3jcE40": {
        "title": "내 눈물속의 그대",
        "artist": "강승모",
        "pdf": "documents/drum-standard/채보_내눈물속의그대_huOFE3jcE40_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 4쪽 · 73마디 · 7섹션 · 4마디 1줄 · ♩ = 63 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/huOFE3jcE40",
    },
    "lhJKL8jxuUQ": {
        "title": "산다는건",
        "artist": "홍진영",
        "pdf": "documents/drum-standard/채보_산다는건_lhJKL8jxuUQ_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 4쪽 · 72마디 · 18섹션 · 4마디 1줄 · ♩ = 107 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/lhJKL8jxuUQ",
    },
    "KrVU9wyd_Gg": {
        "title": "군산항아",
        "artist": "철희",
        "pdf": "documents/drum-standard/채보_군산항아_KrVU9wyd_Gg_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 5쪽 · 78마디 · 19섹션 · 4마디 1줄 · ♩ = 136 · 4/4 · 마디별 가사 큐)",
        "pages": 5,
        "prefix": "scores/KrVU9wyd_Gg",
    },
    "tuLKUo3p4h4": {
        "title": "Keep On Loving You",
        "artist": "REO Speedwagon",
        "pdf": "documents/drum-standard/채보_KeepOnLovingYou_tuLKUo3p4h4_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 4쪽 · 73마디 · 17섹션 · 4마디 1줄 · ♩ = 85 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/tuLKUo3p4h4",
    },
    "kLIi_a7XM6w": {
        "title": "정거장",
        "artist": "김수희",
        "pdf": "documents/drum-standard/채보_정거장_kLIi_a7XM6w_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 4쪽 · 61마디 · 20섹션 · 4마디 1줄 · ♩ = 134 · 4/4 · 18·44 2/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/kLIi_a7XM6w",
    },
    "uS1QjIiLfaI": {
        "title": "잃어버린 우산",
        "artist": "우순실",
        "pdf": "documents/drum-standard/채보_잃어버린우산_uS1QjIiLfaI_v1.0.pdf",
        "version": "v1.0 · 2027-01-02 · 유튜브 인쇄 악보 대조 채보 · 전곡 완곡판 (A4 4쪽 · 68마디 · 17섹션 · 4마디 1줄 · ♩ = 70 · 4/4 · 마디별 가사 큐)",
        "pages": 4,
        "prefix": "scores/uS1QjIiLfaI",
    },

}# [jdrum-actions] transcribed.json merge — GitHub Actions 자동 채보 곡(transcribed.json)을 TRANSCRIBED 에 합칩니다.
# 로컬에서 직접 넣은 곡(위 사전)이 항상 우선이고, 사전에 없는 곡만 transcribed.json 에서 더합니다.
# (매일 5곡 작업이 나중에 같은 곡을 하드코딩 사전에 정식으로 추가하면 그 내용이 이깁니다.)
try:
    _tj = json.loads((Path(__file__).resolve().parent / "transcribed.json").read_text(encoding="utf-8"))
    _old_tr = dict(TRANSCRIBED)
    _added = 0
    for _vid, _ent in _tj.get("songs", {}).items():
        if _ent.get("prefix") != f"scores/{_vid}":
            raise SystemExit(f"transcribed.json[{_vid}]: prefix 는 scores/{_vid} 여야 합니다")
        if _vid in TRANSCRIBED:
            continue
        # 검수 완료(원본 PDF 존재) 곡만 노출 — 검수 전(뮤즈 자동 채보 대기) 곡은 건너뜀
        if not (ROOT / str(_ent.get("pdf", ""))).exists():
            print(f"[transcribed.json] 검수 대기로 건너뜀: {_vid} {_ent.get('title', '')}")
            continue
        TRANSCRIBED[_vid] = _ent
        _added += 1
    print(f"[transcribed.json] {_added}곡 추가 (하드코딩 {len(_old_tr)}곡 + JSON, 합계 {len(TRANSCRIBED)}곡)")
except FileNotFoundError:
    pass

# 2027-01-01: 기성곡 무료 맛보기 폐지 — 기성곡 채보는 전원 레슨·회원 전용(잠금)이다.
assert len(PUBLIC_SAMPLE_IDS) == 0, PUBLIC_SAMPLE_IDS
for _sid in PUBLIC_SAMPLE_IDS:
    assert _sid in TRANSCRIBED, f"PUBLIC_SAMPLE_IDS[{_sid}] 가 TRANSCRIBED 에 없습니다"
LOCKED_IDS = [v for v in TRANSCRIBED if v not in PUBLIC_SAMPLE_IDS]
assert len(LOCKED_IDS) == len(TRANSCRIBED) == 109, len(LOCKED_IDS)
# 오리지널 맛보기 3종 검증 (기성곡 81곡과 섞지 않는다)
assert len(ORIG_SAMPLES) == 3 and [o["id"] for o in ORIG_SAMPLES] == ["sample_orig_01", "sample_orig_02", "sample_orig_03"], ORIG_SAMPLES
for _o in ORIG_SAMPLES:
    assert _o["id"] not in TRANSCRIBED, f"오리지널 샘플 id 충돌: {_o['id']}"
    assert (_o.get("badge") or "") == "JDrum 연습실 오리지널", _o
    assert (_o.get("pages") == 1) and (_o.get("src") == f"scores/{_o['id']}.webp"), _o
    assert (ORIG_SAMPLE_DIR / f"{_o['id']}.webp").exists(), f"오리지널 샘플 원본 webp 없음: {_o['id']}"

# ── 비공개 드라이브 PDF 매핑 (2027-01-01 사용자 결정: 드라이브 '나만 보기' 전환 + 🔒 모달에 '🔑 관리자 PDF 열기') ──
# drive_links.json 의 links[video_id].fileId 를 JDRUM_DRIVE_PDF 로 내보낸다. 공개 index.html 에는 fileId만 들어가고
# 폴더 ID·공유 URL 은 넣지 않는다. 드라이브가 비공개라 남이 링크를 눌러도 구글에서 권한 없음으로 막힌다.
_drive_raw = json.loads(DRIVE_LINKS_FILE.read_text(encoding="utf-8"))
DRIVE_PDF = {}
for _vid, _ent in (_drive_raw.get("links") or {}).items():
    if _vid not in TRANSCRIBED:
        continue  # TRANSCRIBED 에 없는 옛 매핑은 내보내지 않는다
    _fid = str(_ent.get("fileId", ""))
    assert re.fullmatch(r"[A-Za-z0-9_-]{20,}", _fid), f"drive_links.json[{_vid}] fileId 형식 오류: {_fid!r}"
    DRIVE_PDF[_vid] = _fid
DRIVE_MISSING = [v for v in LOCKED_IDS if v not in DRIVE_PDF]
assert not DRIVE_MISSING, f"잠금 곡 드라이브 PDF 매핑 누락: {DRIVE_MISSING}"



# ── 인기 드럼 유튜브 채널 (2026-12-30 추가, 정재오 님 요청 → 2027-01-01 6채널 5,648편으로 확장) ──
#  · 2027-01-01: 알려드럼(1,029편) + 인천쉬운드럼K뮤직(1,914편) 롱폼만 추가 → 6채널 5,648편(쇼츠·라이브 제외, 재오 님 확정).
#  · 공식 유튜브 채널 링크만 카드당 1개씩 총 6개 → 서로 다른 a[href] 4 + 6 = 10개 수준(한도 100 이하).
#  · 개별 영상은 링크로 넣지 않고 50곡씩 행으로 그려 준다.
#  · 유료 악보(noisearchive.co.kr, akbosharp.com 등) 이미지/PDF는 절대 넣지 않는다. (akbosharp 구매처 링크는 기존 그대로)
#  · 가요·팝·밴드 커버 / 쉬운 드럼·트로트 / CCM·찬양 채널을 섞지 않고 카테고리(chgroup)로 나눈다.
CHANNEL_AS_OF = "2027-01-01"
CHANNELS_FULL_JSON = SRC_MINI / "data" / "channels_full.json"
OUT_CHANNELS_JS = WORK / "channels-data.js"
CH_COUNTS_EXPECTED = {"boogie": 616, "atthedrum": 876, "seyougdrum": 466, "alyeodrum": 1029, "incheondrum": 1914, "rladudaks": 747}
CH_COUNTS_TOTAL = 5648
CH_ABC_COUNT = 643
CH_ALL_TOTAL = CH_ABC_COUNT + CH_COUNTS_TOTAL          # 6,291곡
CH_COVER_TOTAL = CH_ABC_COUNT + 616 + 876 + 466 + 1029 # 3,630곡
CH_EASY_TOTAL = 1914                                   # 쉬운 드럼 · 트로트 (인천쉬운드럼K뮤직)
CH_CCM_TOTAL = 747
# 2027-01-01: 가요·팝·밴드(3,630곡)를 곡 단위로 "가요" / "팝·록" 두 탭으로 분리한다.
#   · 팝·록 = ABC 643곡 중 genre 가 팝·록(팝·록/팝/록/Pop/Rock)인 곡
#            + 나머지 4채널(부기·앳더·세영·알려드럼) 중 곡 제목에 한글([가-힣])이 없는 곡(영문 곡명).
#              "DRUM COVER" 같은 영문 부가어만 있고 실제 곡명이 한글이면 곡 제목에 한글이 있으므로 가요.
#   · 가요   = 3,630곡 중 팝·록이 아닌 나머지 전부.
#   · 검증   = 가요 건수 + 팝·록 건수 === 3,630 (1곡도 누락·중복 없음)
CH_SPLIT_CHANNELS = ["boogie", "atthedrum", "seyougdrum", "alyeodrum"]
_POPROCK_GENRE_RE = re.compile(r"(팝|록|pop|rock)", re.IGNORECASE)
_HANGUL_RE = re.compile(r"[가-힣]")


def is_poprock_genre(genre):
    """ABC 채널 genre 분류: 팝·록(팝/록/Pop/Rock/팝·록 등)이면 True."""
    return bool(_POPROCK_GENRE_RE.search(str(genre or "")))


def is_poprock_title(title):
    """4채널 곡 제목 분류: 제목에 한글([가-힣])이 없으면 영문 곡명 → 팝·록."""
    return _HANGUL_RE.search(str(title or "")) is None


def compute_cover_split(all_songs, chans):
    """가요·팝·밴드 3,630곡을 가요 / 팝·록으로 곡 단위 분리한 건수(합계 3,630 검증)."""
    abc_pop = [s for s in all_songs if is_poprock_genre(s.get("genre"))]
    by_key = {c["key"]: c for c in chans}
    assert set(by_key) == set(CH_COUNTS_EXPECTED), sorted(by_key)
    pop_by_ch = {k: sum(1 for v in by_key[k]["videos"] if is_poprock_title(v.get("t"))) for k in CH_SPLIT_CHANNELS}
    cover_total = len(all_songs) + sum(len(by_key[k]["videos"]) for k in CH_SPLIT_CHANNELS)
    assert cover_total == CH_COVER_TOTAL == 3630, cover_total
    pop_total = len(abc_pop) + sum(pop_by_ch.values())
    gayo_total = cover_total - pop_total
    assert gayo_total + pop_total == cover_total == 3630, (gayo_total, pop_total)
    assert 0 < pop_total < cover_total, (gayo_total, pop_total)
    return {
        "abc_pop": len(abc_pop),
        "abc_gayo": len(all_songs) - len(abc_pop),
        "pop_by_ch": pop_by_ch,
        "pop_total": pop_total,
        "gayo_total": gayo_total,
        "cover_total": cover_total,
    }


# 인기 드럼 유튜브 채널 (2026-12-30 추가, 정재오 님 요청 → 2026-12-30 3단계 계층으로 재정리 → 2027-01-01 6채널)
#  · 공식 유튜브 채널 링크만 6개(카드/채널 안내 블록당 1개) → 서로 다른 a[href] 100개 이하 유지.
#  · 개별 영상 5,648편은 channels-data.js(window.JDRUM_CHANNELS_FULL)에서 JS가 50곡씩 행으로 그리고, 개별 <a href> 는 넣지 않는다.
#  · 유료 악보(noisearchive.co.kr, akbosharp.com 등) 이미지/PDF는 절대 넣지 않는다. (akbosharp 구매처 링크는 기존 그대로)
#  · 가요·팝·밴드 커버 / 쉬운 드럼·트로트 / CCM·찬양 채널을 섞지 않고 카테고리로 나눈다.
CHANNEL_GROUPS = [
    {
        "key": "cover",
        "title": "가요 · 팝 · 밴드 커버",
        "desc": "가요·팝·밴드를 드럼 커버와 레슨으로 올리는 채널 4곳이에요.",
        "channels": [
            {
                "key": "boogie",
                "name": "부기드럼채널",
                "chip": "부기드럼채널(616곡)",
                "short": "부기드럼",
                "en": "Boogie Drum",
                "handle": "@BoogieDrum",
                "url": "https://www.youtube.com/channel/UCIdKpkqAi-oVR1oBRffYH6Q",
                "subs": "구독자 33.4만",
                "videos_n": "영상 731편",
                "desc": "드러머 박영진의 ‘재미로 하는’ 드럼 커버 채널이에요. 화제곡·게임 BGM을 신나게 풀어낸 커버가 많아 연습할 곡을 고를 때 참고하기 좋아요.",
            },
            {
                "key": "atthedrum",
                "name": "앳더드럼채널",
                "chip": "앳더드럼채널(876곡)",
                "short": "앳더드럼",
                "en": "atthedrum",
                "handle": "@atthedrum",
                "url": "https://www.youtube.com/channel/UCA9Wm919AcIoZ9_7V0uR1ug",
                "subs": "구독자 13.4만",
                "videos_n": "영상 977편",
                "desc": "K-POP·팝·밴드곡을 드럼 커버와 드럼악보 영상으로 올려요. 유료 악보 판매처는 영상 설명에서 안내하고, 이 앱에는 악보 이미지를 넣지 않았어요.",
            },
            {
                "key": "seyougdrum",
                "name": "세영드럼채널",
                "chip": "세영드럼채널(466곡)",
                "short": "세영드럼",
                "en": "Seyoung Drum",
                "handle": "@seyougdrum",
                "url": "https://www.youtube.com/channel/UC96up04Qm5OcshTzz0Vt92w",
                "subs": "구독자 5.84만",
                "videos_n": "영상 528편",
                "desc": "취미로 드럼을 치는 분들을 위해 쉽게 악보를 만들어 연주하는 채널이에요. 초보도 따라 칠 수 있는 [꿀잼드럼] 시리즈가 있어요.",
            },
            {
                "key": "alyeodrum",
                "name": "알려드럼채널",
                "chip": "알려드럼채널(1029곡)",
                "short": "알려드럼",
                "en": "DRUM-KOREA",
                "handle": "@DRUM-KOREA",
                "url": "https://www.youtube.com/channel/UCJPvv0hCRPskkLQwmi1AI2A",
                "subs": "구독자 28.5만",
                "videos_n": "영상 1,312편",
                "desc": "드럼을 알려 주는 채널이에요. Hotel California·It's Tricky 같은 팝·록 명곡과 K-POP 드럼 커버, 교재별 레슨 영상을 꾸준히 올려요.",
            },
        ],
    },
    {
        "key": "easy",
        "title": "쉬운 드럼 · 트로트",
        "desc": "악보 없이 쉽게 배우는 ‘쉬운드럼’ 교습과 트로트·성인가요 연주를 올리는 채널 1곳이에요.",
        "channels": [
            {
                "key": "incheondrum",
                "name": "인천쉬운드럼K뮤직",
                "chip": "인천쉬운드럼(1914곡)",
                "short": "인천쉬운드럼",
                "en": "Incheon Easy Drum K Music",
                "handle": "@인천쉬운드럼",
                "url": "https://www.youtube.com/channel/UCpOhIYoCDb0PaehSU46h2hQ",
                "subs": "구독자 8,830",
                "videos_n": "영상 3,442편",
                "desc": "인천 미추홀구의 드럼학원·드럼동호회 채널이에요. ‘쉬운드럼’ 교습법으로 중년 취미 드럼과 트로트·성인가요 연주, 동호회 공연 실황을 올려요.",
            },
        ],
    },
    {
        "key": "ccm",
        "title": "CCM · 찬양",
        "desc": "예배 찬양 드럼 전용 채널이에요. 가요·팝·밴드 커버 채널과 섞지 않고 따로 모았어요.",
        "channels": [
            {
                "key": "rladudaks",
                "name": "드럼을부탁해 김영만",
                "chip": "CCM·드럼을부탁해(747곡)",
                "short": "드럼을부탁해",
                "en": "Korea church drummer YM",
                "handle": "@rladudaks",
                "url": "https://www.youtube.com/channel/UCfyE0O0RM6X6nCZmZxv-bSg",
                "subs": "구독자 3.63만",
                "videos_n": "영상 1,368편",
                "desc": "드러머 김영만의 예배 찬양 드럼 채널이에요. 만나워십·나비워십 예배 찬양의 드럼 영상과 템포별 메트로놈 훈련, 드럼 클리닉 소식을 올려요.",
            },
        ],
    },
]


def load_channels_full():
    doc = json.loads(CHANNELS_FULL_JSON.read_text(encoding="utf-8"))
    chans = doc.get("channels") or []
    assert len(chans) == 6, f"channels_full.json 채널 6곳 아님: {len(chans)}"
    seen_ids = set()
    total = 0
    for ch in chans:
        key = ch["key"]
        assert key in CH_COUNTS_EXPECTED, key
        assert ch["count"] == len(ch["videos"]) == CH_COUNTS_EXPECTED[key], (key, ch["count"], len(ch["videos"]))
        assert ch.get("name") and ch.get("handle", "").startswith("@"), key
        for v in ch["videos"]:
            vid = v["id"]
            assert isinstance(vid, str) and len(vid) == 11, (key, vid)
            assert vid not in seen_ids, f"중복 영상 ID: {vid}"
            seen_ids.add(vid)
            assert str(v.get("t", "")).strip(), f"제목 없음: {vid}"
            assert re.match(r"^\d{1,2}:\d{2}(:\d{2})?$", str(v.get("d", ""))), (key, vid, v.get("d"))
        total += len(ch["videos"])
    assert total == CH_COUNTS_TOTAL, total
    assert len(seen_ids) == CH_COUNTS_TOTAL
    return doc, chans


def write_channels_js(chans):
    """6개 채널 롱폼 전체 5,648편 → work/jdrum-pwa/channels-data.js (index.html과 분리)."""
    payload = {
        "updated_at": CHANNEL_AS_OF,
        "total": sum(len(c["videos"]) for c in chans),
        "channels": chans,
    }
    js = "window.JDRUM_CHANNELS_FULL = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    js = js.replace("</", "<\\/")
    assert "다나존스" not in js, "channels-data.js에 금지 표기(다나존스)"
    assert "<script" not in js.lower()
    OUT_CHANNELS_JS.write_text(js, encoding="utf-8")
    return payload, len(js.encode("utf-8"))


def write_pad_data():
    """패드·스네어 연습 유튜브 196편 → mini-apps/abcdrum-practice/pad-data.js (index.html과 분리, 2026-12-30).
    슬림 필드: id · title · channel · lang(ISO 코드) · shorts · dur · grade(일치도) · cat(카테고리) · bpm(BPM 단서) ·
              nv · sv · bv(화면 확인: 악보 · R/L 스티킹 · BPM).
    영상 주소는 앱이 https://youtu.be/{id} 로 만들며, 정적 <a href> 는 넣지 않는다."""
    doc = json.loads(PAD_VIDEOS_JSON.read_text(encoding="utf-8"))
    vids = doc["videos"]
    assert len(vids) == PAD_VIDEOS_TOTAL, f"pad_videos.json 영상 {len(vids)}편 (196편이어야 함)"
    out, seen = [], set()
    for v in vids:
        vid = v["videoId"]
        assert re.match(r"^[A-Za-z0-9_-]{11}$", vid) and vid not in seen, f"영상 ID 이상/중복: {vid}"
        seen.add(vid)
        title = str(v.get("title") or "").strip()
        ch = str(v.get("channel") or "").strip()
        assert title and ch, f"제목/채널 없음: {vid}"
        lang = str(v.get("languageDetail") or v.get("language") or "EN").upper()
        ov = v.get("onscreen_verified") or {}
        dur = str(v.get("duration") or "").strip()
        if not dur:
            assert v.get("isShort"), f"길이 없는 일반 영상: {vid}"
        out.append({
            "id": vid,
            "title": title,
            "channel": ch,
            "lang": lang,
            "shorts": bool(v.get("isShort")),
            "dur": dur,
            "grade": v["match_grade"],
            "cat": v["category"],
            "bpm": str(v.get("bpm_hint") or "").strip(),
            "nv": bool(ov.get("notation")),
            "sv": bool(ov.get("sticking")),
            "bv": bool(ov.get("bpm")),
        })
    grades = Counter(x["grade"] for x in out)
    assert dict(grades) == PAD_GRADE_EXPECTED, f"일치도 분포 이상: {dict(grades)}"
    langs = Counter(x["lang"] for x in out)
    for k, n in PAD_LANG_EXPECTED.items():
        assert langs[k] == n, f"언어 {k} {langs[k]}편 != {n}편"
    assert len(out) - sum(PAD_LANG_EXPECTED.values()) == 36, "기타 언어 36편이 아닙니다"
    cats = Counter(x["cat"] for x in out)
    assert dict(cats) == PAD_CAT_EXPECTED, f"카테고리 분포 이상: {dict(cats)}"
    lines = [json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in out]
    js = "window.JDRUM_PAD_VIDEOS = [\n" + ",\n".join(lines) + "\n];\n"
    js = js.replace("</", "<\\/")
    assert "다나존스" not in js, "pad-data.js에 금지 표기(다나존스)"
    assert "<script" not in js.lower(), "pad-data.js에 스크립트 태그"
    OUT_PAD_JS.write_text(js, encoding="utf-8")
    return len(out), len(js.encode("utf-8"))


def channel_chips_html(chans):
    """2단계 · 채널 선택 칩 (전체일 때 8개: 전체 + ABC + 6개 채널)."""
    counts = {c["key"]: len(c["videos"]) for c in chans}
    out = [
        '          <button class="chip" type="button" data-ch="all" aria-pressed="true">전체</button>',
        f'          <button class="chip" type="button" data-ch="abcdrum" aria-pressed="false">ABC채널({CH_ABC_COUNT}곡)</button>',
    ]
    for g in CHANNEL_GROUPS:
        for c in g["channels"]:
            assert c["chip"].endswith(f'({counts[c["key"]]}곡)'), (c["chip"], counts[c["key"]])
            out.append(
                f'          <button class="chip" type="button" data-ch="{c["key"]}" aria-pressed="false">{esc(c["chip"])}</button>'
            )
    return "\n".join(out)


def channel_summary_html(chans):
    """전체 상태 상단: 채널별 곡 수 요약 (누르면 그 채널로 바로 이동)."""
    counts = {c["key"]: len(c["videos"]) for c in chans}
    out = [f'        <button class="chsumitem" type="button" data-chsum="abcdrum"><b>ABC채널</b><span>{CH_ABC_COUNT}곡</span></button>']
    for g in CHANNEL_GROUPS:
        for c in g["channels"]:
            cat = " ccm" if g["key"] == "ccm" else ""
            out.append(
                f'        <button class="chsumitem{cat}" type="button" data-chsum="{c["key"]}"><b>{esc(c["short"])}</b><span>{counts[c["key"]]}곡</span></button>'
            )
    return "\n".join(out)


def channel_heads_html():
    """선택한 채널(ABC 제외) 안내 블록 + 공식 유튜브 채널 열기 링크 1개 (6개 중 해당 채널만 표시)."""
    out = []
    for g in CHANNEL_GROUPS:
        for c in g["channels"]:
            assert c["url"].startswith("https://www.youtube.com/channel/"), c["url"]
            out.append(
                f'        <div class="chheadblock" data-chhead="{c["key"]}" data-cat="{g["key"]}" hidden>\n'
                f'          <h2 class="chheadname">{esc(c["name"])}</h2>\n'
                f'          <p class="chheadmeta">{esc(c["handle"])} · {esc(c["subs"])} · {esc(c["videos_n"])} · {esc(g["title"])}</p>\n'
                f'          <p class="chheaddesc">{esc(c["desc"])}</p>\n'
                f'          <a class="btn primary chlink" href="{esc(c["url"])}" target="_blank" rel="noopener"><svg class="glyph" aria-hidden="true"><use href="#glyph-link"></use></svg>유튜브 채널 열기</a>\n'
                f'        </div>'
            )
    return "\n".join(out)


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def fmt_dur(sec):
    if not sec:
        return ""
    return f"{int(sec) // 60}:{int(sec) % 60:02d}"


def load_archive():
    txt = SONGS_DATA_JS.read_text(encoding="utf-8")
    m = re.search(r"window\.ABDRUM_SONGS\s*=\s*(\[.*\])\s*;", txt, re.S)
    if not m:
        raise SystemExit("songs-data.js에서 window.ABDRUM_SONGS 배열을 찾지 못했습니다.")
    songs = json.loads(m.group(1))
    mm = re.search(r"window\.ABDRUM_META\s*=\s*(\{.*?\})\s*;", txt, re.S)
    meta = json.loads(mm.group(1)) if mm else {}
    return songs, meta


def validate_archive(archive, all_songs):
    by_id = {s["id"]: s for s in all_songs}
    errs = []
    seen = set()
    for i, s in enumerate(archive):
        for f in REQUIRED_ARCHIVE_FIELDS:
            if f not in s:
                errs.append(f"[{i}] 필드 누락: {f} ({s.get('title')})")
        if s.get("id") in seen:
            errs.append(f"중복 id: {s.get('id')}")
        seen.add(s.get("id"))
        src = by_id.get(s.get("id"))
        if not src:
            errs.append(f"songs.json에 없는 id: {s.get('id')} ({s.get('title')})")
        else:
            if src["title"] != s.get("title"):
                errs.append(f"제목 불일치: {s.get('title')} != {src['title']}")
            if src["artist"] != s.get("artist"):
                errs.append(f"아티스트 불일치: {s.get('artist')} != {src['artist']}")
        if s.get("rhythm_key") not in RHYTHM_SHORT:
            errs.append(f"알 수 없는 rhythm_key: {s.get('rhythm_key')} ({s.get('title')})")
        if s.get("url") != f"https://youtu.be/{s.get('id')}":
            errs.append(f"url 형식 이상: {s.get('url')}")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(s.get("added_date", ""))):
            errs.append(f"added_date 형식 이상: {s.get('added_date')}")
        if not isinstance(s.get("bpm_est"), (int, type(None))):
            errs.append(f"bpm_est 형식 이상: {s.get('bpm_est')}")
        if not str(s.get("tip", "")).strip():
            errs.append(f"tip 비어 있음: {s.get('title')}")
    if errs:
        raise SystemExit("archive 검증 실패:\n  - " + "\n  - ".join(errs))


def build_backlog(archive, all_songs):
    arch_ids = {s["id"] for s in archive}
    items = []
    for s in all_songs:
        if s["id"] in arch_ids:
            continue
        items.append({
            "rank": s["rank"],
            "id": s["id"],
            "title": s["title"],
            "artist": s["artist"],
            "genre": s["genre"],
            "dur": s.get("dur"),
            "url": s["url"],
            "added_date": None,
            "rhythm_key": None,
            "bpm_est": None,
            "tip": "",
        })
    doc = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "note": "오늘의 아카이브(songs-data.js)에 아직 안 담긴 JDrum 대기 곡. 매일 10곡씩 골라 rhythm_key/bpm_est/tip/added_date를 채워 songs-data.js에 옮기면 됩니다. 643곡 전체는 JDrum 아카이브 탭에 이미 모두 들어 있습니다.",
        "count": len(items),
        "fields": ["rank", "id", "title", "artist", "genre", "dur", "url", "added_date", "rhythm_key", "bpm_est", "tip"],
        "songs": items,
    }
    OUT_BACKLOG.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    return doc


def make_volumes(all_songs):
    ordered = sorted(all_songs, key=lambda s: s["rank"])
    vols = []
    start = 0
    while start < len(ordered):
        chunk = ordered[start:start + VOL_SIZE]
        vol = len(vols) + 1
        vols.append({
            "vol": vol,
            "first": chunk[0]["rank"],
            "last": chunk[-1]["rank"],
            "count": len(chunk),
        })
        start += VOL_SIZE
    assert sum(v["count"] for v in vols) == len(all_songs)
    return vols


def vol_chips_html(vols):
    out = []
    for v in vols:
        label = f'{v["vol"]}권 {v["first"]}~{v["last"]}번'
        out.append(
            f'          <button class="chip vol" type="button" data-vol="{v["vol"]}" data-label="{esc(label)}" '
            f'aria-pressed="false" aria-label="{esc(label + " " + str(v["count"]) + "곡")}">'
            f'<b>{v["vol"]}권</b> <small>{v["first"]}~{v["last"]}</small></button>'
        )
    return "\n".join(out)


def orig_sample_cards_html():
    """무료 맛보기 섹션 카드 3장 — JDrum 연습실 오리지널 연습곡 3종 (2027-01-01).
    기성곡 채보(81곡)와 섞지 않고 별도 섹션으로 보여 준다. 누르면 data-orig-open → 악보 뷰어 모달."""
    out = []
    for o in ORIG_SAMPLES:
        aria = f"{o['title']} 드럼악보 무료 맛보기 바로 보기"
        out.append(
            f'        <button class="origcard" type="button" data-orig-open="{esc(o["id"])}" aria-label="{esc(aria)}">\n'
            f'          <span class="origbadge">{esc(o["badge"])}</span>\n'
            f'          <span class="origtitle"><span class="origno">{esc(o["no"])}</span> {esc(o["title"])}</span>\n'
            f'          <span class="origmeta">{esc(o["meta"])}</span>\n'
            f'          <span class="origopen">악보 보기 · A4 {o["pages"]}쪽</span>\n'
            f'        </button>'
        )
    return "\n".join(out)


def pdf_btn_html(video_id, aria_title, artist):
    """채보 완료 곡의 악보 버튼.
    · 2027-01-01 부터 기성곡은 전부(81/81) '🔒 레슨·회원 전용' 배지 — 누르면 회원 안내 모달만
      (PUBLIC_SAMPLE_IDS 는 빈 튜플이라 아래 '무료 맛보기' 분기는 쓰이지 않는다 — 무료 맛보기는 오리지널 3종 섹션)
    · 미채보 곡 → 회색 'PDF' 채보 요청(복사) 버튼
    (두 줄 배지는 CSS flex-column — textContent 는 '🔒 레슨·회원 전용' 그대로)"""
    if video_id in PUBLIC_SAMPLE_IDS:
        aria = f"{aria_title} 드럼악보 무료 맛보기 바로 보기"
        return (f'<button class="chip pdf on smp" type="button" data-pdf="sample" data-score-open="{esc(video_id)}" '
                f'aria-label="{esc(aria)}"><span class="cl1">무료 </span><span class="cl2">맛보기</span></button>')
    if video_id in TRANSCRIBED:
        aria = f"{aria_title} 드럼악보 레슨·회원 전용 안내 보기"
        return (f'<button class="chip pdf lock" type="button" data-pdf="locked" data-member-gate="{esc(video_id)}" '
                f'aria-label="{esc(aria)}"><span class="cl1">🔒 레슨·</span><span class="cl2">회원 전용</span></button>')
    aria = f"{aria_title} 드럼악보 PDF 채보 요청 — 요청 문구 복사"
    return (
        f'<button class="chip pdf req" type="button" data-pdf="req" data-vid="{esc(video_id)}" '
        f'data-t="{esc(aria_title)}" data-a="{esc(artist)}" aria-label="{esc(aria)}">PDF</button>'
    )


def archive_card(s, idx):
    g = s["genre"]
    gc = GENRE_CLASS.get(g, "g-kayo")
    rk = s.get("rhythm_key") or ""
    rname = RHYTHM_SHORT.get(rk, "")
    search = f'{s["title"]} {s["artist"]} {g}'.lower()
    bpm_txt = f'추정 {s["bpm_est"]} BPM' if s.get("bpm_est") else "BPM 미정"
    title_html = f'<a class="stitle" href="{esc(s["url"])}" target="_blank" rel="noopener" aria-label="{esc(s["title"] + " — " + s["artist"] + " (유튜브에서 열기)")}">{esc(s["title"])}</a>'
    rb_html = ""
    if rk:
        bpm_attr = f' data-bpm="{s["bpm_est"]}"' if s.get("bpm_est") else ""
        rb_html = (f'<button class="rb" type="button" data-rk="{esc(rk)}"{bpm_attr}>리듬 · {esc(rname)}'
                   f'<svg class="glyph" aria-hidden="true"><use href="#glyph-chevron-right"></use></svg></button>')
    pdf_btn = pdf_btn_html(s["id"], s["title"], s["artist"])
    return (
        f'        <article class="song card" data-id="{esc(s["id"])}" data-title="{esc(s["title"])}" data-artist="{esc(s["artist"])}" '
        f'data-genre="{esc(g)}" data-added="{esc(s["added_date"])}" data-rk="{esc(rk)}" data-search="{esc(search)}">\n'
        f'          <div class="shead">\n'
        f'            <span class="rank">{idx:02d}</span>\n'
        f'            <div class="sname">\n'
        f'              {title_html}\n'
        f'              <p class="smeta"><span class="dot {gc}"></span>{esc(g)} · {esc(s["artist"])} · {fmt_dur(s.get("dur"))}</p>\n'
        f'            </div>\n'
        f'          </div>\n'
        f'          <div class="srow">{rb_html}<span class="bpmest">{esc(bpm_txt)}</span>'
        f'<span class="added">{esc(s["added_date"])} 추가</span></div>\n'
        f'          <p class="tip">팁 · {esc(s["tip"])}</p>\n'
        f'          <div class="sctl">\n'
        f'            <button class="chip st" type="button" data-st="doing" aria-pressed="false">연습 중</button>\n'
        f'            <button class="chip st" type="button" data-st="done" aria-pressed="false">완곡</button>\n'
        f'            {pdf_btn}\n'
        f'            <label class="goalbox"><span>목표</span><input class="goal" type="text" inputmode="numeric" maxlength="3" placeholder="BPM" aria-label="목표 BPM"></label>\n'
        f'          </div>\n'
        f'          <input class="memo" type="text" maxlength="120" placeholder="메모 — 예: 후렴 필인 천천히" aria-label="연습 메모">\n'
        f'        </article>'
    )


def browse_row(s, archived, vol_no):
    g = s["genre"]
    gc = GENRE_CLASS.get(g, "g-kayo")
    dur = fmt_dur(s.get("dur"))
    meta = f'<span class="dot {gc}" aria-hidden="true"></span>{esc(g)} · {esc(s["artist"])}'
    if dur:
        meta += f" · {esc(dur)}"
    if archived:
        meta += " · 곡장"
    q = f'{s["rank"]} {s["title"]} {s["artist"]} {g}'.lower()
    aria = f'{s["title"]} — {s["artist"]} (유튜브에서 열기)'
    pdf_done = s["id"] in TRANSCRIBED
    pdf_state = "sample" if s["id"] in PUBLIC_SAMPLE_IDS else ("locked" if pdf_done else "none")
    return (
        f'    <li class="row" data-id="{esc(s["id"])}" data-g="{esc(g)}" data-r="{s["rank"]}" data-vol="{vol_no}" '
        f'data-d="{s.get("dur") or 0}" data-q="{esc(q)}" data-title="{esc(s["title"])}" data-artist="{esc(s["artist"])}" '
        f'data-pdf="{pdf_state}">\n'
        f'      <span class="rank">{s["rank"]}</span>\n'
        f'      <a class="hit" href="https://youtu.be/{esc(s["id"])}" target="_blank" rel="noopener" aria-label="{esc(aria)}">\n'
        f'        <span class="stitle">{esc(s["title"])}</span>\n'
        f'        <span class="smeta">{meta}</span>\n'
        f'      </a>\n'
        f'      <button class="chip st" type="button" data-st="doing" aria-pressed="false" aria-label="{esc(s["title"])} 연습 중으로 표시">연습 중</button>\n'
        f'      <button class="chip st" type="button" data-st="done" aria-pressed="false" aria-label="{esc(s["title"])} 완곡으로 표시">완곡</button>\n'
        f'      {pdf_btn_html(s["id"], s["title"], s["artist"])}\n'
        f'    </li>'
    )


def main():
    import shutil
    WORK.mkdir(parents=True, exist_ok=True)
    # 최신 원본 복사 (다른 작업이 mini-apps/abcdrum-practice 를 고치면 여기서 읽어 온다 — 읽기 전용)
    shutil.copyfile(SRC_MINI_APP / "songs-data.js", WORK / "songs-data.js")
    SCORES_DIR.mkdir(exist_ok=True)
    # 공개 저장소 scores/ 에는 **오리지널 연습곡 3종 webp 만** 둔다 (2027-01-01 저작권 리스크 0% 전환).
    #   · 기성곡(검수 완료 TRANSCRIBED 81곡 + 뮤즈 미검수 포함) 악보 webp 는 공개 서버에서 모두 지운다 → 직접 URL 404.
    #     원본은 work/abcdrump-miniapp/assets/scores/ 와 비공개 드라이브/내 PDF 문서함에 그대로 보존돼 있음을 확인한다.
    for _vid in LOCKED_IDS:
        assert (SCORES_SRC_DIR / f"{_vid}.webp").exists(), f"원본 webp 백업 없음: {_vid}"
    for o in ORIG_SAMPLES:
        f = ORIG_SAMPLE_DIR / f"{o['id']}.webp"
        assert f.exists(), f"오리지널 샘플 원본 webp 없음: {f}"
        shutil.copyfile(f, SCORES_DIR / f"{o['id']}.webp")
    _orig_ids = {o["id"] for o in ORIG_SAMPLES}
    for pub in sorted(SCORES_DIR.glob("*.webp")):
        if pub.stem not in _orig_ids:
            pub.unlink()

    songs_doc = json.loads(SONGS_JSON.read_text(encoding="utf-8"))
    all_songs = songs_doc["songs"]
    archive, meta = load_archive()
    validate_archive(archive, all_songs)
    backlog = build_backlog(archive, all_songs)

    assert len(all_songs) == 643, len(all_songs)
    assert len({s["id"] for s in all_songs}) == 643, "songs.json id 중복"
    ordered = sorted(all_songs, key=lambda s: s["rank"])
    assert [s["rank"] for s in ordered] == list(range(1, len(ordered) + 1)), "songs.json rank가 1..N 연속이 아닙니다"
    by_id = {s["id"]: s for s in all_songs}
    arch_sorted = sorted(archive, key=lambda s: (-int(s["added_date"].replace("-", "")), by_id[s["id"]]["rank"]))
    arch_ids = {a["id"] for a in archive}

    volumes = make_volumes(all_songs)
    rank_to_vol = {}
    for v in volumes:
        for r in range(v["first"], v["last"] + 1):
            rank_to_vol[r] = v["vol"]

    cards_html = "\n".join(archive_card(a, i + 1) for i, a in enumerate(arch_sorted))
    rows_html = "\n".join(browse_row(s, s["id"] in arch_ids, rank_to_vol[s["rank"]]) for s in ordered)
    vol_chips = vol_chips_html(volumes)
    ch_full_doc, ch_full = load_channels_full()
    ch_js_payload, ch_js_bytes = write_channels_js(ch_full)
    pad_total, pad_js_bytes = write_pad_data()
    channel_chips = channel_chips_html(ch_full)
    channel_summary = channel_summary_html(ch_full)
    channel_heads = channel_heads_html()
    flat_channels = [c for g in CHANNEL_GROUPS for c in g["channels"]]
    assert len(flat_channels) == 6, len(flat_channels)
    assert {c["key"] for c in flat_channels} == set(CH_COUNTS_EXPECTED), sorted(c["key"] for c in flat_channels)

    # 2027-01-01 가요 / 팝·록 탭 분리 — 곡 단위 분류 건수 (가요 + 팝·록 === 3,630)
    cover_split = compute_cover_split(all_songs, ch_full)
    assert cover_split["gayo_total"] + cover_split["pop_total"] == CH_COVER_TOTAL == 3630
    print(f"[build] 가요·팝·록 분리: 가요 {cover_split['gayo_total']:,}곡 + 팝·록 {cover_split['pop_total']:,}곡 = {cover_split['cover_total']:,}곡 "
          f"(ABC 팝·록 {cover_split['abc_pop']} · 채널별 팝·록 {cover_split['pop_by_ch']} · ABC 가요 {cover_split['abc_gayo']})")

    scores = {}
    for vid, tr in TRANSCRIBED.items():
        assert isinstance(tr.get("pages"), int) and tr["pages"] >= 1
        assert tr.get("prefix") == f"scores/{vid}"
        assert (ROOT / tr["pdf"]).exists(), f"TRANSCRIBED[{vid}] 원본 PDF 없음: {tr['pdf']}"
        assert (SCORES_SRC_DIR / f"{vid}.webp").exists(), f"원본 보관 webp 없음(assets/scores): {vid}"
        if vid not in PUBLIC_SAMPLE_IDS:
            continue  # 2027-01-01: 기성곡은 전부 잠금 — 이미지 경로를 공개 index.html 에 넣지 않는다
        assert (SCORES_DIR / f"{vid}.webp").exists(), f"scores/{vid}.webp 없음"
        scores[vid] = {
            "title": tr["title"], "artist": tr["artist"], "version": tr.get("version", ""),
            "pages": tr["pages"], "prefix": tr["prefix"], "src": f"scores/{vid}.webp",
        }
    assert set(scores.keys()) == set(PUBLIC_SAMPLE_IDS) == set(), list(scores.keys())
    locked = {vid: {"title": TRANSCRIBED[vid]["title"], "artist": TRANSCRIBED[vid]["artist"], "pages": TRANSCRIBED[vid]["pages"]}
              for vid in LOCKED_IDS}
    assert len(locked) == len(TRANSCRIBED) == 109, len(locked)
    # 오리지널 맛보기 3종 — 기성곡 81곡(locked/scores)과 섞지 않고 따로 내보낸다
    orig_payload = {o["id"]: {
        "no": o["no"], "title": o["title"], "meta": o["meta"], "level": o["level"],
        "meter": o["meter"], "bpm": o["bpm"], "bars": o["bars"], "pages": o["pages"],
        "src": o["src"], "badge": o["badge"], "artist": "JDrum 연습실 오리지널",
    } for o in ORIG_SAMPLES}
    orig_cards_html = orig_sample_cards_html()
    SCORE_TOTAL_SONGS = len(TRANSCRIBED)
    SCORE_TOTAL_PAGES = sum(tr["pages"] for tr in TRANSCRIBED.values())
    scores_json = json.dumps(scores, ensure_ascii=False)
    locked_json = json.dumps(locked, ensure_ascii=False)
    orig_json = json.dumps(orig_payload, ensure_ascii=False)
    drive_pdf_json = json.dumps(DRIVE_PDF, ensure_ascii=False)

    ALL_TOTAL = len(all_songs) + CH_COUNTS_TOTAL + pad_total     # 643 + 5,648 + 196 = 6,487
    assert ALL_TOTAL == 6487, ALL_TOTAL

    html_out = TEMPLATE.read_text(encoding="utf-8")
    for k, v in [
        ("{{CSS}}", CSS.read_text(encoding="utf-8")),
        ("{{APP_JS}}", APPJS.read_text(encoding="utf-8")),
        ("{{SCORES_JSON}}", scores_json),
        ("{{LOCKED_JSON}}", locked_json),
        ("{{ORIG_JSON}}", orig_json),
        ("{{ORIG_SAMPLE_CARDS}}", orig_cards_html),
        ("{{DRIVE_PDF_JSON}}", drive_pdf_json),
        ("{{SCORE_TOTAL_SONGS}}", str(SCORE_TOTAL_SONGS)),
        ("{{SCORE_TOTAL_PAGES}}", str(SCORE_TOTAL_PAGES)),
        ("{{VOL_CHIPS}}", vol_chips),
        ("{{CHANNEL_CHIPS}}", channel_chips),
        ("{{CHANNEL_SUMMARY}}", channel_summary),
        ("{{CHANNEL_HEADS}}", channel_heads),
        ("{{CHANNEL_AS_OF}}", CHANNEL_AS_OF),
        ("{{CH_ALL_TOTAL}}", f"{CH_ALL_TOTAL:,}"),
        ("{{CH_COVER_TOTAL}}", f"{CH_COVER_TOTAL:,}"),
        ("{{CH_GAYO_TOTAL}}", f"{cover_split['gayo_total']:,}"),
        ("{{CH_POP_ROCK_TOTAL}}", f"{cover_split['pop_total']:,}"),
        ("{{CH_CCM_TOTAL}}", f"{CH_CCM_TOTAL:,}"),
        ("{{CH_EASY_TOTAL}}", f"{CH_EASY_TOTAL:,}"),
        ("{{CH_ABC_COUNT}}", str(CH_ABC_COUNT)),
        ("{{CH_FULL_TOTAL}}", f"{CH_COUNTS_TOTAL:,}"),
        ("{{ALL_TOTAL}}", f"{ALL_TOTAL:,}"),
        ("{{PAD_TOTAL}}", str(pad_total)),
        ("{{ARCHIVE_CARDS}}", cards_html),
        ("{{VROWS}}", rows_html),
        ("{{ARCHIVE_COUNT}}", str(len(archive))),
        ("{{TOTAL_COUNT}}", str(len(all_songs))),
        ("{{BACKLOG_COUNT}}", str(backlog["count"])),
        ("{{STATIC_SONGS}}", str(len(all_songs))),
    ]:
        html_out = html_out.replace(k, v)
    OUT_HTML.write_text(html_out, encoding="utf-8")

    # ── 검증 (PWA) ──
    song_a = re.findall(r'<a class="hit" href="https://youtu\.be/([A-Za-z0-9_-]{11})" target="_blank" rel="noopener"', html_out)
    card_a = re.findall(r'<a class="stitle" href="https://youtu\.be/([A-Za-z0-9_-]{11})" target="_blank" rel="noopener"', html_out)
    row_ids = re.findall(r'<li class="row" data-id="([A-Za-z0-9_-]+)"', html_out)
    card_ids = re.findall(r'<article class="song card" data-id="([A-Za-z0-9_-]+)"', html_out)
    all_ids = {s["id"] for s in all_songs}

    print(f"[build] index.html {len(html_out.encode('utf-8')):,} bytes")
    print(f"[build] ABC채널 {len(all_songs)}곡 · 오늘의 아카이브 {len(archive)}곡 · 대기 {backlog['count']}곡")
    print(f"[build] 정적 <a href=youtu.be>: 행 {len(song_a)}개 + 카드 {len(card_a)}개 · 인기 채널 {ch_js_payload['total']:,}편 · 패드 {pad_total}편 → 총 {ALL_TOTAL:,}곡/편")
    print(f"[build] 채보 완료 {len(TRANSCRIBED)}곡({SCORE_TOTAL_PAGES}쪽) · 기성곡 무료 맛보기 {len(PUBLIC_SAMPLE_IDS)}곡 · 레슨·회원 전용 {len(LOCKED_IDS)}곡 · 오리지널 맛보기 {len(ORIG_SAMPLES)}종 · scores/ {len(list(SCORES_DIR.glob('*.webp')))}개 파일")
    print(f"[build] 비공개 드라이브 PDF 링크 {len(DRIVE_PDF)}/{len(TRANSCRIBED)}곡 (잠금 모달 {len(LOCKED_IDS) - len(DRIVE_MISSING)}/{len(LOCKED_IDS)}곡)")

    assert len(song_a) == len(all_songs) and len(set(song_a)) == len(all_songs) and set(song_a) == all_ids, f"ABC {len(all_songs)}곡 전부가 <a href> 가 아닙니다"
    assert len(row_ids) == len(all_songs) and set(row_ids) == all_ids
    assert len(card_ids) == len(archive) and set(card_ids) == arch_ids
    assert len(card_a) == len(archive), f"오늘의 아카이브 카드 링크 {len(card_a)} != {len(archive)}"
    assert "data-open=" not in html_out and 'class="hit" type="button"' not in html_out, "시트로 여는 버튼이 남아 있습니다"
    assert 'href="prompt:' not in html_out and "pickle://" not in html_out and "prompt:JDrum" not in html_out, "prompt:/pickle: 링크가 남아 있습니다"
    assert "피클" not in html_out and "정재오" not in html_out, "피클 전용 문구/이름이 남아 있습니다"
    assert "다나존스" not in html_out, "금지 표기(다나존스)"
    assert "존스뮤직" not in html_out, "드럼 웹앱에 라이브카페 표기(존스뮤직라이브카페)가 남아 있습니다"
    for jt in ("songs-data.js", "channels-data.js", "pad-data.js"):
        t = (WORK / jt).read_text(encoding="utf-8")
        assert "다나존스" not in t, f"{jt}에 금지 표기"
        assert "존스뮤직" not in t, f"{jt}에 라이브카페 표기(존스뮤직)"
    _drv_urls = re.findall(r"https?://\S*drive\.google\.com\S*", html_out)
    assert [u.rstrip("'\"") for u in _drv_urls] == ["https://drive.google.com/file/d/"], f"드라이브 링크는 🔒 모달의 관리자 PDF 열기 하나만 허용: {_drv_urls[:5]}"
    assert "akbosharp" not in html_out, "외부 PDF 구매 링크가 남아 있습니다"
    assert DRIVE_LINKS_FILE.name not in html_out and str(_drive_raw.get("folder_id", "\0")) not in html_out, "드라이브 폴더 ID 가 공개 페이지에 있습니다"
    assert "🔑 관리자 PDF 열기" in html_out and "비공개 드라이브 · 소유자 구글 계정 전용" in html_out, "🔒 모달 관리자 PDF 안내 문구 누락"
    assert "i.ytimg.com" not in html_out, "외부 이미지 URL"
    assert "{{" not in html_out, "치환되지 않은 템플릿 자리표시자"
    assert '<link rel="manifest" href="manifest.json">' in html_out and 'name="theme-color" content="#111111"' in html_out
    assert "JDrum 연습실" in html_out
    assert "window.JDRUM_SCORES = " in html_out and "window.JDRUM_LOCKED = " in html_out and "window.JDRUM_CHANNELS_FULL = " not in html_out and "window.JDRUM_PAD_VIDEOS = " not in html_out
    _sc_line = [l for l in html_out.splitlines() if l.startswith("window.JDRUM_SCORES = ")]
    _lk_line = [l for l in html_out.splitlines() if l.startswith("window.JDRUM_LOCKED = ")]
    _or_line = [l for l in html_out.splitlines() if l.startswith("window.JDRUM_ORIG_SAMPLES = ")]
    assert len(_sc_line) == 1 and len(_lk_line) == 1 and len(_or_line) == 1
    _sc_obj = json.loads(_sc_line[0].split(" = ", 1)[1].rstrip(";"))
    _lk_obj = json.loads(_lk_line[0].split(" = ", 1)[1].rstrip(";"))
    _or_obj = json.loads(_or_line[0].split(" = ", 1)[1].rstrip(";"))
    assert _sc_obj == {}, f"기성곡 무료 맛보기 0 — JDRUM_SCORES 는 빈 객체여야 함: {list(_sc_obj.keys())}"
    assert set(_lk_obj.keys()) == set(LOCKED_IDS) and len(_lk_obj) == len(TRANSCRIBED) == 109, f"JDRUM_LOCKED {len(_lk_obj)}곡 != {len(LOCKED_IDS)}"
    assert list(_or_obj.keys()) == [o["id"] for o in ORIG_SAMPLES] and len(_or_obj) == 3, f"JDRUM_ORIG_SAMPLES 3종: {list(_or_obj.keys())}"
    for _o in ORIG_SAMPLES:
        _e = _or_obj[_o["id"]]
        assert _e["title"] == _o["title"] and _e["meta"] == _o["meta"] and _e["src"] == _o["src"] and _e["pages"] == 1 and _e["badge"] == "JDrum 연습실 오리지널", _e
    assert "4/4 · ♩=90 · 16마디" in _or_obj["sample_orig_01"]["meta"] and "4/4 · ♩=100 · 16마디" in _or_obj["sample_orig_02"]["meta"] and "12/8 · ♩.=66 · 16마디" in _or_obj["sample_orig_03"]["meta"]
    _dr_line = [l for l in html_out.splitlines() if l.startswith("window.JDRUM_DRIVE_PDF = ")]
    assert len(_dr_line) == 1, "window.JDRUM_DRIVE_PDF 1줄 필요"
    _dr_obj = json.loads(_dr_line[0].split(" = ", 1)[1].rstrip(";"))
    assert _dr_obj == DRIVE_PDF and len(_dr_obj) == len(TRANSCRIBED), f"JDRUM_DRIVE_PDF {len(_dr_obj)}곡 != TRANSCRIBED {len(TRANSCRIBED)}곡"
    assert all(v in _dr_obj for v in LOCKED_IDS), "잠금 곡 JDRUM_DRIVE_PDF 누락"

    for _vid in LOCKED_IDS:
        assert f"scores/{_vid}" not in html_out, f"잠금 곡 이미지 경로가 index.html 에 있습니다: {_vid}"
        assert set(_lk_obj[_vid].keys()) == {"title", "artist", "pages"}, f"JDRUM_LOCKED[{_vid}] 에 이미지 경로 금지"
    assert f"{SCORE_TOTAL_SONGS}곡·{SCORE_TOTAL_PAGES}쪽" in html_out, "회원 안내 곡/쪽 수"
    assert '<script src="channels-data.js"></script>' in html_out and '<script src="pad-data.js"></script>' in html_out and '<script src="songs-data.js"></script>' in html_out

    ch_js_text = OUT_CHANNELS_JS.read_text(encoding="utf-8")
    assert ch_js_text.count('"id":"') == CH_COUNTS_TOTAL == 5648, "channels-data.js 영상 수"
    pad_js_text = OUT_PAD_JS.read_text(encoding="utf-8")
    assert pad_js_text.count('"id":"') == PAD_VIDEOS_TOTAL == 196, "pad-data.js 영상 수"
    assert "youtu.be" not in pad_js_text and "http" not in pad_js_text, "pad-data.js에 주소 금지(앱이 videoId로 만든다)"

    # 2027-01-01 저작권 리스크 0% 전환: 기성곡 81곡 전원 '🔒 레슨·회원 전용' 배지 · 기성곡 '무료 맛보기' 배지 0개
    exp_sample = sum(1 for s in all_songs if s["id"] in PUBLIC_SAMPLE_IDS) + sum(1 for a in archive if a["id"] in PUBLIC_SAMPLE_IDS)
    assert exp_sample == 0, exp_sample
    assert html_out.count('class="chip pdf on smp"') == 0, f"기성곡 무료 맛보기 버튼 남음: {html_out.count('class=\"chip pdf on smp\"')}"
    exp_lock = sum(1 for s in all_songs if s["id"] in TRANSCRIBED and s["id"] not in PUBLIC_SAMPLE_IDS) + sum(1 for a in archive if a["id"] in TRANSCRIBED and a["id"] not in PUBLIC_SAMPLE_IDS)
    assert html_out.count('class="chip pdf lock"') == exp_lock, f"레슨·회원 전용 버튼 수 {html_out.count('class="chip pdf lock"')} != {exp_lock}"
    _so = re.findall(r'data-score-open="([A-Za-z0-9_-]{11})"', html_out)
    assert not _so, f"기성곡 data-score-open 버튼이 남아 있습니다: {sorted(set(_so))[:5]}"
    # 오리지널 맛보기 3종 섹션 — 카드 3장 · 오리지널 ID 3개 · 배지 'JDrum 연습실 오리지널' 3회
    assert html_out.count('id="origSamples"') == 1, "무료 맛보기 섹션 누락"
    _oo = re.findall(r'data-orig-open="(sample_orig_0[123])"', html_out)
    assert _oo == ["sample_orig_01", "sample_orig_02", "sample_orig_03"], f"오리지널 맛보기 카드 3장이 아닙니다: {_oo}"
    assert html_out.count('class="origbadge">JDrum 연습실 오리지널</span>') == 3, "오리지널 배지 3장 누락"
    for _t in ("기본 8비트 그루브 &amp; 4마디 필인", "16비트 펑크 &amp; 리듬 변형 연습", "12/8 슬로우 록 &amp; 셔플 연습", "오리지널 맛보기 3종", "초급 · 4/4 · ♩=90 · 16마디", "중급 · 4/4 · ♩=100 · 16마디", "입문~중급 · 12/8 · ♩.=66 · 16마디"):
        assert _t in html_out, f"오리지널 맛보기 문구 누락: {_t}"
    assert html_out.count('scores/sample_orig_0') >= 3, "오리지널 샘플 이미지 경로 누락"
    assert "맛보기 3곡은" not in html_out, "낡은 모달 문구(맛보기 3곡은)가 남아 있습니다"
    assert "오리지널 연습곡 3종은 ‘무료 맛보기’에서 바로 열어 볼 수 있어요." in html_out, "모달 무료 맛보기 안내 문구 누락"
    _mg = re.findall(r'data-member-gate="([A-Za-z0-9_-]{11})"', html_out)
    # +1 = 추천 채보 카드(template, 4odee6N7Ze0). 인기 채널 행(JS 동적: Ra_uCzyNRfE·50MSofrFuaA 포함)은 정적 HTML 밖
    _static_locked = {s["id"] for s in all_songs if s["id"] in LOCKED_IDS} | {a["id"] for a in archive if a["id"] in LOCKED_IDS} | {"4odee6N7Ze0"}
    assert len(_mg) == exp_lock + 1 and set(_mg) == _static_locked, f"data-member-gate 수 {len(_mg)} != {exp_lock + 1}"
    assert html_out.count('id="memberGate"') == 1 and 'id="mgTitle"' in html_out and 'id="mgClose"' in html_out
    assert html_out.count("https://www.spacecloud.kr/space/83678") >= 1, "레슨·회원 안내 링크 없음"
    for _kw in ("레슨회원", "악보회원", "무료 사용", "계좌이체", "가입·입금 계좌 안내: JDrum 연습실 문의", "JDrum 연습실 레슨·수강 회원 전용", "JDrum 연습실 안내"):
        assert _kw in html_out, f"회원 안내 문구 누락: {_kw}"
    # 미채보 곡 회색 'PDF' 요청(복사) 버튼 — ABC 행(643 안) + 오늘의 아카이브 카드
    exp_req = sum(1 for s in all_songs if s["id"] not in TRANSCRIBED) + sum(1 for a in archive if a["id"] not in TRANSCRIBED)
    assert html_out.count('class="chip pdf req"') == exp_req + 1, f"PDF 요청 버튼 수(정적 {exp_req} + JS 템플릿 1) {html_out.count('class=\"chip pdf req\"')} != {exp_req + 1}"
    assert 'class="chip pdf"' not in html_out, "채보 완료·요청 어느 쪽도 아닌 PDF 버튼이 남아 있습니다"
    req_btns = re.findall(r'<button class="chip pdf req" type="button" data-pdf="req" data-vid="([A-Za-z0-9_-]{11})" data-t="([^"]*)" data-a="([^"]*)"', html_out)
    assert len(req_btns) == exp_req, f"PDF 요청 버튼 속성 누락: {len(req_btns)} != {exp_req}"
    assert not [vid for vid, _t, a in req_btns if not a.strip()], "PDF 요청 버튼에 아티스트/채널명이 비어 있습니다"
    req_ids = [vid for vid, _t, _a in req_btns]
    assert "98AsWOh-Nug" not in req_ids, "채보 완료한 98AsWOh-Nug에 회색 요청 버튼이 남아 있습니다"
    assert 'data-vid="98AsWOh-Nug"' not in html_out
    assert html_out.count('data-id="98AsWOh-Nug"') == 1
    assert all(vid not in TRANSCRIBED for vid in req_ids), "채보 완료 곡에 요청 버튼이 남아 있습니다"
    for vid in archive[0:3]:
        pass

    expected_score_files = sorted(f"{o['id']}.webp" for o in ORIG_SAMPLES)
    actual_score_files = sorted(p.name for p in SCORES_DIR.iterdir() if p.is_file())
    assert actual_score_files == expected_score_files, f"공개 scores/ 는 오리지널 3종만이어야 합니다: {actual_score_files}"
    _locked_left = sorted(n for n in actual_score_files if Path(n).stem in set(LOCKED_IDS) | set(PUBLIC_SAMPLE_IDS))
    assert not _locked_left, f"공개 scores/ 에 기성곡 파일이 남아 있습니다: {_locked_left}"
    score_bytes = sum((SCORES_DIR / n).stat().st_size for n in expected_score_files)
    assert score_bytes > 0
    assert html_out.count('id="scoreViewer"') == 1 and 'id="svDrive"' not in html_out and 'id="svPrompt"' not in html_out

    assert html_out.count(FILL_BOOK_URL) == 1
    assert 'id="fillBook"' in html_out
    assert CHANNEL_AS_OF and html_out.count('class="btn primary chlink"') == 6
    assert html_out.count('href="https://www.youtube.com/channel/') == 6
    assert f'<a class="btn primary" id="padRefOpen" href="{PAD_REF_URL}" target="_blank" rel="noopener">' in html_out
    assert html_out.count("https://youtu.be/47adS7JIj4c") >= 1
    seg_cats = re.findall(r'<button class="segbtn" id="segCat[A-Za-z]+" type="button" role="tab" aria-selected="(?:true|false)" data-cat="([^"]+)"', html_out)
    assert seg_cats == ["all", "gayo", "pop", "easy", "ccm", "yt"], seg_cats
    assert f'data-cat="gayo"' in html_out and f'>{cover_split["gayo_total"]:,}곡</span>' in html_out, "가요 탭 건수 자리표시자"
    assert f'data-cat="pop"' in html_out and f'>{cover_split["pop_total"]:,}곡</span>' in html_out, "팝·록 탭 건수 자리표시자"
    assert 'id="segCatCover"' not in html_out, "옛 가요·팝·밴드 탭이 남아 있습니다"
    ch_opts = re.findall(r'<button class="chip" type="button" data-ch="([^"]+)"', html_out)
    assert ch_opts == ["all", "abcdrum", "boogie", "atthedrum", "seyougdrum", "alyeodrum", "incheondrum", "rladudaks"], ch_opts
    tabs = re.findall(r'<button class="tab" type="button" role="tab" id="tabbtn-[^"]+" aria-selected="[^"]+" aria-controls="[^"]+" data-tab="([^"]+)"[^>]*>([^<]+)</button>', html_out)
    assert tabs == [("tabPad", "패드 연습"), ("tab1", "리듬 연습"), ("tabFill", "필인 연습"), ("tabTuner", "드럼 튜너"), ("tab2", "오늘의 아카이브"), ("tab3", "연습 기록")], tabs
    assert len(re.findall(r"key: 'pad_[a-z0-9_]+', pad: true, cat: '(sixteen|rudiment|accent)'", html_out)) == 12
    assert len(re.findall(r"key: 'fill_[a-z0-9_]+', fill: true, level: '(basic|mid|adv)'", html_out)) == 14
    assert html_out.count('id="tabTuner"') == 1 and 'id="tunerRing"' in html_out
    assert "Long Train Runnin'" in html_out and 'data-member-gate="4odee6N7Ze0"' in html_out and 'data-score-open="4odee6N7Ze0"' not in html_out
    total_in_dom = len(song_a) + ch_js_payload["total"] + pad_total + (1 if "4odee6N7Ze0" not in all_ids else 0)
    print(f"[build] 검증 통과 — ABC {len(song_a)} + 채널 {ch_js_payload['total']:,} + 패드 {pad_total} = {len(song_a) + ch_js_payload['total'] + pad_total:,} (추천 채보 1편 별도)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
