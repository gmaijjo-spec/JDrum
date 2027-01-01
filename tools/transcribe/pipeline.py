#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""JDrum GitHub Actions 자동 채보 파이프라인 (서버비 0원 · 재오 님 전용 버튼).

흐름
  1) 입력 확인 (video_id 11자 · 제목/아티스트는 곡 목록에서 보완)
  2) 사전 점검 — 저장소가 지금 build_pwa.py 로 그대로 재빌드되는지 확인(데이터 스냅샷 지연 조기 발견)
  3) Gemini 로 전곡 JSON + PAS 표준 A4 PDF 생성 (gemini_to_pdf.py, 최대 3회 재시도)
  4) JSON·PDF 품질 점검 — 4마디 1줄, 32분음표 0, 16분/3연음 격자, 'JDrum 연습실' 포함, '다나존스'·'존스뮤직' 0회
  5) scores/{video_id}.webp 생성 (쪽 이어붙인 한 장, 폭 1200px · q86)
  6) transcribed.json 에 곡 추가 → sw.js VERSION 갱신 → build_pwa.py 재빌드
  7) 바뀐 파일만 커밋 → main 에 푸시 (GitHub Pages 자동 재배포)
  8) PDF·JSON·webp 는 build/out/ 에 복사해 워크플로 아티팩트로 보관(저장소에는 커밋하지 않음)

환경변수
  VIDEO_ID (필수) · TITLE · ARTIST · CHANNEL
  GEMINI_API_KEY   ← 워크플로에서 ${{ secrets.GEMINI_API_KEY }} 로만 넘어온다. 출력·저장 금지.
  DRY_RUN=1        ← Gemini 대신 DRY_SAMPLE_JSON 파일로 전체 과정 시험
  DRY_SAMPLE_JSON  ← 시험용 drum-score/v1 JSON 경로
  NO_PUSH=1        ← 커밋·푸시 생략
  JD_WS            ← build_pwa.py 가 보는 /workspace 대신 쓸 루트(로컬 시뮬레이션용)
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent          # <repo>/tools/transcribe
REPO = HERE.parents[1]                           # 저장소 루트 ($GITHUB_WORKSPACE)
sys.path.insert(0, str(HERE))

KST = datetime.timezone(datetime.timedelta(hours=9))
WS = Path(os.environ.get("JD_WS", "/workspace"))   # build_pwa.py 가 읽고 쓰는 기준 루트
VALID_INSTS = {
    "crash1", "crash2", "ride", "ride_bell", "hihat_closed", "hihat_half", "hihat_open",
    "hihat_pedal", "high_tom", "mid_tom", "snare", "cross_stick", "snare_ghost",
    "floor_tom", "kick", "ghost", "hh_closed", "hh_half", "hh_open", "hh_pedal",
}
TRIPLET_FEELS = {"triplet", "shuffle", "swing", "triplet_feel"}


def log(msg=""):
    print(msg, flush=True)


def scrub(text):
    """로그에 비밀 값(API 키·토큰)이 섞여 나오지 않게 가린다."""
    if not text:
        return ""
    out = str(text)
    for k in ("GEMINI_API_KEY", "GITHUB_TOKEN", "GH_TOKEN"):
        v = os.environ.get(k, "")
        if v and len(v) >= 8:
            out = out.replace(v, "***")
    out = re.sub(r"github_pat_[A-Za-z0-9_]+", "github_pat_***", out)
    out = re.sub(r"gh[pousr]_[A-Za-z0-9]{20,}", "gh*_***", out)
    return out


def die(msg):
    print("ERROR: " + scrub(msg), file=sys.stderr, flush=True)
    sys.exit(1)


def run(cmd, cwd=REPO, env=None, check=True):
    r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, env=env)
    if check and r.returncode != 0:
        die(f"명령 실패: {' '.join(str(c) for c in cmd[:2])}\n{scrub((r.stdout or '')[-1500:])}\n{scrub((r.stderr or '')[-1500:])}")
    return r


