# JDrum 협업 가이드 — 피클 × 뮤즈 (COLLAB.md)

**JDrum · JDrum 연습실**

## 1. 문서 목적

- 피클(Pickle)의 하루 토큰을 아끼기 위해 `gmaijjo-spec/JDrum` 저장소를 **공통 작업대**로 둔다.
- 뮤즈(Muse)와 피클(Pickle)이 각자 잘하는 일을 나눠 맡고, 같은 파일을 동시에 건드리지 않도록 규칙을 정한다.
- 모든 변경은 `main` 브랜치에 커밋 → GitHub Pages 자동 배포.

## 2. 역할 분담표

| 영역 | 뮤즈 (Muse) | 피클 (Pickle) |
|---|---|---|
| UI/UX 디자인 개편 | ✅ 주 담당 — `src/{template.html,app.css,app.js}` 화면·레이아웃·디자인 | 결과 검수 |
| 새 기능 코드 구현 | ✅ 주 담당 — `src/` 코드, `build_pwa.py` 빌더 | 요청·검수 |
| 악보 채보·생성 | ✅ 주 담당 — 악보 JSON 초안, `scores/{video_id}.webp`, `TRANSCRIBED` 추가 | 원본 유튜브 악보와 1:1 대조 검수 |
| 대규모 데이터 정리·검수 | ✅ 주 담당 — `songs-data.js`·`channels-data.js`·`pad-data.js` 정리 | — |
| 문서 정리 | ✅ 주 담당 — `README.md`·`COLLAB.md`·`tools/` 문서 | — |
| 매일 아카이브 확인 | — | ✅ `@abcdrum` 신규 곡 확인 → 오늘의 아카이브(`songs-data.js`) 갱신 |
| PDF·문서 보관 | — | ✅ Google Drive PDF 업로드, `내 PDF 문서함` 등재 |
| 피클 미니앱 런처 | — | ✅ `#jdrum-status` 상태 갱신 |
| 로그인·브라우저가 필요한 외부 업무 | — | ✅ 전자소송·스페이스클라우드 등 |

**공통 규칙**

- 둘 다 `main`에 올리기 전에 `git pull --rebase origin main`으로 최신 상태를 확인한다.
- 작업 전/후 아래 **작업 핸드오프 메모** 한 줄을 남긴다.
- 커밋은 내가 바꾼 파일만 `git add <파일>`로 올린다. **`git add -A` 금지** — 다른 작업이 만든 변경을 휩쓸지 않는다.

## 3. 충돌 방지 규칙

### 3-1. 담당 파일 구분

- `index.html`, `sw.js`, `manifest.json`, `scores/`, `songs-data.js`, `channels-data.js`, `pad-data.js`는 **자동 빌드·배포 결과물**이다.
  → 원본(`src/`, 데이터 JSON, `build_pwa.py`)을 고친 뒤 `python3 build_pwa.py`로 갱신한다. 결과물을 손으로 동시에 고치지 않는다.
- `build_pwa.py`처럼 여러 작업이 함께 쓰는 파일은 한 번에 한 사람만 고친다. 고치는 중이면 작업 메모에 적어 둔다.
- 악보 이미지는 한 곡 한 장 `scores/{video_id}.webp` (PDF 쪽을 이어 붙인 것).

### 3-2. `TRANSCRIBED` 맵 동기화

- 채보 완료 곡은 `build_pwa.py`의 `TRANSCRIBED`(하드코딩 사전)와 `transcribed.json`(자동 채보 병합용, schema `jdrum-transcribed/v1`)에 기록된다. **하드코딩 사전이 항상 우선**이다.
- 새 채보 곡을 넣을 때는 작업 메모에 **`video_id` · 곡명 · 아티스트 · PDF 파일명 · 쪽 수(`pages`) · 버전(`version`)** 을 적어 피클 런처(`#jdrum-status`)·드라이브와 어긋나지 않게 한다.
- 같은 곡을 중복 추가하지 않는다 — 넣기 전에 두 목록에서 `video_id`를 먼저 찾는다.

### 3-3. 필수 품질 기준

- `4마디 1줄` (한 줄에 4마디).
- PAS 국제 표준 5선지.
- `32분음표` 잡음 금지 — 모든 `beat`는 16분 격자(3연음 곡은 `feel: triplet`일 때만 3연음 격자).
- 원본 유튜브 인쇄 악보와 **1:1 섹션별 대조 검수**.
- 금지 표기 없음 — 사업자 상호(금지 표기)·개인 실명·전화번호·이메일·API 키·유료 악보 이미지/PDF 커밋 절대 금지. 드럼 관련 대외 표기는 **`JDrum` / `JDrum 연습실`**만 쓴다(2027-01-01 브랜드 분리 — `존스뮤직라이브카페`는 2층 라이브카페에만 쓰고, JDrum 저장소·악보·웹앱·런처에는 쓰지 않는다).

### 3-4. `sw.js` 캐시 버전

- 화면·데이터가 바뀌면 `sw.js`의 `VERSION` 문자열을 **한 단계 올린다**.
  - 손으로 올릴 때: `jdrum-v1-2026-12-31-i` → `jdrum-v1-2026-12-31-j` (끝 글자 다음 차례)
  - 자동 채보(`tools/transcribe/pipeline.py`)는 `jdrum-v1-YYYY-MM-DD-HHMM`(KST) 형식으로 갱신한다.

## 4. 작업 핸드오프 메모 양식

```md
### YYYY-MM-DD · 담당(피클/뮤즈)
- 변경 파일: src/app.js, build_pwa.py, scores/xxxxxxxxxxx.webp …
- 한 줄 요약: …
- 다음 요청 사항: …
```

한 줄이면 충분하다. 다음 담당자가 바로 이어서 일할 수 있을 만큼만 적는다.

## 5. 현재 주소

- 저장소: https://github.com/gmaijjo-spec/JDrum
- 웹앱(PWA): https://gmaijjo-spec.github.io/JDrum/
  - 경로는 **대소문자를 가린다** — `/JDrum/` (소문자 `/jdrum/`은 404)
