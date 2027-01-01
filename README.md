# JDrum — 드럼 연습실 PWA

**JDrum · JDrum 연습실**

- 라이브: https://gmaijjo-spec.github.io/JDrum/ (저장소 이름이 `JDrum`이라 주소의 경로도 대소문자를 가립니다 — 소문자 `/jdrum/`은 404)
- GitHub Pages 무료 정적 호스팅 · 서버 없음 · 계정 로그인 없음
- 홈 화면에 추가(설치)하면 오프라인에서도 연습실이 열립니다.

## 무엇을 담았나

| 영역 | 내용 |
|---|---|
| 패드 연습 | 스네어·패드 R/L 스티킹 12패턴(16분 리듬 4 · 루디먼트 4 · 악센트·플램 4) + 참고 영상 + **패드 연습 유튜브 영상 196편** (일치도·언어·카테고리 필터 · 검색 · 악보/R/L/BPM 배지 · 연습 중/완곡) |
| 리듬 연습 | 기본 리듬 10패턴 — 5선 SVG 악보(기둥·빔·쉼표·잇단음표·박자표) + Web Audio 드럼 신스 · BPM · 메트로놈 · 카운트인 |
| 필인 연습 | 필인 14패턴(기초 4 · 중급 5 · 고급 5) + 《드럼 필인 대사전 413 New Edition》 공식 연주영상 95편 재생목록 카드 |
| 드럼 튜너 | 프리셋 6종 × 텐션 3단계 목표 Hz · 러그 밸런스 링(6/8/10러그) · 마이크 실시간 Hz 감지 · 기준음 재생기 |
| 오늘의 아카이브 | 매일 10곡씩 쌓이는 곡장 카드 — 목표 BPM · 메모 · 리듬 배지 · 상태 |
| 연습 기록 | 연습 중/완곡 요약 · 연습 일지 |
| JDrum 아카이브 | 3단계 계층 — 큰 분류(**전체 채널 3,348곡 / 가요·팝·밴드 2,601곡 / CCM·찬양 747곡 / 내 유튜브**) → 채널 칩(ABC채널 643 · 부기드럼 616 · 앳더드럼 876 · 세영드럼 466 · CCM·드럼을부탁해 747) → 권·장르·상태·검색 · 50곡 더 보기 · **채보 완료 32곡 악보 뷰어(scores/*.webp)** · **미채보 곡 회색 `PDF` 버튼 = 채보 요청 문구 복사 + 하단 시트** |
| 검색 | 곡명·가수·채널 검색은 대소문자·띄어쓰기를 무시합니다 (`멈추지말아요` = `멈추지 말아요`, `멈추`만 쳐도 해당 곡 전부, `무당 멈추지`처럼 여러 낱말은 AND) — 실시간 입력과 Enter 모두 |

**총 3,544곡·편이 모두 진짜 `<a href="https://youtu.be/{id}" target="_blank" rel="noopener">` 직링크입니다.** 한 번 누르면 유튜브 앱이나 브라우저로 바로 열립니다(100개 링크 한도 같은 제한 없음).

## PWA 설정

- `manifest.json` — name `JDrum 드럼 연습실`, short_name `JDrum`, theme_color `#111111`, display `standalone`, orientation `portrait`, icons 3종(any 192·512 + maskable 512)
- `icons/icon-192.png`, `icons/icon-512.png`, `icons/icon-maskable-512.png` — `make_icons.py`(Pillow)로 생성(maskable은 글자 없이 가운데 무늬만)
- `privacy.html` — 개인정보처리방침 정적 페이지(Play 스토어 등록 URL용 · 앱 푸터에서 링크) · https://gmaijjo-spec.github.io/JDrum/privacy.html
- `sw.js` — 앱 셸 캐시(네트워크 우선 페이지 · 캐시 우선 악보 이미지 · 오프라인 안전). `privacy.html` 등 다른 페이지 이동은 `index.html` 캐시를 덮지 않는다
- `<meta name="theme-color" content="#111111">`, `apple-touch-icon`, `apple-mobile-web-app-capable`

## 파일

| 파일 | 역할 |
|---|---|
| `index.html` | 빌드 결과물 (직접 고치지 말고 `src/`를 고친 뒤 `python3 build_pwa.py`) |
| `songs-data.js` | 오늘의 아카이브 원본 복사본 (`window.ABDRUM_SONGS`) |
| `channels-data.js` | 인기 채널 4곳 롱폼 2,705편 (`window.JDRUM_CHANNELS_FULL`) |
| `pad-data.js` | 패드 연습 유튜브 196편 (`window.JDRUM_PAD_VIDEOS`) |
| `scores/*.webp` | 채보 완료 32곡 악보 이미지 (한 곡 한 장) |
| `src/{template.html,app.css,app.js}` | 화면 원본 |
| `build_pwa.py` | 빌더 + 검증 (643 + 2,705 + 196 = 3,544 · 직링크 개수 · 금지 표기 검사) |
| `test_pwa.py` | Playwright 검증 68항목 (직링크 href · 탭 · 악보 뷰어 · PDF 요청 시트·클립보드 · 띄어쓰기 무시 검색 · 서비스 워커 · 320×568/390×844 레이아웃) |
| `make_icons.py` | PWA 아이콘 생성 (192 · 512 · maskable 512) |
| `privacy.html` | 개인정보처리방침 (정적 페이지, Play 스토어 등록용) |
| `manifest.json` | PWA 매니페스트 (아이콘 3종 — maskable 포함) |

## 빌드·배포

```bash
python3 build_pwa.py      # index.html · *_data.js · scores 복사 · 검증
python3 test_pwa.py https://gmaijjo-spec.github.io/JDrum/ pwa   # 라이브 검증 (인자 없으면 로컬 /jdrum/ 서버 자동 기동)
git add -A && git commit -m "..." && git push         # main 브랜치 → GitHub Pages 자동 배포
```

## 원칙

- 유료 악보 이미지·PDF는 넣지 않습니다. 유튜브 공개 영상 직링크와 공식 재생목록 링크만 둡니다.
- 외부 이미지·스크립트·추적 도구 없음. 악보 이미지는 `scores/...` 상대경로만 씁니다.
- 개인 전화번호·이메일·API 키 없음. 연습 상태·메모·일지는 이 기기(localStorage)에만 저장됩니다.