def git(*args, check=True):
    r = run(["git", *args], check=check)
    return r.stdout.strip()


# ── 1. 입력 확인 ────────────────────────────────────────────────────────────
def clean_text(s, limit=120):
    s = re.sub(r"[\x00-\x1f\x7f]+", " ", str(s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s[:limit]


def resolve_meta(vid, title, artist, channel):
    """입력이 비면 저장소의 곡 목록(songs.json · channels_full.json · pad_videos.json)에서 찾는다."""
    t, a, ch = clean_text(title), clean_text(artist), clean_text(channel)
    data = HERE / "data"
    if not (t and a):
        for s in json.loads((data / "songs.json").read_text("utf-8"))["songs"]:
            if s["id"] == vid:
                t = t or clean_text(s.get("title"))
                a = a or clean_text(s.get("artist"))
                break
    if not (t and a):
        cf = json.loads((data / "channels_full.json").read_text("utf-8"))
        for c in cf["channels"]:
            for v in c["videos"]:
                if v["id"] == vid:
                    t = t or clean_text(v.get("t"))
                    a = a or clean_text(c.get("name") or c.get("key"))
                    ch = ch or clean_text(c.get("name") or "")
                    break
    if not (t and a):
        pv = json.loads((data / "pad_videos.json").read_text("utf-8"))
        for v in pv["videos"]:
            if v["videoId"] == vid:
                t = t or clean_text(v.get("title"))
                a = a or clean_text(v.get("channel"))
                ch = ch or clean_text(v.get("channel"))
                break
    return t, a, ch


def make_pdf_name(title, vid):
    base = re.sub(r"[^0-9A-Za-z가-힣]+", "", title or "")
    base = base[:40] or "곡"
    return f"채보_{base}_{vid}_v1.0.pdf"


# ── 4. 품질 점검 ─────────────────────────────────────────────────────────────
def validate_score(score, raw_text):
    """전곡 JSON 점검 → (오류 목록, 경고 목록, 통계)."""
    errs, warns = [], []
    if "다나존스" in raw_text:
        errs.append("금지 표기 '다나존스' 발견")
    if "존스뮤직" in raw_text:
        errs.append("금지 표기 '존스뮤직라이브카페' 발견(드럼은 JDrum 연습실)")
    if "JDrum 연습실" not in raw_text:
        errs.append("'JDrum 연습실' 표기 없음")
    if score.get("schema") != "drum-score/v1":
        warns.append(f"schema={score.get('schema')!r}")
    mps = score.get("measures_per_system")
    if mps != 4:
        errs.append(f"measures_per_system={mps!r} — 4마디 1줄이 아님")
    sections = score.get("sections") or []
    if not sections:
        errs.append("sections 가 비어 있음")
    gfeel = str(score.get("feel", "") or "").strip().lower()
    total = rep = lyr = n32 = off = 0
    bad_inst, bars = set(), []
    for si, sec in enumerate(sections):
        feel = str(sec.get("feel") or gfeel or "").strip().lower()
        ms = sec.get("measures") or []
        if si < len(sections) - 1 and len(ms) % 4 != 0:
            warns.append(f"섹션 {sec.get('label')!r}: {len(ms)}마디 (4의 배수 아님)")
        for m in ms:
            total += 1
            bars.append(m.get("bar"))
            if m.get("measure_repeat"):
                rep += 1
            if str(m.get("lyric") or "").strip():
                lyr += 1
            for e in m.get("events") or []:
                inst = str(e.get("inst", "")).strip().lower()
                if inst not in VALID_INSTS:
                    bad_inst.add(inst)
                d = str(e.get("dur", "")).strip().lower()
                if d in ("32", "32nd", "thirtysecond"):
                    n32 += 1
                b = e.get("beat")
                if isinstance(b, (int, float)) and not isinstance(b, bool):
                    # 16분 격자(1/4박) 또는 3연음·16분 6연음 격자(1/6박)만 허용 → 그 밖은 32분음표 격자로 본다
                    # (모델이 1.6667 을 1.67 로 반올림해도 통과하도록 0.011 여유)
                    fb = float(b)
                    if min(abs(fb - round(fb * g) / g) for g in (4, 6)) > 0.011:
                        off += 1
    if n32:
        errs.append(f"32분음표 이벤트 {n32}건 — 16분 격자만 허용")
    if bad_inst:
        errs.append(f"알 수 없는 악기 이름: {sorted(bad_inst)}")
    if off:
        errs.append(f"16분/3연음 격자 밖 beat {off}건")
    if bars != list(range(1, total + 1)):
        errs.append("bar 번호가 1..N 연속이 아님")
    if total < 32:
        errs.append(f"총 {total}마디 — 너무 짧음(최소 32)")
    if total > 140:
        errs.append(f"총 {total}마디 — 너무 김(최대 140)")
    if total and not (64 <= total <= 110):
        warns.append(f"총 {total}마디 — 전곡 완곡 권장 범위(64~110) 밖")
    if total and lyr < total * 0.3:
        warns.append(f"가사 큐 {lyr}/{total}마디 — 마디별 가사 큐 부족")
    stats = {
        "sections": len(sections), "bars": total, "repeats": rep, "lyrics": lyr,
        "bpm": score.get("bpm"), "time_signature": score.get("time_signature"),
        "title": score.get("title"), "composer": score.get("composer"),
    }
    return errs, warns, stats


# ── 5. PDF 확인 ──────────────────────────────────────────────────────────────
def check_pdf(pdf_path):
    import pymupdf
    doc = pymupdf.open(pdf_path)
    try:
        pages = doc.page_count
        w, h = doc[0].rect.width, doc[0].rect.height
        text = "\n".join(p.get_text() for p in doc)
    finally:
        doc.close()
    errs = []
    if pages < 1:
        errs.append("PDF 쪽 수 0")
    if abs(w - 595.3) > 2 or abs(h - 841.9) > 2:
        errs.append(f"A4 아님: {w:.1f}×{h:.1f}pt")
    if "JDrum 연습실" not in text:
        errs.append("PDF 본문에 'JDrum 연습실' 없음")
    if "존스뮤직" in text:
        errs.append("PDF 본문에 금지 표기 '존스뮤직라이브카페'")
    if "다나존스" in text:
        errs.append("PDF 본문에 금지 표기 '다나존스'")
    if "\ufffd" in text:
        errs.append("PDF 본문에 대체문자 U+FFFD")
    return pages, errs


# ── 6. 저장소 갱신 ───────────────────────────────────────────────────────────
def run_build():
    r = run([sys.executable, str(REPO / "build_pwa.py")])
    return r.stdout


def status_paths():
    # 주의: 공백을 strip 하면 " M 파일" 의 첫 칸이 사라져 경로가 잘린다 → 원문 그대로 받는다.
    out = run(["git", "status", "--porcelain"]).stdout
    paths = []
    for line in out.splitlines():
        if len(line) < 4:
            continue
        p = line[3:].strip()
        if " -> " in p:
            p = p.split(" -> ")[-1]
        p = p.strip('"')
        if not p or p.startswith("build/") or p == "build" or "__pycache__" in p:
            continue
        paths.append(p)
    return paths


def ensure_gitignore():
    gi = REPO / ".gitignore"
    s = gi.read_text("utf-8") if gi.exists() else ""
    lines = {ln.strip() for ln in s.splitlines()}
    if "build/" not in lines:
        if s and not s.endswith("\n"):
            s += "\n"
        s += "build/\n"
        gi.write_text(s, encoding="utf-8")
        return True
    return False


def update_transcribed_json(vid, entry):
    tj_path = REPO / "transcribed.json"
    if tj_path.exists():
        tj = json.loads(tj_path.read_text("utf-8"))
    else:
        tj = {"schema": "jdrum-transcribed/v1", "songs": {}}
    tj.setdefault("songs", {})
    tj["schema"] = "jdrum-transcribed/v1"
    tj["songs"][vid] = entry
    tj["updated_at"] = entry["added"]
    ordered = {
        "schema": tj["schema"],
        "updated_at": tj["updated_at"],
        "note": "JDrum 채보 완료 목록 — build_pwa.py 가 TRANSCRIBED 에 병합한다. GitHub Actions 자동 채보가 이 파일에 곡을 추가한다.",
        "songs": dict(sorted(tj["songs"].items(), key=lambda kv: (kv[1].get("added", ""), kv[0]))),
    }
    tj_path.write_text(json.dumps(ordered, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def bump_sw_version():
    sw = REPO / "sw.js"
    s = sw.read_text("utf-8")
    ver = "jdrum-v1-" + datetime.datetime.now(KST).strftime("%Y-%m-%d-%H%M")
    s2, n = re.subn(r'const VERSION = "[^"]*";', f'const VERSION = "{ver}";', s, count=1)
    if n != 1:
        die("sw.js 에서 VERSION 줄을 찾지 못했습니다")
    sw.write_text(s2, encoding="utf-8")
    return ver


def step_summary(md):
    out = os.environ.get("GITHUB_STEP_SUMMARY")
    if out:
        try:
            with open(out, "a", encoding="utf-8") as f:
                f.write(md + "\n")
        except OSError:
            pass


def ensure_pdf_placeholders():
    """build_pwa.py 는 TRANSCRIBED 각 곡의 원본 PDF 존재를 확인한다.
    원본 PDF 는 저장소(공개)에 넣지 않으므로, CI 작업공간(/workspace/documents/...)에는
    아직 없는 곡 자리에 빈 자리 파일만 만들어 둔다(새로 채보하는 곡은 진짜 PDF로 덮어쓴다).
    """
    tj_path = REPO / "transcribed.json"
    if not tj_path.exists():
        return
    for vid, ent in json.loads(tj_path.read_text("utf-8")).get("songs", {}).items():
        rel = ent.get("pdf")
        if not rel:
            continue
        p = WS / rel
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"%PDF-1.4 placeholder (CI)")


def main():
    vid = os.environ.get("VIDEO_ID", "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
        die(f"VIDEO_ID 형식이 올바르지 않습니다: {vid!r} (11자 영상 ID)")
    dry = os.environ.get("DRY_RUN") == "1"
    no_push = os.environ.get("NO_PUSH") == "1"
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not dry and not api_key:
        die("GEMINI_API_KEY 시크릿이 비어 있습니다. 저장소 Settings → Secrets and variables → Actions 에 등록하세요.")

    title, artist, channel = resolve_meta(vid, os.environ.get("TITLE", ""), os.environ.get("ARTIST", ""), os.environ.get("CHANNEL", ""))
    log(f"[1/8] 대상: {vid} · 제목={title or '(없음)'} · 아티스트={artist or '(없음)'}")

    # ── 2. 사전 점검: 지금 저장소가 그대로 재빌드되는지 ──
    log("[2/8] 사전 점검 — build_pwa.py 재빌드가 저장소와 일치하는지 확인")
    ensure_pdf_placeholders()
    run_build()
    pre = status_paths()
    if pre:
        die("저장소가 지금 상태로 재빌드되지 않습니다(데이터 스냅샷 지연 가능). 바뀐 파일: " + ", ".join(pre[:10])
            + " — tools/transcribe/data 와 transcribed.json 을 최신 로컬 값으로 갱신한 뒤 다시 실행하세요.")
    r = run([sys.executable, str(HERE / "patch_build.py")])
    log("  " + r.stdout.strip())

    # 이미 채보된 곡인지 (build_pwa.py 병합 후 TRANSCRIBED 기준)
    import importlib.util
    spec = importlib.util.spec_from_file_location("jdrum_build_pwa", str(REPO / "build_pwa.py"))
    bmod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bmod)
    if vid in getattr(bmod, "TRANSCRIBED", {}) and os.environ.get("FORCE") != "1":
        log(f"[중단] {vid} 는 이미 채보 완료(TRANSCRIBED)입니다. 다시 채보하려면 FORCE=1 로 실행하세요.")
        return 0

    # ── 3·4. Gemini 채보 → JSON·PDF ──
    out_dir = REPO / "build" / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_name = make_pdf_name(title, vid)
    pdf_path = WS / "documents" / "drum-standard" / pdf_name
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    json_path = pdf_path.with_suffix(".json")

    score = None
    stats = None
    last_err = ""
    if dry:
        sample = os.environ.get("DRY_SAMPLE_JSON", "").strip()
        if not sample or not Path(sample).exists():
            die("DRY_RUN=1 인데 DRY_SAMPLE_JSON 파일이 없습니다")
        log(f"[3/8] DRY_RUN — 샘플 JSON 사용: {sample}")
        shutil.copyfile(sample, json_path)
        raw = json_path.read_text("utf-8")
        score = json.loads(raw)
        errs, warns, stats = validate_score(score, raw)
        for w in warns:
            log("  WARNING: " + w)
        if errs:
            die("샘플 JSON 품질 점검 실패: " + "; ".join(errs))
        rr = run([sys.executable, str(HERE / "render_drum_pdf.py"), str(json_path), "-o", str(pdf_path)])
        log("  " + scrub(rr.stdout.strip().splitlines()[-1] if rr.stdout.strip() else "rendered"))
    else:
        attempts = 3
        for k in range(1, attempts + 1):
            log(f"[3/8] Gemini 전곡 채보 시도 {k}/{attempts} — https://youtu.be/{vid}")
            rr = run([sys.executable, str(HERE / "gemini_to_pdf.py"), f"https://youtu.be/{vid}",
                      "-o", str(pdf_path), "--json-out", str(json_path)], check=False)
            if rr.returncode != 0:
                last_err = scrub((rr.stderr or rr.stdout or "")[-700:])
                log("  시도 실패: " + last_err.replace("\n", " | "))
                time.sleep(min(15 * k, 40))
                continue
            raw = json_path.read_text("utf-8")
            try:
                score = json.loads(raw)
            except json.JSONDecodeError as e:
                last_err = f"JSON 파싱 실패: {e}"
                log("  " + last_err)
                time.sleep(5)
                continue
            errs, warns, stats = validate_score(score, raw)
            for w in warns:
                log("  WARNING: " + w)
            if errs:
                last_err = "; ".join(errs)
                log("  품질 점검 재시도 사유: " + last_err)
                time.sleep(5)
                continue
            break
        else:
            die("Gemini 채보 3회 모두 실패 — " + last_err)
    log(f"[4/8] 품질 점검 통과 — {stats['sections']}섹션 · {stats['bars']}마디 · ♩={stats['bpm']} · "
        f"{stats['time_signature']} · % 반복 {stats['repeats']} · 가사 큐 {stats['lyrics']} · 4마디 1줄 · 32분음표 0")

    # ── 5. PDF 검수 + webp ──
    pages, perrs = check_pdf(pdf_path)
    if perrs:
        die("PDF 검수 실패: " + "; ".join(perrs))
    from make_score_webp import render_song
    webp_path = REPO / "scores" / f"{vid}.webp"
    _, w, h, npages, size = render_song(pdf_path, webp_path)
    if npages != pages:
        die(f"PDF {pages}쪽 ≠ webp {npages}쪽")
    log(f"[5/8] PDF 검수 통과 · A4 {pages}쪽 → scores/{vid}.webp ({w}×{h}, {size / 1024:.0f}KB)")

    # ── 6. transcribed.json · sw.js · 재빌드 ──
    today = datetime.datetime.now(KST).strftime("%Y-%m-%d")
    entry = {
        "title": title or (stats.get("title") or "제목 미상").split(" — ")[0],
        "artist": artist or stats.get("composer") or channel or "",
        "pdf": f"documents/drum-standard/{pdf_name}",
        "version": (f"v1.0 · {today} · GitHub Actions 자동 채보 (A4 {pages}쪽 · {stats['bars']}마디 · "
                    f"{stats['sections']}섹션 · 4마디 1줄 · ♩ = {stats['bpm']} · 마디별 가사 큐)"),
        "pages": pages,
        "prefix": f"scores/{vid}",
        "added": today,
        "source": "github-actions",
    }
    update_transcribed_json(vid, entry)
    ensure_gitignore()
    ver = bump_sw_version()
    log(f"[6/8] transcribed.json 갱신 · sw.js VERSION = {ver} → build_pwa.py 재빌드")
    bout = run_build()
    for line in bout.strip().splitlines()[-6:]:
        log("  " + line)

    allowed = {".gitignore", "build_pwa.py", "index.html", "sw.js", "transcribed.json", f"scores/{vid}.webp"}
    changed = status_paths()
    unexpected = [p for p in changed if p not in allowed]
    if unexpected:
        for p in unexpected:
            tracked = run(["git", "ls-files", "--error-unmatch", "--", p], check=False).returncode == 0
            if tracked:
                git("checkout", "--", p, check=False)
            elif (REPO / p).exists():
                (REPO / p).unlink()
        die("예상 밖 파일이 바뀌었습니다: " + ", ".join(unexpected)
            + " — tools/transcribe/data 스냅샷이 오래되었을 수 있어 되돌렸습니다.")
    log("[7/8] 바뀐 파일: " + ", ".join(changed))

    shutil.copy2(pdf_path, out_dir / pdf_name)
    shutil.copy2(json_path, out_dir / json_path.name)
    shutil.copy2(webp_path, out_dir / f"{vid}.webp")
    summary = (f"## JDrum 자동 채보 완료 — {title or vid}\n\n"
               f"- **영상**: https://youtu.be/{vid}\n"
               f"- **아티스트**: {entry['artist']}\n"
               f"- **악보**: A4 {pages}쪽 · {stats['bars']}마디 · {stats['sections']}섹션 · ♩ = {stats['bpm']} · {stats['time_signature']} · 4마디 1줄\n"
               f"- **반영**: `scores/{vid}.webp` · `transcribed.json` · `index.html` · `sw.js` ({ver})\n"
               f"- **아티팩트**: `{pdf_name}` · `.json` · `{vid}.webp` (30일 보관)\n")
    step_summary(summary)
    (out_dir / "summary.md").write_text(summary, encoding="utf-8")

    # ── 8. 커밋 · 푸시 ──
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        try:
            with open(gh_out, "a", encoding="utf-8") as f:
                f.write(f"pages={pages}\n")
        except OSError:
            pass
    if no_push:
        log("[8/8] NO_PUSH=1 — 커밋·푸시 생략 (테스트 모드)")
        return 0
    git("add", "--", *sorted(changed))
    msg = f"자동 채보: {title or vid} ({vid}) — PDF ✓ {pages}쪽"
    git("-c", "user.name=JDrum Auto Transcribe", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
        "commit", "-m", msg)
    pushed = False
    for attempt in range(1, 4):
        run(["git", "pull", "--rebase", "--autostash", "origin", "main"], check=False)
        pr = run(["git", "push", "origin", "HEAD:main"], check=False)
        if pr.returncode == 0:
            pushed = True
            break
        log(f"  push 재시도 {attempt}: {scrub(pr.stderr.strip()[-300:])}")
        time.sleep(4 * attempt)
    if not pushed:
        die("git push 실패 — Actions 로그를 확인하세요")
    sha = git("rev-parse", "--short", "HEAD")
    log(f"[8/8] 커밋·푸시 완료 — {sha} · {msg}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
