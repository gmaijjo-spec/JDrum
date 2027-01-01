# JDrum GitHub Actions 자동 채보 (`tools/transcribe/`)

JDrum 웹앱에서 **재오 님 전용 `⚡ 바로 채보 시작`** 버튼을 누르면 GitHub Actions가 대신
유튜브 영상 → Gemini 전곡 채보 → PAS 표준 A4 PDF → `scores/{video_id}.webp` → `index.html`
재빌드 → 커밋·푸시(GitHub Pages 자동 배포)까지 처리합니다. 서버 비용 0원.

## 파일

| 파일 | 역할 |
|---|---|
| `../.github/workflows/transcribe.yml` | 워크플로(트리거 `workflow_dispatch`). **GitHub 웹에서 한 번만 올리는 파일** |
| `run.sh` | 워크플로 진입점 — 패키지 설치 · `/workspace` 레이아웃 준비 · `pipeline.py` 실행 |
| `pipeline.py` | 전체 흐름: 입력 확인 → 사전 점검 → Gemini(최대 3회) → 품질 점검 → PDF 검수 → webp → transcribed.json·sw.js → build_pwa.py → 커밋·푸시 |
| `gemini_to_pdf.py` | `work/drum-standard/gemini_to_pdf.py` 사본 (전곡 완곡 프롬프트, `GEMINI_API_KEY` 환경변수만 사용) |
| `render_drum_pdf.py` | `work/drum-standard/render_drum_pdf.py` 사본 (폰트 경로만 `fonts/` 상대 이름 추가) |
| `make_score_webp.py` | PDF → 쪽 이어붙인 한 장 WebP (폭 1200px · q86) |
| `patch_build.py` | `build_pwa.py` 에 `transcribed.json` 병합 구문을 넣는다(몇 번 실행해도 안전) |
| `fonts/` | Noto Sans/Serif KR(한글 음절 11,172 + 라틴·기호 서브셋) · Liberation Serif — OFL/ SIL 라이선스 |
| `data/` | `songs.json`(ABC 643) · `channels_full.json`(2,705) · `pad_videos.json`(196) 스냅샷 |

## 채보 결과가 저장소에 반영되는 방식

1. `transcribed.json` — `{ video_id: {title, artist, pdf, version, pages, prefix, added, source} }`
   — `build_pwa.py` 의 하드코딩 `TRANSCRIBED` 에 없는 곡만 여기서 더한다(하드코딩 사전이 항상 우선 → 매일 5곡 작업이 같은 곡을 나중에 정식으로 추가하면 그 내용이 이김).
2. `scores/{video_id}.webp` — 앱 악보 뷰어 이미지
3. `build_pwa.py` — 사전 `TRANSCRIBED` 뒤에 `transcribed.json` 병합 구문 1개(첫 실행 때 자동 삽입·커밋)
4. `sw.js` — `VERSION`을 `jdrum-v1-YYYY-MM-DD-HHMM`(KST)으로 갱신
5. `index.html` — `python3 build_pwa.py` 재빌드 결과 (PDF ✓ 버튼·악보 뷰어 데이터 포함)

원본 PDF·JSON 은 저장소(공개)에 커밋하지 않고 **워크플로 아티팩트**(`build/out/`, 30일 보관)로만 남깁니다.
PDF 원본은 `build_pwa.py`가 존재 여부만 확인하므로, CI 작업공간 `/workspace/documents/drum-standard/`에
임시 자리 파일을 만들어 둡니다(공개 저장소에 원본 악보 PDF를 올리지 않기 위함).

## 품질 기준 (pipeline.py 가 자동 검사, 실패하면 최대 3회 재시도 후 작업 실패)

- `measures_per_system == 4` (4마디 1줄)
- 32분음표 0건 · 모든 `beat`가 16분 격자(3연음 곡은 `feel: triplet`일 때 3연음 격자)
- `bar` 번호 1..N 연속 · 총 32~140마디(권장 64~110 밖이면 경고)
- `JDrum 연습실` 포함 · `다나존스`·`존스뮤직라이브카페` 0회 (JSON·PDF 본문 모두) — 2027-01-01 드럼 브랜드 분리
- PDF: A4(595.3×841.9pt), 대체문자 U+FFFD 0, 쪽 수 = webp 쪽 수
- 유료 악보 사이트(akbosharp 등)·외부 이미지·드라이브 링크는 어디에서도 받아 오지 않습니다.

## 사전 점검(스냅샷 지연 방지)

`pipeline.py` 는 Gemini를 부르기 전에 `python3 build_pwa.py` 를 한 번 돌려 **저장소가 그대로 재빌드되는지**
확인합니다. `data/` 스냅샷이 저장소의 `channels-data.js`·`pad-data.js` 와 어긋나면 여기서 멈추고
어떤 파일이 달라졌는지 알려 줍니다. 그때는 로컬 작업실에서 아래를 다시 복사해 커밋하세요.

```bash
cp work/abcdrump-miniapp/songs.json                   work/jdrum-pwa/tools/transcribe/data/songs.json
cp work/abcdrump-miniapp/data/channels_full.json      work/jdrum-pwa/tools/transcribe/data/channels_full.json
cp work/abcdrump-miniapp/data/pad_videos.json         work/jdrum-pwa/tools/transcribe/data/pad_videos.json
cp work/drum-standard/gemini_to_pdf.py                work/jdrum-pwa/tools/transcribe/gemini_to_pdf.py
cp work/drum-standard/render_drum_pdf.py              work/jdrum-pwa/tools/transcribe/render_drum_pdf.py
# (render_drum_pdf.py 는 폰트 4줄의 상대 이름 추가분만 유지)
python3 - <<'PY'
# build_pwa.py 의 TRANSCRIBED 를 transcribed.json 으로 내보내기(로컬에서 새 곡을 추가했을 때)
import importlib.util, json, pathlib
spec = importlib.util.spec_from_file_location("bp", "work/jdrum-pwa/build_pwa.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
tj = json.loads(pathlib.Path("work/jdrum-pwa/transcribed.json").read_text("utf-8"))
for k, v in m.TRANSCRIBED.items():
    tj["songs"].setdefault(k, dict(v))
pathlib.Path("work/jdrum-pwa/transcribed.json").write_text(json.dumps(tj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
PY
```

## 로컬에서 API 없이 시험하기 (DRY_RUN)

```bash
DRY_RUN=1 DRY_SAMPLE_JSON=<drum-score/v1 JSON> VIDEO_ID=<11자> TITLE=... ARTIST=... \
JD_WS=<임시 /workspace 대체 폴더> NO_PUSH=1 python3 tools/transcribe/pipeline.py
```

`DRY_RUN=1` 은 Gemini 대신 샘플 JSON을 렌더해 PDF·webp·transcribed.json·재빌드·검증까지 전 과정을
그대로 실행합니다. `NO_PUSH=1` 이면 커밋·푸시를 생략합니다.
