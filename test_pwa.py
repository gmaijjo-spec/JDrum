#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""JDrum 독립 PWA 검증 (Playwright) — 로컬 http 서버(GitHub Pages 하위 경로 /jdrum/ 동일) 또는 라이브 URL.

사용:  python3 test_pwa.py [url]      (기본: http://127.0.0.1:8765/jdrum/)
"""
import json
import os
import pathlib
import re
import sys
import time

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765/jdrum/"
SHOT_PREFIX = sys.argv[2] if len(sys.argv) > 2 else "pwa"

errors = []
checks = []


def check(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + ((" — " + str(detail)) if detail != "" else ""))


def main():
    srv = None
    if URL.startswith("http://127.0.0.1:8765/"):
        import functools
        import threading
        from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
        class _H(SimpleHTTPRequestHandler):
            def translate_path(self, path):
                if path == "/jdrum" or path.startswith("/jdrum/"):
                    path = path[len("/jdrum"):] or "/"
                return super().translate_path(path)
        handler = functools.partial(_H, directory=str(HERE))
        srv = ThreadingHTTPServer(("127.0.0.1", 8765), handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.launch(env={**os.environ, "LD_LIBRARY_PATH": "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu"})
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(str(e)))

        resp = pg.goto(URL, wait_until="networkidle")
        check("HTTP 200", resp and resp.status == 200, resp.status if resp else "no response")
        pg.wait_for_timeout(600)

        # 1) 홈(패드 연습 탭)
        check("title JDrum", "JDrum" in pg.title(), pg.title())
        check("헤더 3,544곡", "3,544곡" in pg.inner_text("header.top"), pg.inner_text("header.top").replace("\n", " | "))
        check("표기 존스뮤직라이브카페 (리로디세)", "존스뮤직라이브카페 (리로디세)" in pg.inner_text("body"))
        body_txt = pg.inner_text("body")
        check("본문에 '피클' 0회", "피클" not in body_txt)
        check("prompt: 링크 0개", pg.evaluate("document.querySelectorAll('a[href^=\"prompt:\"], a[href^=\"pickle:\"]').length") == 0)
        check("패드 탭 12패턴", pg.evaluate("document.querySelectorAll('#patsPad .pat').length") == 12)
        tabs = pg.evaluate("Array.from(document.querySelectorAll('.tab[data-tab]')).map(b=>b.textContent.trim())")
        check("연습실 6탭", tabs == ["패드 연습", "리듬 연습", "필인 연습", "드럼 튜너", "오늘의 아카이브", "연습 기록"], tabs)
        pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_home.png"), full_page=False)

        # 2) 패드 연습 유튜브 196편 — 직링크
        pg.evaluate("document.getElementById('pvJump').click()")
        pg.wait_for_timeout(500)
        pv_anchor = pg.evaluate("""() => {
          const as = Array.from(document.querySelectorAll('#pvList .pvrow a.hit'));
          return { n: as.length, total: window.JDRUM_PAD_VIDEOS.length,
                   first: as[0] ? as[0].getAttribute('href') : '', tgt: as[0] ? as[0].getAttribute('target') : '',
                   rel: as[0] ? as[0].getAttribute('rel') : '' };
        }""")
        check("패드 196편 로드", pv_anchor["total"] == 196, pv_anchor["total"])
        check("패드 첫 화면 30편 모두 <a href=youtu.be>", pv_anchor["n"] == 30 and re.match(r"^https://youtu\.be/[A-Za-z0-9_-]{11}$", pv_anchor["first"]) is not None and pv_anchor["tgt"] == "_blank" and pv_anchor["rel"] == "noopener", pv_anchor)
        # 더 보기로 전체 196편 직링크 확인
        for _ in range(10):
            if pg.evaluate("document.getElementById('pvMore').hidden"):
                break
            pg.evaluate("document.getElementById('pvMore').click()")
        pv_all = pg.evaluate("Array.from(document.querySelectorAll('#pvList .pvrow a.hit')).map(a=>a.getAttribute('href'))")
        check("패드 196편 전부 직링크", len(pv_all) == 196 and len(set(pv_all)) == 196 and all(x.startswith("https://youtu.be/") for x in pv_all), len(pv_all))
        check("패드 상태 칩 존재", pg.evaluate("document.querySelectorAll('#pvList .pvrow .st').length") == 392, pg.evaluate("document.querySelectorAll('#pvList .pvrow .st').length"))
        # 검색·칩 필터 동작
        pg.fill("#pvQ", "rudiment")
        pg.wait_for_timeout(200)
        check("패드 검색 동작", pg.evaluate("document.getElementById('pvCount').textContent").startswith("조건에 맞는"), pg.inner_text("#pvCount"))
        pg.fill("#pvQ", "")
        pg.evaluate("document.querySelector('#pvGradeChips [data-pvgrade=\"all\"]').click()")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_pad_videos.png"), full_page=False)

        # 3) 아카이브 3단계
        pg.evaluate("document.querySelector('.area[data-area=\"archive\"]').click()")
        pg.wait_for_timeout(400)
        segs = pg.evaluate("Array.from(document.querySelectorAll('.segarc .segbtn')).map(b=>b.innerText.replace(/\\n/g,' ').trim())")
        check("1단계 세그먼트 4개", len(segs) == 4 and "3,348곡" in segs[0] and "2,601곡" in segs[1] and "747곡" in segs[2], segs)
        first_rows = pg.evaluate("""() => Array.from(document.querySelectorAll('#pageList .row')).slice(0,3).map(r=>{const a=r.querySelector('a.hit');return {id:r.getAttribute('data-id'),href:a?a.getAttribute('href'):'',tgt:a?a.getAttribute('target'):'',rel:a?a.getAttribute('rel'):''};})""")
        check("전체 채널 첫 행 직링크", len(first_rows) == 3 and all(r["href"] == "https://youtu.be/" + r["id"] and r["tgt"] == "_blank" and r["rel"] == "noopener" for r in first_rows), first_rows)
        pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_archive.png"), full_page=False)

        # 채널 칩 6개 → 부기드럼 선택
        chips = pg.evaluate("Array.from(document.querySelectorAll('#chChips .chip')).map(b=>b.textContent.trim())")
        check("2단계 채널 칩 6개", chips == ["전체", "ABC채널(643곡)", "부기드럼채널(616곡)", "앳더드럼채널(876곡)", "세영드럼채널(466곡)", "CCM·드럼을부탁해(747곡)"], chips)
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"boogie\"]').click()")
        pg.wait_for_timeout(400)
        boogie = pg.evaluate("""() => {
          const rows = Array.from(document.querySelectorAll('#pageList .row'));
          const a = rows[0] ? rows[0].querySelector('a.hit') : null;
          return { n: rows.length, href: a ? a.getAttribute('href') : '', tgt: a ? a.target : '', count: document.getElementById('allCount').textContent };
        }""")
        check("부기드럼 616곡 · 첫 페이지 50행 직링크", boogie["n"] == 50 and re.match(r"^https://youtu\.be/[A-Za-z0-9_-]{11}$", boogie["href"]) and "616곡" in boogie["count"], boogie)
        # 더 보기로 616행 전체 확인
        for _ in range(20):
            if pg.evaluate("document.getElementById('moreBtn').hidden"):
                break
            pg.evaluate("document.getElementById('moreBtn').click()")
        b_all = pg.evaluate("Array.from(document.querySelectorAll('#pageList .row a.hit')).map(a=>a.getAttribute('href'))")
        check("부기드럼 616편 전부 직링크", len(b_all) == 616 and len(set(b_all)) == 616 and all(x.startswith("https://youtu.be/") for x in b_all), len(b_all))

        # 다른 3채널 편수
        for key, name, n in [("atthedrum", "앳더드럼채널", 876), ("seyougdrum", "세영드럼채널", 466), ("rladudaks", "CCM·드럼을부탁해", 747)]:
            pg.evaluate(f"document.querySelector('#chChips .chip[data-ch=\"{key}\"]').click()")
            pg.wait_for_timeout(300)
            c = pg.evaluate("document.getElementById('allCount').textContent")
            check(f"{name} {n}곡 로드", f"{n}곡 중" in c, c)
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"all\"]').click()")
        pg.wait_for_timeout(300)

        # ABC채널 643곡 정적 행 (숨은 풀 #vlist) 직링크
        abc = pg.evaluate("""() => {
          // ABC 643곡 행은 이동식 풀(#vlist)과 현재 페이지(#pageList)에 나뉘어 있다 — 합쳐서 중복 제거
          const map = new Map();
          document.querySelectorAll('#vlist .row, #pageList .row').forEach(r => {
            const id = r.getAttribute('data-id');
            if (id && id.indexOf('ch_') !== 0) map.set(id, r);
          });
          const rows = Array.from(map.values());
          const bad = rows.filter(r => { const a = r.querySelector('a.hit'); return !a || !/^https:\\/\\/youtu\\.be\\/[A-Za-z0-9_-]{11}$/.test(a.getAttribute('href')) || a.target !== '_blank' || a.rel !== 'noopener' || a.getAttribute('href') !== 'https://youtu.be/' + r.getAttribute('data-id'); });
          return { n: rows.length, bad: bad.length };
        }""")
        check("ABC채널 643곡 전부 <a href=youtu.be>", abc["n"] == 643 and abc["bad"] == 0, abc)
        # ABC채널 선택 → 권·장르 필터 + 추천 채보 카드
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"abcdrum\"]').click()")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_archive_abc.png"), full_page=False)
        check("ABC 권 필터 7개", pg.evaluate("document.querySelectorAll('#volChips .chip[data-vol]').length") == 8, pg.evaluate("document.querySelectorAll('#volChips .chip[data-vol]').length"))
        # 추천 채보 카드 → 악보 뷰어
        pg.evaluate("document.querySelector('#trCard .trpdf').click()")
        pg.wait_for_timeout(500)
        sv = pg.evaluate("""() => { const sv=document.getElementById('scoreViewer'); const img=sv.querySelector('img'); return {open: !sv.hidden, imgs: sv.querySelectorAll('img').length, src: img?img.getAttribute('src'):'', page: document.getElementById('svPage').textContent}; }""")
        check("PDF ✓ 악보 뷰어 열림", sv["open"] and sv["imgs"] == 5 and sv["src"] == "scores/4odee6N7Ze0.webp" and sv["page"] == "1 / 5", sv)
        pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_score_viewer.png"), full_page=False)
        pg.evaluate("document.getElementById('svClose').click()")
        pg.wait_for_timeout(200)
        # PDF ✓ 행(채보 완료 곡) — ABC 목록 검색으로 찾기
        pg.fill("#qAll", "Ob-La-Di")
        pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('#pageList .row .chip.pdf.on').click()")
        pg.wait_for_timeout(500)
        sv2 = pg.evaluate("""() => { const sv=document.getElementById('scoreViewer'); const img=sv.querySelector('img'); return {open: !sv.hidden, imgs: sv.querySelectorAll('img').length, src: img?img.getAttribute('src'):''}; }""")
        check("행 PDF ✓ 악보 뷰어 열림", sv2["open"] and sv2["src"].startswith("scores/") and sv2["imgs"] >= 1, sv2)
        pg.evaluate("document.getElementById('svClose').click()")
        pg.fill("#qAll", "")
        pg.wait_for_timeout(200)

        # 4) 오늘의 아카이브 카드 / 내 유튜브
        pg.evaluate("document.querySelector('.area[data-area=\"practice\"]').click()")
        pg.wait_for_timeout(200)
        pg.evaluate("document.querySelector('.tab[data-tab=\"tab2\"]').click()")
        pg.wait_for_timeout(300)
        cards = pg.evaluate("""() => { const cs=Array.from(document.querySelectorAll('#arcList .song')); const bad=cs.filter(c=>{const a=c.querySelector('a.stitle');return !a||!/^https:\\/\\/youtu\\.be\\/[A-Za-z0-9_-]{11}$/.test(a.getAttribute('href'))||a.target!=='_blank';}); return {n:cs.length,bad:bad.length, pdfOn:document.querySelectorAll('#arcList .chip.pdf.on').length, pdfOff:document.querySelectorAll('#arcList .chip.pdf:not(.on)').length}; }""")
        check("오늘의 아카이브 카드 전부 직링크", cards["n"] == 50 and cards["bad"] == 0 and cards["pdfOff"] == 0, cards)
        pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_today.png"), full_page=False)

        # 상태 토글 저장
        pg.evaluate("document.querySelector('#arcList .song .chip.st[data-st=\"doing\"]').click()")
        pg.wait_for_timeout(200)
        check("연습 중 상태 저장", pg.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('pst_')).length") == 1)

        # 5) 드럼 튜너
        pg.evaluate("document.querySelector('.tab[data-tab=\"tabTuner\"]').click()")
        pg.wait_for_timeout(300)
        check("드럼 튜너 링 10러그", pg.evaluate("document.querySelectorAll('#tunerRing [data-lug]').length") == 10)
        check("튜너 기준음 290Hz", "290 Hz" in pg.inner_text("#tunerTargetHz"), pg.inner_text("#tunerTargetHz"))
        pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_tuner.png"), full_page=False)

        # 6) 리듬·필인 연습 SVG
        pg.evaluate("document.querySelector('.tab[data-tab=\"tab1\"]').click()")
        pg.wait_for_timeout(300)
        check("리듬 연습 10패턴", pg.evaluate("document.querySelectorAll('#pats .pat').length") == 10)
        pg.evaluate("document.querySelector('.tab[data-tab=\"tabFill\"]').click()")
        pg.wait_for_timeout(300)
        check("필인 연습 14패턴", pg.evaluate("document.querySelectorAll('#patsFill .pat').length") == 14)
        check("필인 대사전 카드", pg.evaluate("document.querySelectorAll('#fillBook a[href*=\"rittor-music\"]').length") == 1)

        # 7) 연습 기록 탭
        pg.evaluate("document.querySelector('.tab[data-tab=\"tab3\"]').click()")
        pg.wait_for_timeout(300)
        check("연습 기록 1곡", pg.inner_text("#cntDoing").strip() == "1", pg.inner_text("#cntDoing"))

        # 8) 서비스 워커 등록
        pg.wait_for_timeout(800)
        sw = pg.evaluate("navigator.serviceWorker.getRegistration().then(r=>r? (r.active? 'active': (r.installing? 'installing':'waiting')) : 'none').catch(e=>'err:'+e)")
        check("서비스 워커 등록", sw in ("active", "installing", "waiting"), sw)
        manifest = pg.evaluate("fetch('manifest.json').then(r=>r.json()).then(j=>[j.name,j.short_name,j.theme_color,j.display,j.icons.length])")
        check("manifest", manifest == ["JDrum 드럼 연습실", "JDrum", "#111111", "standalone", 3], manifest)

        # 9) 콘솔 에러
        check("콘솔 에러 0", len(errors) == 0, errors[:5])

        # 10) 320px / 390px 가로 넘침
        for w in (320, 390):
            pg.set_viewport_size({"width": w, "height": 800})
            for area, tab in [("practice", "tabPad"), ("archive", None)]:
                pg.evaluate(f"document.querySelector('.area[data-area=\"{area}\"]').click()")
                pg.wait_for_timeout(200)
                if tab:
                    pg.evaluate(f"document.querySelector('.tab[data-tab=\"{tab}\"]').click()")
                pg.wait_for_timeout(250)
                ov = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                check(f"{w}px {area} 가로 넘침 0", ov <= 0, ov)
            pg.set_viewport_size({"width": 390, "height": 844})

        browser.close()

    if srv:
        srv.shutdown()
    fails = [c for c in checks if not c[1]]
    print(f"\n=== {len(checks) - len(fails)}/{len(checks)} PASS ===")
    if fails:
        for c in fails:
            print("FAIL:", c[0], "—", c[2])
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
