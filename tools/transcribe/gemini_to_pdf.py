#!/usr/bin/env python3
"""
YouTube URL -> Gemini API (direct video/audio analysis) -> PAS Standard Drum A4 PDF.

FULL SONG mode (v2.0, 2026-12-27):
  - 기본 프롬프트가 곡의 처음(Intro)부터 마지막(Outro / Fine)까지 **전곡 완곡**을 요구한다
    (64~110마디 · 4마디 1줄 깔끔형 · A4 3~4쪽 · 반복기호 % / ||: :|| · 마디별 가사 큐 · 32분음표 금지).
  - 긴 JSON이 중간에 잘리지 않도록 generationConfig.maxOutputTokens = 16384 (기본) 이상.

Uses GEMINI_API_KEY injected safely from the environment (never printed or saved).
Usage:
    python3 work/drum-standard/gemini_to_pdf.py "https://youtu.be/dLhU9HIj67w" \
        -o "documents/drum-standard/채보_ObLaDiObLaDa_dLhU9HIj67w_v2.0.pdf"
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RENDER_SCRIPT = ROOT / "render_drum_pdf.py"
DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_MAX_OUTPUT_TOKENS = 16384          # 전곡(64~110마디) JSON 이 잘리지 않도록 (16384 이상)
MIN_FULL_SONG_BARS = 64
MAX_FULL_SONG_BARS = 110

VALID_INSTS = {
    "crash1", "crash2", "ride", "ride_bell", "hihat_closed", "hihat_half", "hihat_open",
    "hihat_pedal", "high_tom", "mid_tom", "snare", "cross_stick", "snare_ghost",
    "floor_tom", "kick",
    # 허용 별칭
    "ghost", "hh_closed", "hh_half", "hh_open", "hh_pedal",
}

SYSTEM_PROMPT = """You are an expert professional drummer and PAS (Percussive Arts Society) drumset notation transcriber.
Analyze the provided YouTube video's actual drum performance (audio + visual drum kit playing if visible) and produce a structured, playable **FULL SONG** `drum-score/v1` JSON that follows this exact specification.

=== FULL SONG RULE (가장 중요) ===
- Transcribe the ENTIRE song from its very first sound to its final ending: **Intro → Verse 1 → Chorus 1 → Verse 2 → Chorus 2 → Bridge → Verse 3 → Chorus 3 (→ Bridge 2 → Verse 4 → Chorus 4) → Outro / Fine**.
- A finished chart is **64 to 110 measures** (about 3–4 A4 pages at 4 bars per line). NEVER stop after 16 representative bars. Count the measures from the real song length: measures ≈ (song seconds × BPM / 60) / 4.
- Keep going until the ending bar (crash / fermata / final hit), then close with an `Outro / Fine` (or `Outro`, `Ending`) section.
- Section labels follow the song form: "Intro", "Verse 1", "Chorus 1", "Verse 2", "Chorus 2", "Bridge", "Verse 3", "Chorus 3", "Bridge 2", "Verse 4", "Chorus 4", "Outro / Fine", etc.

=== LAYOUT RULE (깔끔한 4마디 1줄) ===
- `measures_per_system`: 4 — ALWAYS 4 bars per line (classic Korean drum-chart layout).
- Every section's `measures` array length MUST be a multiple of 4 (4, 8, 12, 16 bars), EXCEPT possibly the very last section (3–4 bars for an ending).
- Use repeat notation so the chart stays clean and readable:
  - `"measure_repeat": 1` (1-bar repeat `%`, renders as %) for a bar that is IDENTICAL to the immediately preceding WRITTEN bar. Do NOT put `%` right after a bar containing a crash or a fill (it would repeat the crash/fill too); write that groove out instead.
  - `"repeat_start": true` / `"repeat_end": true` (repeat barlines `||: ... :||`) for a repeated block (e.g. a 2- or 4-bar intro vamp that is played twice).
- RHYTHM CLEANLINESS: only clean 8th-note and 16th-note grooves and fills. **NO 32nd notes** (`digits` like 4.125 are NOT allowed; beat grid is 16th notes only: 1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 2.75, 3.0, 3.25, 3.5, 3.75, 4.0, 4.25, 4.5, 4.75). Do not invent noisy 32nd-note artifacts.
- Keep the chord/licks idiomatic and simple: main groove (kick/snare/hi-hat) + crisp fills at phrase ends (last beat = 16th pickup; full-beat fills only at section joins).

=== JSON STRUCTURE ===
Top-level JSON keys:
- "schema": "drum-score/v1"
- "title": Korean/English song title (e.g. "Ob-La-Di, Ob-La-Da — 드럼 악보")
- "subtitle": short description: artist + "전곡 완곡판 v2.0 (Intro부터 Outro / Fine까지 <N>마디)" + tempo/form note
- "composer": artist/band name
- "arranger": "PAS Standard · JDrum 연습실"
- "bpm": integer estimated tempo (quarter-note BPM)
- "time_signature": e.g. "4/4" or "6/8"
- "key_note": short note, e.g. "v2.0 전곡 완곡판 · 4마디/줄 · <N>마디"
- "kicker": "FULL SONG · PAS STANDARD DRUM NOTATION · CLEAN 4-BAR LAYOUT"
- "badge_bars": total number of measures in the full chart as text, e.g. "86 마디"
- "measures_per_system": 4
- "staff_space_mm": 1.8
- "sections": array covering the FULL song. Each section:
  - "label": short label ("Intro", "Verse 1", "Chorus 1", "Bridge", "Outro / Fine" …)
  - "dynamic": one of "p", "mp", "mf", "f"
  - "measures": array of 4, 8, 12… measures (last section may be 3–4). Each measure:
    - "bar": sequential 1-based bar number (continuing across all sections: 1,2,3…N)
    - "events": array of note events. Each event:
      - "beat": 1-based beat position on the 16th-note grid (1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 2.75, 3.0, 3.25, 3.5, 3.75, 4.0, 4.25, 4.5, 4.75)
      - "inst": MUST be one of: "crash1", "crash2", "ride", "ride_bell", "hihat_closed", "hihat_half", "hihat_open", "hihat_pedal", "high_tom", "mid_tom", "snare", "cross_stick", "snare_ghost", "floor_tom", "kick"
      - optional "dur": "16" | "8" | "4" | "2" | "1" (omit normally — the renderer auto-computes clean beams)
      - optional "accent": true/false
      - optional "stick": "R" or "L" (only for fills)
      - optional "flam": true/false (only when clearly audible)
    - optional "repeat_start": true, "repeat_end": true (repeat barlines)
    - optional "measure_repeat": 1 (bar repeat `%`; leave "events" out)
    - "lyric": REQUIRED short vocal cue for most measures (at least every 1–2 bars, max ~24 chars): a brief 2–5 word cue of the lyric being sung there (or Korean stage cue like "(드럼 브레이크)", "(드럼 빠짐 — 피아노만)", "(Chorus 1 진입)"). Keep cues short — never reproduce full verses or copyrighted lyrics verbatim.
- "memo": object "memo": {"title": "연습 포인트 — 전곡 완곡판 v2.0", "subtitle": "4마디 1줄 · 마디 번호 1~<N> · 마디별 가사 큐", "cols": 2, "items": [{"key": "기본 그루브", "text": "..."}, ...]} — 4 items with cols=2 (each item renders on ONE line: keep key + text together short, about ≤ 26 Korean characters).

=== STRICT RULES ===
1. Return ONLY valid JSON (no markdown fences, no commentary).
2. Listen/watch carefully for the actual tempo, groove (8-beat, 16-beat, shuffle, ska off-beat hi-hat, etc.), kick-snare backbeat, open hi-hats, crash hits on section starts, drum breaks and actual fills.
3. Do NOT use the word "다나존스" or "존스뮤직라이브카페" (that is the 2nd-floor live cafe). Use "JDrum 연습실" for the drum brand.
4. Make the notation accurate, idiomatic, and immediately playable for a drummer — full song, start to finish, no placeholders.
"""


def extract_json(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned)


def build_payload(youtube_url: str, max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS) -> dict:
    """Gemini generateContent 요청 본문 (전곡 JSON 이 잘리지 않도록 maxOutputTokens ≥ 16384)."""
    return {
        "contents": [
            {
                "parts": [
                    {
                        "file_data": {
                            "file_uri": youtube_url,
                        }
                    },
                    {
                        "text": SYSTEM_PROMPT + f"\n\nAnalyze this exact YouTube drum video: {youtube_url}"
                    },
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
            "maxOutputTokens": int(max_output_tokens),
        },
    }


def call_gemini(youtube_url: str, api_key: str, model: str,
                max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS) -> dict:
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = build_payload(youtube_url, max_output_tokens)
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_text = e.read().decode("utf-8", errors="replace")[:800]
        raise RuntimeError(f"Gemini API HTTP {e.code}: {err_text}") from e

    try:
        cand = body["candidates"][0]
        parts = cand["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts)
    except (KeyError, IndexError) as e:
        raise RuntimeError(f"Unexpected Gemini response structure: {json.dumps(body)[:800]}") from e

    finish = cand.get("finishReason")
    if finish == "MAX_TOKENS":
        raise RuntimeError(
            "Gemini output was truncated (finishReason=MAX_TOKENS). "
            "Increase --max-output-tokens (e.g. 24576) or split the song into two parts.")
    if not text.strip():
        raise RuntimeError(f"Gemini returned empty text (finishReason={finish}): {json.dumps(body)[:800]}")

    try:
        return extract_json(text)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Gemini JSON parse failed (output may be truncated): {e}; tail={text[-300:]!r}") from e


def normalize_memo(score: dict) -> None:
    """Gemini 가 돌려준 memo(list/str/dict · head/body · right) 를 render_drum_pdf.py 형식으로 정리."""
    memo = score.get("memo")
    if isinstance(memo, list):
        score["memo"] = {
            "title": "연습 포인트 — 전곡 완곡판 v2.0",
            "subtitle": "Gemini API 분석 · 검수 권장",
            "cols": 2,
            "items": [{"key": f"포인트 {i + 1}", "text": str(line)} for i, line in enumerate(memo)],
        }
    elif isinstance(memo, str) and memo.strip():
        score["memo"] = {
            "title": "연습 포인트 — 전곡 완곡판 v2.0",
            "subtitle": "Gemini API 분석 · 검수 권장",
            "cols": 2,
            "items": [{"key": "메모", "text": memo.strip()}],
        }
    elif isinstance(memo, dict):
        m = dict(memo)
        m.setdefault("title", "연습 포인트 — 전곡 완곡판 v2.0")
        if not m.get("subtitle") and m.get("right"):
            m["subtitle"] = m.pop("right")
        cols = m.get("cols", 2)
        cols = cols if cols in (2, 3) else 2
        m["cols"] = cols
        max_items = 4 if cols == 2 else 6
        items = []
        for it in m.get("items", [])[:max_items]:
            if isinstance(it, dict):
                items.append({
                    "key": it.get("key") or it.get("head") or "",
                    "text": it.get("text") or it.get("body") or "",
                })
            else:
                items.append({"key": "", "text": str(it)})
        m["items"] = items
        score["memo"] = m
    # cols=2 의 4개 초과, cols=3 의 6개 초과 항목은 28mm 박스에 안 들어가므로 위에서 잘라 둠


def validate_full_song(score: dict) -> tuple[list[str], dict]:
    """전곡 완곡 JSON 기본 점검 (파일 저장 전). 반환: (경고 목록, 요약 통계)."""
    warnings: list[str] = []
    sections = score.get("sections") or []
    total = 0
    bars = []
    n_rep = 0
    n_lyric = 0
    n_32 = 0
    bad_inst = set()
    for si, sec in enumerate(sections):
        ms = sec.get("measures") or []
        total += len(ms)
        if si < len(sections) - 1 and len(ms) % 4 != 0:
            warnings.append(f"section {sec.get('label')!r}: {len(ms)}마디 (4의 배수 아님 → 시스템이 4마디로 안 나뉨)")
        for m in ms:
            bars.append(m.get("bar"))
            if m.get("measure_repeat"):
                n_rep += 1
            if m.get("lyric"):
                n_lyric += 1
            for e in m.get("events", []):
                if str(e.get("inst", "")).strip().lower() not in VALID_INSTS:
                    bad_inst.add(str(e.get("inst")))
                if str(e.get("dur", "")) in ("32", "32nd"):
                    n_32 += 1
    if not (MIN_FULL_SONG_BARS <= total <= MAX_FULL_SONG_BARS):
        warnings.append(f"총 {total}마디 — 전곡 완곡 권장 범위({MIN_FULL_SONG_BARS}~{MAX_FULL_SONG_BARS}) 밖")
    if bars != list(range(1, total + 1)):
        warnings.append("bar 번호가 1..N 연속이 아님")
    if n_32:
        warnings.append(f"32분음표 이벤트 {n_32}건 — 깔끔한 8분/16분 빔 규칙 위반")
    if bad_inst:
        warnings.append(f"알 수 없는 악기 이름: {sorted(bad_inst)}")
    if total and n_lyric < total * 0.3:
        warnings.append(f"가사 큐가 {n_lyric}/{total}마디 — 마디별 가사 큐 부족")
    for k in ("badge_bars", "measures_per_system"):
        if not score.get(k):
            warnings.append(f"필수 키 {k!r} 없음")
    if not score.get("badge_bars"):
        score["badge_bars"] = f"{total} 마디"
    score.setdefault("measures_per_system", 4)
    summ = {"sections": len(sections), "measures": total, "repeats": n_rep, "lyrics": n_lyric}
    return warnings, summ


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("youtube_url", help="Public YouTube URL")
    ap.add_argument("-o", "--output", required=True, help="Output PDF path")
    ap.add_argument("--json-out", help="Optional path to save raw Gemini JSON")
    ap.add_argument("--model", default=DEFAULT_MODEL, help="Gemini model name")
    ap.add_argument("--max-output-tokens", type=int, default=DEFAULT_MAX_OUTPUT_TOKENS,
                    help="generationConfig.maxOutputTokens (기본 16384 — 전곡 JSON 이 잘리지 않게)")
    args = ap.parse_args()

    if args.max_output_tokens < 16384:
        print("WARNING: --max-output-tokens < 16384 — 긴 전곡 JSON 이 잘릴 수 있습니다.", file=sys.stderr)

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("ERROR: GEMINI_API_KEY environment variable is not set.", file=sys.stderr)
        sys.exit(2)

    print(f"[1/4] Calling Gemini API ({args.model}, maxOutputTokens={args.max_output_tokens}) for {args.youtube_url} ...")
    score = call_gemini(args.youtube_url, api_key, args.model, args.max_output_tokens)

    normalize_memo(score)
    warnings, summ = validate_full_song(score)
    print(f"[2/4] FULL SONG JSON: {summ['sections']} sections / {summ['measures']} bars / "
          f"% repeats {summ['repeats']} / lyric cues {summ['lyrics']}")
    for w in warnings:
        print("  WARNING:", w, file=sys.stderr)

    out_pdf = Path(args.output)
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    json_path = Path(args.json_out) if args.json_out else out_pdf.with_suffix(".json")
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(score, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[3/4] Saved structured drum-score/v1 JSON -> {json_path}")

    print(f"[4/4] Rendering PAS standard A4 PDF -> {out_pdf}")
    cmd = [sys.executable, str(RENDER_SCRIPT), str(json_path), "-o", str(out_pdf)]
    subprocess.run(cmd, check=True)
    print(f"DONE: {out_pdf}")


if __name__ == "__main__":
    main()
