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
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR", permissions=["clipboard-read", "clipboard-write"])
        pg = ctx.new_page()
        def _on_console(m):
            if m.type != "error":
                return
            try:
                loc = (m.location or {}).get("url", "")
            except Exception:
                loc = ""
            # 원클릭 채보 접수 테스트에서 가로챈 Supabase 요청의 의도된 오류 로그는 제외
            if "nsmyphrgrxmpgsedvwvm.supabase.co" in loc:
                return
            errors.append(m.text)
        pg.on("console", _on_console)
        pg.on("pageerror", lambda e: errors.append(str(e)))

        resp = pg.goto(URL, wait_until="networkidle")
        check("HTTP 200", resp and resp.status == 200, resp.status if resp else "no response")
        pg.wait_for_timeout(600)

        # 1) 홈(패드 연습 탭)
        check("title JDrum", "JDrum" in pg.title(), pg.title())
        check("헤더 6,487편", "6,487편" in pg.inner_text("header.top"), pg.inner_text("header.top").replace("\n", " | "))
        check("표기 JDrum 연습실", "JDrum 연습실" in pg.inner_text("body"))
        body_txt = pg.inner_text("body")
        check("본문에 '피클' 0회", "피클" not in body_txt)
        check("본문에 '존스뮤직라이브카페' 0회 (드럼 브랜드 분리)", "존스뮤직" not in body_txt)
        check("prompt: 링크 0개", pg.evaluate("document.querySelectorAll('a[href^=\"prompt:\"], a[href^=\"pickle:\"]').length") == 0)
        # 🔒 공개 정책(2027-01-01 저작권 리스크 0% 전환): 기성곡 81곡 전원 레슨·회원 전용 + 무료 맛보기는 오리지널 연습곡 3종
        pol = pg.evaluate("() => ({sc: Object.keys(window.JDRUM_SCORES||{}).sort(), lk: Object.keys(window.JDRUM_LOCKED||{}).length, chLock: Object.keys(window.JDRUM_LOCKED||{}).filter(k=>window.JDRUM_LOCKED[k].src||window.JDRUM_LOCKED[k].prefix).length, lkKeysOk: Object.keys(window.JDRUM_LOCKED||{}).filter(k=>Object.keys(window.JDRUM_LOCKED[k]).sort().join(',')==='artist,pages,title').length, drv: Object.keys(window.JDRUM_DRIVE_PDF||{}).length, drvMiss: Object.keys(window.JDRUM_LOCKED||{}).filter(k=>!(window.JDRUM_DRIVE_PDF||{})[k]||!/^[A-Za-z0-9_-]{20,}$/.test(window.JDRUM_DRIVE_PDF[k])).length, drvExtra: Object.keys(window.JDRUM_DRIVE_PDF||{}).filter(k=>!(window.JDRUM_LOCKED||{})[k]).length, og: Object.keys(window.JDRUM_ORIG_SAMPLES||{}), ogSrc: Object.values(window.JDRUM_ORIG_SAMPLES||{}).map(o=>o.src).sort(), ogBars: Object.values(window.JDRUM_ORIG_SAMPLES||{}).map(o=>o.bars).join(','), ogPages: Object.values(window.JDRUM_ORIG_SAMPLES||{}).map(o=>o.pages).join(','), ogBadge: Object.values(window.JDRUM_ORIG_SAMPLES||{}).map(o=>o.badge).join('|')})")
        check("JDRUM_SCORES 기성곡 0(빈 객체) · JDRUM_LOCKED 104곡(이미지 경로 0 · 제목/아티스트/쪽수만)", pol["sc"] == [] and pol["lk"] == 104 and pol["chLock"] == 0 and pol["lkKeysOk"] == 104, pol)
        check("JDRUM_ORIG_SAMPLES 오리지널 맛보기 3종 (16마디 · 1쪽 · JDrum 연습실 오리지널)", pol["og"] == ["sample_orig_01", "sample_orig_02", "sample_orig_03"] and pol["ogSrc"] == ["scores/sample_orig_01.webp", "scores/sample_orig_02.webp", "scores/sample_orig_03.webp"] and pol["ogBars"] == "16,16,16" and pol["ogPages"] == "1,1,1" and pol["ogBadge"] == "JDrum 연습실 오리지널|JDrum 연습실 오리지널|JDrum 연습실 오리지널", pol)
        check("JDRUM_DRIVE_PDF 104곡(fileId) · 잠금 104곡 전부 매핑(누락 0 · 추가 0)", pol["drv"] == 104 and pol["drvMiss"] == 0 and pol["drvExtra"] == 0, pol)
        html_src = pg.evaluate("fetch('./index.html').then(r=>r.text())")
        check("index.html에 '존스뮤직' 0회 (드럼 브랜드 분리)", "존스뮤직" not in html_src)
        leaked = [k for k in pg.evaluate("Object.keys(window.JDRUM_LOCKED||{})") if ("scores/" + k) in html_src]
        src_ids = sorted(set(re.findall(r"scores/([A-Za-z0-9_-]+)\.webp", html_src)))
        check("index.html 소스에 오리지널 샘플 3종 경로만 · 기성곡 webp 경로 0건", len(leaked) == 0 and src_ids == ["sample_orig_01", "sample_orig_02", "sample_orig_03"], {"leaked": leaked[:5], "src_ids": src_ids})
        drv_src = [u.rstrip("'\"") for u in re.findall(r"https?://\S*drive\.google\.com\S*", html_src)]
        check("index.html 드라이브 링크 = 🔑 관리자 PDF 열기 템플릿 1개만 · 폴더 ID 0", drv_src == ["https://drive.google.com/file/d/"] and "1E2UPZ3u6XCl0_Y8qw-yZ-OWmdGCmEgcY" not in html_src, drv_src[:3])
        _base = URL if URL.endswith("/") else URL + "/"
        r_olds = {i: pg.request.get(_base + f"scores/{i}.webp").status for i in ("IELlGX859No", "dLhU9HIj67w", "S9soXN5u-Dk")}
        r_locked = pg.request.get(_base + "scores/98AsWOh-Nug.webp").status
        r_muse = pg.request.get(_base + "scores/2I6KP8TnwIU.webp").status
        r_origs = {i: pg.request.get(_base + f"scores/{i}.webp").status for i in ("sample_orig_01", "sample_orig_02", "sample_orig_03")}
        files = {"old_samples": list(r_olds.values()), "locked": r_locked, "muse_pending": r_muse, "orig": list(r_origs.values())}
        check("기성곡 옛 맛보기 3곡 404 · 기성곡 악보 webp 404 · 오리지널 3종 200", all(v == 404 for v in r_olds.values()) and r_locked == 404 and r_muse == 404 and all(v == 200 for v in r_origs.values()), files)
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
        # 패드 196편 전부 미채보 → 회색 PDF 요청 버튼 1개씩
        pv_pdf = pg.evaluate("() => ({req: document.querySelectorAll('#pvList .pvrow .chip.pdf.req').length, on: document.querySelectorAll('#pvList .pvrow .chip.pdf.on').length, perRow: Array.from(document.querySelectorAll('#pvList .pvrow')).filter(r=>r.querySelectorAll('.chip.pdf').length!==1).length})")
        check("패드 196편 PDF 요청 버튼 196개", pv_pdf["req"] == 196 and pv_pdf["on"] == 0 and pv_pdf["perRow"] == 0, pv_pdf)
        # 검색·칩 필터 동작 + 띄어쓰기 무시 검색
        pg.fill("#pvQ", "rudiment")
        pg.wait_for_timeout(200)
        check("패드 검색 동작", pg.evaluate("document.getElementById('pvCount').textContent").startswith("조건에 맞는"), pg.inner_text("#pvCount"))
        pg.fill("#pvQ", "")
        pg.wait_for_timeout(200)
        pv_t = pg.evaluate("document.querySelector('#pvList .pvtitle').textContent")
        pv_tq = re.sub(r"\s+", "", " ".join(pv_t.split()[:2]))
        pg.fill("#pvQ", pv_tq)
        pg.wait_for_timeout(250)
        pv_hit = pg.evaluate("() => { const r=document.querySelector('#pvList .pvtitle'); return r ? r.textContent : ''; }")
        check("패드 띄어쓰기 무시 검색", pv_hit == pv_t, {"q": pv_tq, "hit": pv_hit})
        pg.fill("#pvQ", "")
        pg.wait_for_timeout(200)
        # 패드 행 회색 PDF 버튼 → 요청 시트
        pv_req = pg.evaluate("() => { const b=document.querySelector('#pvList .pvrow .chip.pdf.req'); b.click(); return {vid:b.getAttribute('data-vid'), t:b.getAttribute('data-t'), a:b.getAttribute('data-a')}; }")
        pg.wait_for_timeout(500)
        pv_sheet = pg.evaluate("() => ({open: !document.getElementById('pdfSheet').hidden, msg: document.getElementById('pdfSheetMsg').textContent, yt: document.getElementById('pdfYt').getAttribute('href')})")
        pv_exp = f"JDrum 드럼악보 PDF 채보 요청: {pv_req['t']} — {pv_req['a']} (https://youtu.be/{pv_req['vid']})"
        check("패드 행 PDF 요청 시트", pv_sheet["open"] and pv_sheet["msg"] == pv_exp and pv_sheet["yt"] == "https://youtu.be/" + pv_req["vid"], pv_sheet)
        pg.evaluate("document.getElementById('pdfClose').click()")
        pg.wait_for_timeout(200)
        pg.evaluate("document.querySelector('#pvGradeChips [data-pvgrade=\"all\"]').click()")
        pg.wait_for_timeout(200)
        pg.evaluate("document.getElementById('pvList').scrollIntoView({block:'start'})")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_pad_videos.png"), full_page=False)

        # 3) 아카이브 3단계
        pg.evaluate("document.querySelector('.area[data-area=\"archive\"]').click()")
        pg.wait_for_timeout(400)
        segs = pg.evaluate("Array.from(document.querySelectorAll('.segarc .segbtn')).map(b=>b.innerText.replace(/\\n/g,' ').trim())")
        check("1단계 큰 분류 6탭 (전체 채널 6,291 / 가요 3,026 / 팝·록 604 / 쉬운드럼·트로트 1,914 / CCM·찬양 747 / 내 유튜브)", segs == ["전체 채널 6,291곡", "가요 3,026곡", "팝·록 604곡", "쉬운드럼·트로트 1,914곡", "CCM·찬양 747곡", "내 유튜브"], segs)
        # 2027-01-01: 큰 분류 탭 한 줄 가로 스크롤 (flex·nowrap·overflow-x auto · 탭 안 찌그러짐 · 페이지 가로 넘침 0)
        seg_layout = pg.evaluate("""() => {
          const s = document.querySelector('.segarc'); const cs = getComputedStyle(s);
          const bs = Array.from(s.querySelectorAll('.segbtn'));
          const w = bs.map(b => Math.round(b.getBoundingClientRect().width));
          const sg = bs.filter(b => b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 1).length;
          const nm = bs.filter(b => { const n = b.querySelector('.segname'); return !n || n.scrollWidth > n.clientWidth + 1; }).length;
          return { n: bs.length, disp: cs.display, wrap: cs.flexWrap, ws: cs.whiteSpace, ovx: cs.overflowX, sw: s.scrollWidth, cw: s.clientWidth, widths: w,
                   flex: bs.map(b => getComputedStyle(b).flexGrow + ' ' + getComputedStyle(b).flexShrink + ' ' + getComputedStyle(b).flexBasis),
                   sbw: cs.scrollbarWidth, sg: sg, nm: nm, docOv: document.documentElement.scrollWidth - document.documentElement.clientWidth };
        }""")
        check("큰 분류 탭 한 줄 가로 스크롤 (flex · nowrap · overflow-x auto · scrollbar-width none · flex:0 0 auto)", seg_layout["n"] == 6 and seg_layout["disp"] == "flex" and seg_layout["wrap"] == "nowrap" and seg_layout["ws"] == "nowrap" and seg_layout["ovx"] == "auto" and seg_layout["sbw"] == "none" and seg_layout["sw"] > seg_layout["cw"] and seg_layout["docOv"] <= 0 and seg_layout["sg"] == 0 and seg_layout["nm"] == 0 and all(f == "0 0 auto" for f in seg_layout["flex"]) and min(seg_layout["widths"]) >= 56, seg_layout)
        first_rows = pg.evaluate("""() => Array.from(document.querySelectorAll('#pageList .row')).slice(0,3).map(r=>{const a=r.querySelector('a.hit');return {id:r.getAttribute('data-id'),href:a?a.getAttribute('href'):'',tgt:a?a.getAttribute('target'):'',rel:a?a.getAttribute('rel'):''};})""")
        check("전체 채널 첫 행 직링크", len(first_rows) == 3 and all(r["href"] == "https://youtu.be/" + r["id"] and r["tgt"] == "_blank" and r["rel"] == "noopener" for r in first_rows), first_rows)
        pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_archive.png"), full_page=False)

        # 채널 칩 8개 → 부기드럼 선택
        chips = pg.evaluate("Array.from(document.querySelectorAll('#chChips .chip')).map(b=>b.textContent.trim())")
        check("2단계 채널 칩 8개 (6채널)", chips == ["전체", "ABC채널(643곡)", "부기드럼채널(616곡)", "앳더드럼채널(876곡)", "세영드럼채널(466곡)", "알려드럼채널(1029곡)", "인천쉬운드럼(1914곡)", "CCM·드럼을부탁해(747곡)"], chips)
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"boogie\"]').click()")
        pg.wait_for_timeout(400)
        boogie = pg.evaluate("""() => {
          const rows = Array.from(document.querySelectorAll('#pageList .row'));
          const a = rows[0] ? rows[0].querySelector('a.hit') : null;
          return { n: rows.length, href: a ? a.getAttribute('href') : '', tgt: a ? a.target : '', count: document.getElementById('allCount').textContent };
        }""")
        check("부기드럼 616곡 · 첫 페이지 50행 직링크", boogie["n"] == 50 and re.match(r"^https://youtu\.be/[A-Za-z0-9_-]{11}$", boogie["href"]) and "616곡" in boogie["count"], boogie)
        # 인기 채널 행(PDF 요청 버튼) — 첫 페이지 50행
        ch_req = pg.evaluate("() => { const rows=Array.from(document.querySelectorAll('#pageList .row.chrow')); return {rows:rows.length, req:document.querySelectorAll('#pageList .row.chrow .chip.pdf.req').length, on:document.querySelectorAll('#pageList .row.chrow .chip.pdf.on').length, perRow:rows.filter(r=>r.querySelectorAll('.chip.pdf').length!==1).length}; }")
        check("인기 채널 행 PDF 요청 버튼 50개", ch_req["rows"] == 50 and ch_req["req"] == 50 and ch_req["on"] == 0 and ch_req["perRow"] == 0, ch_req)
        # 인기 채널 행 PDF 버튼 → 요청 시트(채널명이 아티스트 자리에)
        pg.evaluate("""() => { const el = document.querySelector('#allCountRow'); const nav = document.querySelector('.areanav'); const off = (nav ? nav.getBoundingClientRect().height : 0) + 10; window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - off); }""")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_channel.png"), full_page=False)
        ch_btn = pg.evaluate("() => { const b=document.querySelector('#pageList .row.chrow .chip.pdf.req'); b.click(); return {vid:b.getAttribute('data-vid'), t:b.getAttribute('data-t'), a:b.getAttribute('data-a')}; }")
        pg.wait_for_timeout(500)
        ch_sheet = pg.evaluate("() => ({open: !document.getElementById('pdfSheet').hidden, msg: document.getElementById('pdfSheetMsg').textContent, yt: document.getElementById('pdfYt').getAttribute('href'), stat: document.getElementById('pdfSheetStat').textContent})")
        ch_exp = f"JDrum 드럼악보 PDF 채보 요청: {ch_btn['t']} — {ch_btn['a']} (https://youtu.be/{ch_btn['vid']})"
        check("인기 채널 행 PDF 요청 시트", ch_sheet["open"] and ch_sheet["msg"] == ch_exp and ch_sheet["yt"] == "https://youtu.be/" + ch_btn["vid"] and ch_sheet["stat"] == "복사됨", ch_sheet)
        pg.evaluate("document.getElementById('pdfClose').click()")
        pg.wait_for_timeout(200)
        # 더 보기로 616행 전체 확인
        for _ in range(20):
            if pg.evaluate("document.getElementById('moreBtn').hidden"):
                break
            pg.evaluate("document.getElementById('moreBtn').click()")
        b_all = pg.evaluate("Array.from(document.querySelectorAll('#pageList .row a.hit')).map(a=>a.getAttribute('href'))")
        check("부기드럼 616편 전부 직링크", len(b_all) == 616 and len(set(b_all)) == 616 and all(x.startswith("https://youtu.be/") for x in b_all), len(b_all))
        ch_req_all = pg.evaluate("() => ({req:document.querySelectorAll('#pageList .row.chrow .chip.pdf.req').length, on:document.querySelectorAll('#pageList .row.chrow .chip.pdf.on').length})")
        check("부기드럼 616편 PDF 요청 버튼 616개", ch_req_all["req"] == 616 and ch_req_all["on"] == 0, ch_req_all)

        # 다른 5채널 편수 (신규 알려드럼 1,029 · 인천쉬운드럼K뮤직 1,914 포함)
        for key, name, n in [("atthedrum", "앳더드럼채널", 876), ("seyougdrum", "세영드럼채널", 466), ("alyeodrum", "알려드럼채널", 1029), ("incheondrum", "인천쉬운드럼K뮤직", 1914), ("rladudaks", "CCM·드럼을부탁해", 747)]:
            pg.evaluate(f"document.querySelector('#chChips .chip[data-ch=\"{key}\"]').click()")
            pg.wait_for_timeout(300)
            c = pg.evaluate("document.getElementById('allCount').textContent")
            check(f"{name} {n}곡 로드", f"{n:,}곡 중" in c, c)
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
        # 추천 채보 카드(Long Train Runnin' — 검수 완료지만 맛보기 3곡 밖) → 🔒 레슨·회원 전용 안내 모달
        trbadge = pg.evaluate("() => ({txt: document.querySelector('#trCard .trk').textContent.trim(), btn: document.querySelector('#trCard .trpdf').textContent.trim()})")
        check("추천 채보 카드 🔒 레슨·회원 전용 배지", "🔒 레슨·회원 전용" in trbadge["txt"] and "레슨·회원 전용 안내" in trbadge["btn"], trbadge)
        pg.evaluate("document.querySelector('#trCard .trpdf').click()")
        pg.wait_for_timeout(500)
        mg = pg.evaluate("""() => { const g=document.getElementById('memberGate'); const w=document.getElementById('mgAdmin'); const a=document.getElementById('mgAdminPdf'); return {open: !g.hidden, title: document.getElementById('mgTitle').textContent, meta: document.getElementById('mgMeta').textContent, imgs: g.querySelectorAll('img').length, txt: g.innerText, links: Array.from(g.querySelectorAll('a')).map(a=>a.getAttribute('href')), svHidden: document.getElementById('scoreViewer').hidden, adminHidden: w.hidden, adminTxt: a.textContent.trim(), adminHref: a.getAttribute('href'), adminTarget: a.getAttribute('target'), adminRel: a.getAttribute('rel'), adminNote: w.querySelector('.mgadminnote') ? w.querySelector('.mgadminnote').textContent : ''}; }""")
        check("추천 채보 카드 → 레슨·회원 전용 안내 모달(악보 이미지 0)", mg["open"] and mg["svHidden"] and mg["imgs"] == 0 and mg["title"].startswith("Long Train Runnin'") and "A4 5쪽" in mg["meta"], mg)
        check("🔒 모달 하단에 🔑 관리자 PDF 열기(비공개 드라이브 · 소유자 구글 계정 전용)", (not mg["adminHidden"]) and mg["adminTxt"] == "🔑 관리자 PDF 열기" and mg["adminHref"] == "https://drive.google.com/file/d/1m5uOvy1P24Wu8gQXiMG68xGPvzJfUjmQ/view" and mg["adminTarget"] == "_blank" and mg["adminRel"] == "noopener" and mg["adminNote"] == "비공개 드라이브 · 소유자 구글 계정 전용", {k: mg[k] for k in ("adminHidden", "adminTxt", "adminHref", "adminTarget", "adminRel", "adminNote")})
        check("안내 문구 · 레슨회원/악보회원 두 그룹 · 문의 링크", all(k in mg["txt"] for k in ("전체 PAS 표준 채보 악보(104곡·439쪽)", "JDrum 연습실 레슨·수강 회원 전용", "레슨회원", "무료 사용", "악보회원", "계좌이체", "가입·입금 계좌 안내: JDrum 연습실 문의", "JDrum 연습실 안내", "오리지널 연습 교재·레슨 문의")) and "존스뮤직" not in mg["txt"] and len(mg["links"]) == 4 and mg["links"].count("https://www.spacecloud.kr/space/83678") == 2 and mg["links"].count("https://drive.google.com/file/d/1m5uOvy1P24Wu8gQXiMG68xGPvzJfUjmQ/view") == 1 and mg["links"].count("member.html") == 1, mg["links"])
        check("회원 안내 모달에 🎥 하이브리드 영상 코칭 안내", all(k in mg["txt"] for k in ("🎥 하이브리드 영상 코칭 (준비 중 · 상담 가능)", "정면·측면 30~60초 연습 영상", "어깨·팔꿈치·손목 높이", "허리 자세", "좌우 스트로크 대칭", "템포 흔들림", "JDrum 선생님 1분 핵심 피드백", "건별 / 월정액", "JDrum 연습실 문의")) and "다나존스" not in mg["txt"] and not re.search(r"\d{2,}[-\s]\d{2,}[-\s]\d{2,}", mg["txt"]), mg["txt"][-200:])
        check("계좌번호 노출 0 (안내 문구만)", not re.search(r"\d{2,}[-\s]\d{2,}[-\s]\d{2,}", mg["txt"]), mg["txt"][:60])
        pg.screenshot(path=str(HERE / "verify_locked.png"), full_page=False)
        pg.screenshot(path=str(HERE / "locked_modal_admin_pdf.png"), full_page=False)
        pg.evaluate("document.getElementById('mgClose').click()")
        pg.wait_for_timeout(200)
        check("회원 안내 모달 닫기", pg.evaluate("document.getElementById('memberGate').hidden") is True)
        # 드라이브 매핑이 없는 곡은 🔑 관리자 PDF 열기 숨김
        pg.evaluate("window.__saveDrv = window.JDRUM_DRIVE_PDF['4odee6N7Ze0']; delete window.JDRUM_DRIVE_PDF['4odee6N7Ze0']; document.querySelector('#trCard .trpdf').click();")
        pg.wait_for_timeout(200)
        nodrv = pg.evaluate("() => ({adminHidden: document.getElementById('mgAdmin').hidden, href: document.getElementById('mgAdminPdf').getAttribute('href')})")
        check("매핑 없는 곡은 🔑 관리자 PDF 열기 숨김", nodrv["adminHidden"] is True and nodrv["href"] == "#", nodrv)
        pg.evaluate("window.JDRUM_DRIVE_PDF['4odee6N7Ze0'] = window.__saveDrv; delete window.__saveDrv; document.getElementById('mgClose').click();")
        pg.wait_for_timeout(200)

        # 2027-01-01 무료 맛보기 = JDrum 연습실 오리지널 연습곡 3종 (기성곡 3곡은 81/81 잠금 전환)
        org_sec = pg.evaluate("""() => {
          const sec = document.getElementById('origSamples'); if (!sec) return null;
          const cards = Array.from(sec.querySelectorAll('.origcard'));
          const r = sec.getBoundingClientRect(); const vw = document.documentElement.clientWidth;
          return {
            head: document.getElementById('origHead').innerText.replace(/\\n/g, ' ').replace(/\\s+/g, ' ').trim(),
            sub: sec.querySelector('.secsub').innerText,
            n: cards.length, vis: r.height > 0 && r.right <= vw + 0.5 && r.left >= -0.5,
            cut: cards.filter(c => c.scrollWidth > c.clientWidth + 1).length,
            cards: cards.map(c => ({id: c.getAttribute('data-orig-open'), badge: c.querySelector('.origbadge') ? c.querySelector('.origbadge').textContent.trim() : '', title: c.querySelector('.origtitle') ? c.querySelector('.origtitle').innerText.replace(/\\s+/g, ' ').trim() : '', meta: c.querySelector('.origmeta') ? c.querySelector('.origmeta').textContent.trim() : '', open: c.querySelector('.origopen') ? c.querySelector('.origopen').textContent.trim() : '', tag: c.tagName, aria: c.getAttribute('aria-label')})),
            order: (() => { const els = Array.from(document.getElementById('areaArchive').children); return els.indexOf(sec); })()
          };
        }""")
        exp_cards = [
            {"id": "sample_orig_01", "title": "01 기본 8비트 그루브 & 4마디 필인", "meta": "초급 · 4/4 · ♩=90 · 16마디"},
            {"id": "sample_orig_02", "title": "02 16비트 펑크 & 리듬 변형 연습", "meta": "중급 · 4/4 · ♩=100 · 16마디"},
            {"id": "sample_orig_03", "title": "03 12/8 슬로우 록 & 셔플 연습", "meta": "입문~중급 · 12/8 · ♩.=66 · 16마디"},
        ]
        check("무료 맛보기 섹션 — '무료 맛보기 · 오리지널 맛보기 3종' · 카드 3장 · 잘림 0 · 아카이브 맨 위 표시", org_sec is not None and org_sec["head"] == "무료 맛보기 오리지널 맛보기 3종" and "오리지널" in org_sec["sub"] and org_sec["n"] == 3 and org_sec["vis"] and org_sec["cut"] == 0 and org_sec["order"] == 0, org_sec)
        check("오리지널 맛보기 카드 3장 — 제목·난이도·박자·BPM·마디·'JDrum 연습실 오리지널' 배지", all(org_sec["cards"][i]["id"] == exp_cards[i]["id"] and org_sec["cards"][i]["title"] == exp_cards[i]["title"] and org_sec["cards"][i]["meta"] == exp_cards[i]["meta"] and org_sec["cards"][i]["badge"] == "JDrum 연습실 오리지널" and org_sec["cards"][i]["open"] == "악보 보기 · A4 1쪽" and org_sec["cards"][i]["tag"] == "BUTTON" and "드럼악보 무료 맛보기 바로 보기" in (org_sec["cards"][i]["aria"] or "") for i in range(3)), org_sec["cards"])
        for _oi, _oc in enumerate(exp_cards):
            pg.evaluate(f"document.querySelector('#origSamples .origcard[data-orig-open=\"{_oc['id']}\"]').click()")
            pg.wait_for_timeout(400)
            sv = pg.evaluate("""() => { const sv=document.getElementById('scoreViewer'); const img=sv.querySelector('img'); const g=document.getElementById('memberGate'); return {open: !sv.hidden, imgs: sv.querySelectorAll('img').length, src: img?img.getAttribute('src'):'', w: img?img.getAttribute('width'):'', h: img?img.getAttribute('height'):'', alt: img?img.getAttribute('alt'):'', page: document.getElementById('svPage').textContent, title: document.getElementById('svTitle').textContent, meta: document.getElementById('svMeta').textContent, kicker: sv.querySelector('.svkicker').textContent.trim(), mgHidden: g.hidden}; }""")
            check(f"오리지널 {_oc['id']} 카드 → 악보 뷰어 (1200px webp · 1쪽 · JDrum 연습실 오리지널)", sv["open"] and sv["imgs"] == 1 and sv["src"] == f"scores/{_oc['id']}.webp" and sv["w"] == "1200" and sv["h"] == "1698" and sv["page"] == "1 / 1" and sv["title"] == _oc["title"][3:] and "JDrum 연습실 오리지널" in sv["meta"] and _oc["meta"] in sv["meta"] and "A4 1쪽" in sv["meta"] and sv["mgHidden"] and "PAS 표준 드럼악보" in sv["kicker"], sv)
            pg.evaluate("document.getElementById('svClose').click()")
            pg.wait_for_timeout(150)
        check("오리지널 맛보기 뷰어 닫기", pg.evaluate("document.getElementById('scoreViewer').hidden") is True)

        # 기성곡 3곡(빗속에서·Ob-La-Di·서울의 달)도 81/81 잠금 — Ob-La-Di 행 → 🔒 회원 안내 모달 + 🔑 관리자 PDF 열기
        pg.evaluate("window.scrollTo(0,0)")
        pg.fill("#qAll", "Ob-La-Di")
        pg.wait_for_timeout(300)
        ob = pg.evaluate("() => { const r=document.querySelector('#pageList .row[data-id=\"dLhU9HIj67w\"] .chip.pdf'); const rows=Array.from(document.querySelectorAll('#pageList .row')); return {txt: r ? r.textContent.replace(/\\s+/g,' ').trim() : '', cls: r ? r.className : '', gate: r ? r.getAttribute('data-member-gate') : '', scoreOpen: r ? r.getAttribute('data-score-open') : '', n: rows.length, lock: rows.filter(x=>x.querySelector('.chip.pdf.lock')).length, smp: rows.filter(x=>x.querySelector('.chip.pdf.on.smp')).length}; }")
        check("옛 맛보기 곡(Ob-La-Di) 행도 '🔒 레슨·회원 전용' 배지 · 검색 결과 무료 맛보기 배지 0", "lock" in (ob["cls"] or "") and ob["scoreOpen"] is None and ob["gate"] == "dLhU9HIj67w" and re.sub(r"\s+", "", ob["txt"]) == "🔒레슨·회원전용" and ob["smp"] == 0 and ob["lock"] == ob["n"], ob)
        pg.evaluate("document.querySelector('#pageList .row[data-id=\"dLhU9HIj67w\"] .chip.pdf').click()")
        pg.wait_for_timeout(500)
        obg = pg.evaluate("""() => { const sv=document.getElementById('scoreViewer'); const g=document.getElementById('memberGate'); const a=document.getElementById('mgAdminPdf'); return {open: !g.hidden, svOpen: !sv.hidden, svImgs: sv.querySelectorAll('img').length, title: document.getElementById('mgTitle').textContent, meta: document.getElementById('mgMeta').textContent, adminHidden: document.getElementById('mgAdmin').hidden, adminHref: a.getAttribute('href'), adminTxt: a.textContent.trim(), foot: document.querySelector('#memberGate .mgfoot').textContent.trim(), txt: g.innerText}; }""")
        check("Ob-La-Di, Ob-La-Da 🔒 모달 (악보 이미지 0 · The Beatles · A4 4쪽)", obg["open"] and not obg["svOpen"] and obg["svImgs"] == 0 and obg["title"] == "Ob-La-Di, Ob-La-Da" and "A4 4쪽" in obg["meta"] and "The Beatles" in obg["meta"], obg)
        check("Ob-La-Di 🔑 관리자 PDF 열기 링크 (81/81 드라이브 매핑)", (not obg["adminHidden"]) and obg["adminTxt"] == "🔑 관리자 PDF 열기" and re.match(r"^https://drive\.google\.com/file/d/[A-Za-z0-9_-]{20,}/view$", obg["adminHref"] or "") is not None, obg["adminHref"])
        check("🔒 모달 무료 맛보기 안내 문구 — 오리지널 연습곡 3종은 ‘무료 맛보기’에서 바로 열어 볼 수 있어요", "오리지널 연습곡 3종은 ‘무료 맛보기’에서 바로 열어 볼 수 있어요." in obg["foot"] and "맛보기 3곡은" not in obg["txt"], obg["foot"])
        pg.evaluate("document.getElementById('mgClose').click()")
        pg.wait_for_timeout(200)
        pg.fill("#qAll", "")
        pg.wait_for_timeout(200)

        # 기성곡 81곡 전원 잠금 — ABC 643곡 정적 행(숨은 풀 #vlist)에 무료 맛보기 0 · 잠금 배지 = JDRUM_LOCKED 곡 수와 일치
        vlock = pg.evaluate("""() => { const map = new Map(); document.querySelectorAll('#vlist .row, #pageList .row').forEach(r => { const id = r.getAttribute('data-id'); if (id && id.indexOf('ch_') !== 0) map.set(id, r); }); const rows = Array.from(map.values()); const L = window.JDRUM_LOCKED || {}; return { rows: rows.length, locked: rows.filter(r => !!L[r.getAttribute('data-id')]).length, sample: rows.filter(r => r.getAttribute('data-pdf') === 'sample').length, lockChip: rows.filter(r => r.querySelectorAll('.chip.pdf.lock').length === 1).length, smpChip: rows.filter(r => r.querySelector('.chip.pdf.on.smp')).length, bad: rows.filter(r => { const id = r.getAttribute('data-id'); return !!L[id] !== !!r.querySelector('.chip.pdf.lock'); }).map(r => r.getAttribute('data-id')).slice(0, 5) }; }""")
        check("ABC 643곡 정적 행 — 기성곡 잠금 배지 = 81곡 중 ABC 곡 전부 · 무료 맛보기 배지 0", vlock["rows"] == 643 and vlock["sample"] == 0 and vlock["smpChip"] == 0 and vlock["locked"] == vlock["lockChip"] and vlock["locked"] > 0 and vlock["bad"] == [], vlock)

        # 3-2) 통합 검색: 띄어쓰기 무시 · 부분 입력(멈추) · 낱말 AND · 전체 채널 6,291곡
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"all\"]').click()")
        pg.wait_for_timeout(300)

        def search_all(q, enter=False):
            pg.fill("#qAll", q)
            if enter:
                pg.press("#qAll", "Enter")
            pg.wait_for_timeout(300)
            return pg.evaluate("""() => Array.from(document.querySelectorAll('#pageList .row')).map(r => ({id: r.getAttribute('data-id'), title: r.querySelector('.stitle') ? r.querySelector('.stitle').textContent : '', pdf: r.querySelector('.chip.pdf') ? r.querySelector('.chip.pdf').textContent.trim() : '', on: !!r.querySelector('.chip.pdf.on'), smp: !!r.querySelector('.chip.pdf.on.smp'), lock: !!r.querySelector('.chip.pdf.lock'), req: !!r.querySelector('.chip.pdf.req')}))""")

        r1 = search_all("멈추지말아요")
        check("검색 '멈추지말아요'(띄어쓰기 없음) → 4건 (ABC 1 + 인천쉬운드럼 3) · 첫 행 98AsWOh-Nug", len(r1) == 4 and r1[0]["id"] == "98AsWOh-Nug" and "멈추지 말아요" in r1[0]["title"] and {x["id"] for x in r1[1:]} == {"ch_QF99XSVhfuE", "ch_HfpwyaLWxi0", "ch_Bc6PVz605YY"}, r1)
        cnt1 = pg.inner_text("#allCount")
        check("검색 결과 수 표시 6,291곡 중 4곡", "6,291곡 중 4곡 보기" in cnt1 and "멈추지말아요" in cnt1, cnt1)
        check("검수 완료 98AsWOh-Nug 행에 🔒 레슨·회원 전용 배지", r1[0]["id"] == "98AsWOh-Nug" and not r1[0]["on"] and not r1[0]["req"] and re.sub(r"\s+", "", r1[0]["pdf"]) == "🔒레슨·회원전용" and r1[0]["lock"], r1[0])
        pg.evaluate("document.querySelector('#pageList .row').scrollIntoView({block:'center'})")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_search.png"), full_page=False)

        r1e = search_all("멈추지말아요", enter=True)
        check("검색 Enter 조회도 같이 98AsWOh-Nug 첫 행 4건", len(r1e) == 4 and r1e[0]["id"] == "98AsWOh-Nug", r1e)
        r2 = search_all("멈추지 말아요")
        check("검색 '멈추지 말아요'(공백 있음) → 첫 행 98AsWOh-Nug 4건", len(r2) == 4 and r2[0]["id"] == "98AsWOh-Nug", r2)
        r3 = search_all("멈추")
        check("검색 '멈추' → 멈추로 시작하는 곡 둘 + 인천쉬운드럼 4편", len(r3) == 6 and {x["id"] for x in r3} == {"98AsWOh-Nug", "8pxr-qce13U", "ch_EvC02Ja5cvA", "ch_QF99XSVhfuE", "ch_HfpwyaLWxi0", "ch_Bc6PVz605YY"}, r3)
        cnt3 = pg.inner_text("#allCount")
        check("검색 '멈추' 결과 수 6,291곡 중 6곡", "6,291곡 중 6곡 보기" in cnt3, cnt3)
        r4 = search_all("무당 멈추지")
        check("검색 '무당 멈추지'(낱말 AND) → 첫 행 98AsWOh-Nug 4건", len(r4) == 4 and r4[0]["id"] == "98AsWOh-Nug", r4)

        # 3-2b) 검수 완료 98AsWOh-Nug(멈추지 말아요) 🔒 레슨·회원 전용 → 악보 이미지 없는 회원 안내 모달 (맛보기 3곡 밖)
        search_all("멈추지말아요")
        pg.evaluate("document.querySelector('#pageList .row[data-id=\"98AsWOh-Nug\"] .chip.pdf.lock').click()")
        pg.wait_for_timeout(500)
        svm = pg.evaluate("""() => { const sv=document.getElementById('scoreViewer'); const g=document.getElementById('memberGate'); return {open: !g.hidden, svOpen: !sv.hidden, svImgs: sv.querySelectorAll('img').length, mgImgs: g.querySelectorAll('img').length, title: document.getElementById('mgTitle').textContent, meta: document.getElementById('mgMeta').textContent, adminHidden: document.getElementById('mgAdmin').hidden, adminHref: document.getElementById('mgAdminPdf').getAttribute('href')}; }""")
        check("멈추지 말아요 🔒 레슨·회원 전용 안내 모달 (악보 이미지 0 · A4 3쪽)", svm["open"] and not svm["svOpen"] and svm["svImgs"] == 0 and svm["mgImgs"] == 0 and svm["title"] == "멈추지 말아요" and "A4 3쪽" in svm["meta"], svm)
        check("멈추지 말아요 🔑 관리자 PDF 열기 링크", (not svm["adminHidden"]) and svm["adminHref"] == "https://drive.google.com/file/d/16FcWl_14-JrmTmq6C4GroVGiJUmwZ5kg/view", svm)
        pg.evaluate("document.getElementById('mgClose').click()")
        pg.wait_for_timeout(200)

        # 3-2c) 검수 완료 Ra_uCzyNRfE(CCM·찬양 · 드럼을부탁해) 🔒 레슨·회원 전용 (인기 채널 행 · 동적 잠금 배지)
        r_ccm = search_all("빛으로비추시네")
        r_ccm_hit = [x for x in r_ccm if x["id"] == "ch_Ra_uCzyNRfE"]
        check("검색 '빛으로비추시네' → ch_Ra_uCzyNRfE 1건 · 🔒 레슨·회원 전용 배지", len(r_ccm_hit) == 1 and r_ccm_hit[0]["lock"] and not r_ccm_hit[0]["on"] and re.sub(r"\s+", "", r_ccm_hit[0]["pdf"]) == "🔒레슨·회원전용" and "만나워십" in r_ccm_hit[0]["title"] and all(x["lock"] for x in r_ccm if x["id"] == "ch_Ra_uCzyNRfE"), r_ccm)
        check("같은 검색에 알려드럼 신규 2편도 함께 (총 3건)", len(r_ccm) == 3 and {x["id"] for x in r_ccm} == {"ch_Ra_uCzyNRfE", "ch_9Wejt_qEvzc", "ch_wsVrlHCbUUM"}, r_ccm)
        pg.evaluate("document.querySelector('#pageList .row[data-id=\"ch_Ra_uCzyNRfE\"] .chip.pdf.lock').click()")
        pg.wait_for_timeout(500)
        svc = pg.evaluate("""() => { const sv=document.getElementById('scoreViewer'); const g=document.getElementById('memberGate'); return {open: !g.hidden, svOpen: !sv.hidden, svImgs: sv.querySelectorAll('img').length, title: document.getElementById('mgTitle').textContent, meta: document.getElementById('mgMeta').textContent, adminHref: document.getElementById('mgAdminPdf').getAttribute('href')}; }""")
        check("빛으로 비추시네 🔒 레슨·회원 전용 안내 모달 (A4 7쪽 · 이미지 0)", svc["open"] and not svc["svOpen"] and svc["svImgs"] == 0 and svc["title"] == "빛으로 비추시네" and "A4 7쪽" in svc["meta"], svc)
        check("빛으로 비추시네(채널 행) 🔑 관리자 PDF 열기 링크", svc["adminHref"] == "https://drive.google.com/file/d/1T4783NP2KvZe8WqkpK6Z14iz_0plPXKm/view", svc["adminHref"])
        pg.evaluate("document.getElementById('mgClose').click()")
        pg.wait_for_timeout(200)

        # 3-2d) 검수 완료 50MSofrFuaA(세영드럼 · Endless) 🔒 레슨·회원 전용
        r_se = search_all("Endless")
        r_se_hit = [x for x in r_se if x["id"] == "ch_50MSofrFuaA"]
        check("검색 'Endless' → ch_50MSofrFuaA 1건 · 🔒 레슨·회원 전용 배지", len(r_se_hit) == 1 and r_se_hit[0]["lock"] and not r_se_hit[0]["on"] and re.sub(r"\s+", "", r_se_hit[0]["pdf"]) == "🔒레슨·회원전용" and "플라워" in r_se_hit[0]["title"], r_se)
        pg.evaluate("document.querySelector('#pageList .row[data-id=\"ch_50MSofrFuaA\"] .chip.pdf.lock').click()")
        pg.wait_for_timeout(500)
        sve = pg.evaluate("""() => { const sv=document.getElementById('scoreViewer'); const g=document.getElementById('memberGate'); return {open: !g.hidden, svOpen: !sv.hidden, svImgs: sv.querySelectorAll('img').length, title: document.getElementById('mgTitle').textContent, meta: document.getElementById('mgMeta').textContent, adminHref: document.getElementById('mgAdminPdf').getAttribute('href')}; }""")
        check("Endless 🔒 레슨·회원 전용 안내 모달 (A4 4쪽 · 이미지 0)", sve["open"] and not sve["svOpen"] and sve["svImgs"] == 0 and sve["title"] == "Endless" and "A4 4쪽" in sve["meta"], sve)
        check("Endless(채널 행) 🔑 관리자 PDF 열기 링크", sve["adminHref"] == "https://drive.google.com/file/d/1wME0xLdl3DxsUfdkeNDQwRm3RCYdSunQ/view", sve["adminHref"])
        pg.evaluate("document.getElementById('mgClose').click()")
        pg.wait_for_timeout(200)

        # 3-2e) 2027-01-01 신규: 알려드럼 · 인천쉬운드럼K뮤직 6채널 · 쉬운 드럼·트로트 카테고리 · 🎥 하이브리드 영상 코칭 안내
        full = pg.evaluate("() => { const f=window.JDRUM_CHANNELS_FULL||{}; return {total:f.total, n:(f.channels||[]).length, keys:(f.channels||[]).map(c=>c.key+':'+c.videos.length+':'+c.category), upd:f.updated_at, ids:(f.channels||[]).reduce((a,c)=>a+c.videos.length,0)}; }")
        check("channels-data.js 6채널 5,648편 (알려드럼 1,029 · 인천쉬운드럼 1,914)", full["total"] == 5648 and full["n"] == 6 and full["ids"] == 5648 and full["upd"] == "2027-01-01" and "alyeodrum:1029:cover" in full["keys"] and "incheondrum:1914:easy" in full["keys"], full)
        pg.fill("#qAll", "")
        pg.wait_for_timeout(200)
        pg.evaluate("document.querySelector('#segCatEasy').click()")
        pg.wait_for_timeout(400)
        easy = pg.evaluate("""() => ({cls: document.getElementById('allCount').textContent, n: document.querySelectorAll('#pageList .row').length, chipsHidden: document.getElementById('chChipsRow').hidden, head: Array.from(document.querySelectorAll('#chChannelHeads .chheadblock')).filter(h=>!h.hidden).map(h=>h.innerText), link: Array.from(document.querySelectorAll('#chChannelHeads .chheadblock')).filter(h=>!h.hidden).map(h=>{const a=h.querySelector('a.chlink');return a?a.getAttribute('href'):'';}), first: document.querySelector('#pageList .row a.hit') ? document.querySelector('#pageList .row a.hit').getAttribute('href') : '', ov: document.documentElement.scrollWidth - document.documentElement.clientWidth})""")
        check("쉬운 드럼·트로트 카테고리 → 인천쉬운드럼K뮤직 1,914곡 · 채널 칩 숨김 · 채널 안내", "1,914곡 중 1,914곡 보기" in easy["cls"] and easy["n"] == 50 and easy["chipsHidden"] and len(easy["head"]) == 1 and "인천쉬운드럼K뮤직" in easy["head"][0] and "@인천쉬운드럼" in easy["head"][0] and "쉬운 드럼 · 트로트" in easy["head"][0] and easy["link"] == ["https://www.youtube.com/channel/UCpOhIYoCDb0PaehSU46h2hQ"] and re.match(r"^https://youtu\.be/[A-Za-z0-9_-]{11}$", easy["first"]) is not None and easy["ov"] <= 0, easy)
        # ═══ 2027-01-01: 가요 / 팝·록 탭 분리 — 3,630곡 = 가요 3,026 + 팝·록 604 ═══
        # 분류 규칙을 테스트에서 따로 계산해 건수를 맞춰 본다 — 팝·록 = ABC genre 팝·록 + 4채널(부기·앳더·세영·알려드럼) 한글 없는 제목
        ch_rule = pg.evaluate("""() => {
          const full = window.JDRUM_CHANNELS_FULL.channels; const out = {}; const hangul = /[가-힣]/;
          for (const c of full) out[c.key] = c.videos.filter(v => !hangul.test(v.t)).length;
          const abc = Array.from(document.querySelectorAll('#vlist .row'));
          const abcPop = abc.filter(r => /(팝|록|pop|rock)/i.test(r.getAttribute('data-g') || '')).length;
          return { abc: abc.length, abcPop: abcPop, chPop: out };
        }""")
        exp_pop = ch_rule["abcPop"] + sum(ch_rule["chPop"][k] for k in ("boogie", "atthedrum", "seyougdrum", "alyeodrum"))
        exp_gayo = 3630 - exp_pop
        check("분류 규칙 독립 계산 — 팝·록 604 (ABC 157 + 4채널 447) · 가요 3,026 · 합계 3,630", ch_rule["abc"] == 643 and ch_rule["abcPop"] == 157 and ch_rule["chPop"]["boogie"] == 38 and ch_rule["chPop"]["atthedrum"] == 174 and ch_rule["chPop"]["seyougdrum"] == 0 and ch_rule["chPop"]["alyeodrum"] == 235 and exp_pop == 604 and exp_gayo == 3026 and exp_pop + exp_gayo == 3630 and exp_pop + exp_gayo == 3630, {"rule": ch_rule, "pop": exp_pop, "gayo": exp_gayo})

        TAB_JS = """() => {
          const s = document.querySelector('.segarc'); const b = s.querySelector('.segbtn[aria-selected="true"]');
          const sr = s.getBoundingClientRect(), br = b.getBoundingClientRect();
          return {
            sel: b.getAttribute('data-cat'),
            cols: ['incheondrum', 'rladudaks'].every(k => { const el = document.querySelector('#chChips .chip[data-ch="' + k + '"]'); return !el || el.hidden; }),
            sumHid: ['incheondrum', 'rladudaks'].every(k => { const el = document.querySelector('#chSummary .chsumitem[data-chsum="' + k + '"]'); return !el || el.hidden; }),
            chips: Array.from(document.querySelectorAll('#chChips .chip')).filter(x => !x.hidden).map(x => x.textContent.trim()),
            sums: Array.from(document.querySelectorAll('#chSummary .chsumitem')).filter(x => !x.hidden).map(x => x.innerText.replace(/\\n/g, ' ').trim()),
            cls: document.getElementById('allCount').textContent,
            ph: document.getElementById('qAll').placeholder,
            n: document.querySelectorAll('#pageList .row').length,
            inView: br.left >= sr.left - 1 && br.right <= sr.right + 1,
            ov: document.documentElement.scrollWidth - document.documentElement.clientWidth
          };
        }"""
        ROWS_JS = """() => Array.from(document.querySelectorAll('#pageList .row')).map(r => ({ id: r.getAttribute('data-id'), ch: r.getAttribute('data-ch'), g: r.getAttribute('data-g'), t: r.querySelector('.stitle') ? r.querySelector('.stitle').textContent.trim() : '' }))"""
        stats_js = """() => ({ cls: document.getElementById('allCount').textContent, sum: document.getElementById('statSum').textContent, n: document.querySelectorAll('#pageList .row').length, empty: !document.getElementById('allEmpty').hidden, ids: Array.from(document.querySelectorAll('#pageList .row')).map(r => r.getAttribute('data-id')) })"""

        # 탭 전환: 가요 (3,026곡)
        pg.evaluate("document.querySelector('#segCatGayo').click()")
        pg.wait_for_timeout(500)
        gayo = pg.evaluate(TAB_JS)
        grows = pg.evaluate(ROWS_JS)
        check("가요 탭 선택 → 가요 · 3,026곡 중 3,026곡 보기 (채널 칩 6개 · 다른 카테고리 칩 숨김 · 선택 탭 보임)", gayo["sel"] == "gayo" and "가요 · 3,026곡 중 3,026곡 보기" in gayo["cls"] and gayo["chips"] == ["전체", "ABC채널(486곡)", "부기드럼채널(578곡)", "앳더드럼채널(702곡)", "세영드럼채널(466곡)", "알려드럼채널(794곡)"] and gayo["sums"] == ["ABC채널 486곡", "부기드럼 578곡", "앳더드럼 702곡", "세영드럼 466곡", "알려드럼 794곡"] and gayo["cols"] and gayo["sumHid"] and gayo["n"] == 50 and gayo["ph"] == "가요 3,026곡에서 곡명·가수·채널 찾기" and gayo["inView"] and gayo["ov"] <= 0, gayo)
        check("가요 탭 목록은 한글 제목·가요/트로트 곡 (ABC 팝·록·영문 4채널 곡 없음)", len(grows) == 50 and all((r["ch"] is None and r["g"] in ("가요", "트로트")) or (r["ch"] and re.search("[가-힣]", r["t"])) for r in grows) and any(r["g"] == "가요" for r in grows), grows[:3])
        check("가요 + 팝·록 건수 = 3,630 (탭 라벨 숫자)", sum(int(x.replace(",", "")) for x in re.findall(r"(\d[\d,]*)곡", " ".join(segs))) - (6291 + 1914 + 747) == 3630 and "가요 3,026곡" in segs and "팝·록 604곡" in segs, segs)
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(HERE / "tab_gayo.png"), full_page=False)

        # 가요 탭 안에서의 채널·검색·상태 필터
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"boogie\"]').click()")
        pg.wait_for_timeout(400)
        gb = pg.evaluate(stats_js)
        gb_rows = pg.evaluate(ROWS_JS)
        check("가요 탭 · 부기드럼채널 → 578곡 (탭 안 건수) · 50행 모두 한글 제목", "가요 · 부기드럼채널 · 578곡 중 578곡 보기" in gb["cls"] and gb["n"] == 50 and all(r["ch"] == "boogie" and re.search("[가-힣]", r["t"]) for r in gb_rows), gb)
        pg.fill("#qAll", "사랑했지만")
        pg.wait_for_timeout(350)
        gbs = pg.evaluate(stats_js)
        check("가요 탭 · 부기드럼 안에서 검색 '사랑했지만' → 0곡 (다른 채널 곡이 섞이지 않음)", "578곡 중 0곡 보기" in gbs["cls"] and gbs["n"] == 0 and gbs["empty"], gbs)
        pg.fill("#qAll", "")
        pg.wait_for_timeout(250)
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"all\"]').click()")
        pg.wait_for_timeout(350)
        pg.fill("#qAll", "사랑했지만")
        pg.wait_for_timeout(350)
        gs = pg.evaluate(stats_js)
        gs_rows = pg.evaluate(ROWS_JS)
        check("가요 탭 검색 '사랑했지만' → 2곡 (ABC 가요 1 + 앳더드럼 한글 제목 1)", "가요 · 3,026곡 중 2곡 보기" in gs["cls"] and len(gs_rows) == 2 and {r["id"] for r in gs_rows} == {"XPsVfi_uJ-c", "ch_CPu78EaBPis"} and all(re.search("[가-힣]", r["t"]) for r in gs_rows), gs_rows)
        pg.fill("#qAll", "Hotel California")
        pg.wait_for_timeout(350)
        gh = pg.evaluate(stats_js)
        check("가요 탭 검색 'Hotel California' → 0곡 (팝·록 곡은 가요 탭에 없음)", "3,026곡 중 0곡 보기" in gh["cls"] and gh["n"] == 0, gh)
        pg.fill("#qAll", "")
        pg.wait_for_timeout(250)
        # 가요 탭 · ABC채널 → 486곡 (가요 361 + 트로트 125) · 장르 칩 '가요' → 361곡
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"abcdrum\"]').click()")
        pg.wait_for_timeout(400)
        ga = pg.evaluate("() => ({cls: document.getElementById('allCount').textContent, abcVis: !document.getElementById('abcFilters').hidden, trVis: !document.getElementById('trCard').hidden, g: Array.from(document.querySelectorAll('#pageList .row')).map(r => r.getAttribute('data-g'))})")
        check("가요 탭 · ABC채널 → 486곡 (가요+트로트만 · 팝·록 0행) · 권·장르 필터 표시", "가요 · ABC채널 · 486곡 중 486곡 보기" in ga["cls"] and ga["abcVis"] and ga["trVis"] and len(ga["g"]) == 50 and all(x in ("가요", "트로트") for x in ga["g"]), ga)
        pg.evaluate("document.querySelector('#genreChipsB .chip[data-g=\"가요\"]').click()")
        pg.wait_for_timeout(350)
        gg = pg.evaluate(stats_js)
        check("가요 탭 · ABC채널 · 장르 '가요' → 486곡 중 361곡 (트로트 125 제외)", "가요 · ABC채널 · 486곡 중 361곡 보기" in gg["cls"] and gg["n"] == 50, gg)
        pg.evaluate("document.querySelector('#genreChipsB .chip[data-g=\"all\"]').click()")
        pg.wait_for_timeout(250)
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"all\"]').click()")
        pg.wait_for_timeout(350)

        # 탭 전환: 팝·록 (604곡)
        pg.evaluate("document.querySelector('#segCatPop').click()")
        pg.wait_for_timeout(500)
        pop = pg.evaluate(TAB_JS)
        prows = pg.evaluate(ROWS_JS)
        check("팝·록 탭 선택 → 팝·록 · 604곡 중 604곡 보기 (ABC 157 · 부기 38 · 앳더 174 · 세영 0 · 알려드럼 235)", pop["sel"] == "pop" and "팝·록 · 604곡 중 604곡 보기" in pop["cls"] and pop["chips"] == ["전체", "ABC채널(157곡)", "부기드럼채널(38곡)", "앳더드럼채널(174곡)", "세영드럼채널(0곡)", "알려드럼채널(235곡)"] and pop["sums"] == ["ABC채널 157곡", "부기드럼 38곡", "앳더드럼 174곡", "세영드럼 0곡", "알려드럼 235곡"] and pop["cols"] and pop["sumHid"] and pop["n"] == 50 and pop["ph"] == "팝·록 604곡에서 곡명·가수·채널 찾기" and pop["inView"] and pop["ov"] <= 0, pop)
        check("팝·록 탭 첫 페이지는 ABC genre 팝·록 곡 (첫 행 Ob-La-Di,Ob-La-Da · 전부 data-g=팝·록)", len(prows) == 50 and prows[0]["id"] == "dLhU9HIj67w" and all(r["ch"] is None and r["g"] == "팝·록" for r in prows), prows[:3])
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(HERE / "tab_pop.png"), full_page=False)

        # 팝·록 탭 안에서의 채널·검색·상태 필터
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"boogie\"]').click()")
        pg.wait_for_timeout(400)
        pb = pg.evaluate(stats_js)
        pb_rows = pg.evaluate(ROWS_JS)
        check("팝·록 탭 · 부기드럼채널 → 38곡 (전부 영문 곡명 · 한글 0)", "팝·록 · 부기드럼채널 · 38곡 중 38곡 보기" in pb["cls"] and pb["n"] == 38 and all(r["ch"] == "boogie" and not re.search("[가-힣]", r["t"]) for r in pb_rows), pb)
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"seyougdrum\"]').click()")
        pg.wait_for_timeout(400)
        ps = pg.evaluate(stats_js)
        check("팝·록 탭 · 세영드럼채널 → 0곡 (한글 제목 채널 · 빈 안내 표시)", "팝·록 · 세영드럼채널 · 0곡 중 0곡 보기" in ps["cls"] and ps["n"] == 0 and ps["empty"], ps)
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"abcdrum\"]').click()")
        pg.wait_for_timeout(400)
        pa = pg.evaluate("() => ({cls: document.getElementById('allCount').textContent, g: Array.from(document.querySelectorAll('#pageList .row')).map(r => r.getAttribute('data-g')), n: document.querySelectorAll('#pageList .row').length})")
        check("팝·록 탭 · ABC채널 → 157곡 (전부 genre 팝·록)", "팝·록 · ABC채널 · 157곡 중 157곡 보기" in pa["cls"] and pa["n"] == 50 and all(x == "팝·록" for x in pa["g"]), pa)
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"all\"]').click()")
        pg.wait_for_timeout(350)
        pg.fill("#qAll", "Hotel California")
        pg.wait_for_timeout(350)
        ph = pg.evaluate(stats_js)
        ph_rows = pg.evaluate(ROWS_JS)
        check("팝·록 탭 검색 'Hotel California' → 2곡 (ABC 팝·록 1 + 알려드럼 영문 1)", "팝·록 · 604곡 중 2곡 보기" in ph["cls"] and len(ph_rows) == 2 and {r["id"] for r in ph_rows} == {"6_2hYl1dMnc", "ch_yIagDVuxO3g"}, ph_rows)
        pg.fill("#qAll", "사랑했지만")
        pg.wait_for_timeout(350)
        p0 = pg.evaluate(stats_js)
        check("팝·록 탭 검색 '사랑했지만' → 0곡 (가요 곡은 팝·록 탭에 없음)", "604곡 중 0곡 보기" in p0["cls"] and p0["n"] == 0 and p0["empty"], p0)
        pg.fill("#qAll", "")
        pg.wait_for_timeout(300)

        # 팝·록 탭 상태 필터(전체/연습 중/완곡) — 탭 안에서 정확히 거름
        pg.evaluate("document.querySelector('#pageList .row .chip.st[data-st=\"doing\"]').click()")
        pg.wait_for_timeout(350)
        marked = pg.evaluate("() => ({id: document.querySelector('#pageList .row').getAttribute('data-id'), sum: document.getElementById('statSum').textContent})")
        pg.evaluate("document.querySelector('#archStatChips .chip[data-st=\"doing\"]').click()")
        pg.wait_for_timeout(350)
        pd = pg.evaluate(stats_js)
        check("팝·록 탭 상태 '연습 중' → 604곡 중 1곡 (표시한 그 곡만)", "팝·록 · 604곡 중 1곡 보기" in pd["cls"] and pd["n"] == 1 and pd["ids"] == [marked["id"]] and marked["sum"] == "연습 중 1 · 완곡 0", {"pd": pd, "marked": marked})
        pg.evaluate("document.querySelector('#archStatChips .chip[data-st=\"done\"]').click()")
        pg.wait_for_timeout(350)
        pe = pg.evaluate(stats_js)
        check("팝·록 탭 상태 '완곡' → 604곡 중 0곡 (빈 안내)", "604곡 중 0곡 보기" in pe["cls"] and pe["n"] == 0 and pe["empty"], pe)
        pg.evaluate("document.querySelector('#archStatChips .chip[data-st=\"all\"]').click()")
        pg.wait_for_timeout(350)
        pback = pg.evaluate(stats_js)
        check("팝·록 탭 상태 '전체' 복귀 → 604곡 · 50행", "604곡 중 604곡 보기" in pback["cls"] and pback["n"] == 50, pback)
        # 표시 해제(연습 기록 카운트 원상 복구)
        pg.evaluate("document.querySelector('#pageList .row .chip.st[data-st=\"doing\"]').click()")
        pg.wait_for_timeout(350)
        cleared = pg.evaluate("() => ({sum: document.getElementById('statSum').textContent, ls: Object.keys(localStorage).filter(k => k.startsWith('pst_') || k.startsWith('ch_')).length})")
        check("팝·록 탭 연습 상태 해제 → 연습 중 0 · 로컬 저장 0", cleared["sum"] == "연습 중 0 · 완곡 0" and cleared["ls"] == 0, cleared)

        # 팝·록 탭 604곡 전수 (더 보기로 끝까지) — 한 곡도 빠짐·중복 없이 규칙과 일치
        for _ in range(16):
            if pg.evaluate("document.getElementById('moreBtn').hidden"):
                break
            pg.evaluate("document.getElementById('moreBtn').click()")
        allpop = pg.evaluate("""() => {
          const rows = Array.from(document.querySelectorAll('#pageList .row')); const ids = new Set(); let abc = 0, ch = 0; const bad = []; const hangul = /[가-힣]/;
          for (const r of rows) {
            const id = r.getAttribute('data-id'), cr = r.getAttribute('data-ch'), t = r.querySelector('.stitle').textContent.trim();
            ids.add(id);
            if (cr) { ch++; if (cr === 'incheondrum' || cr === 'rladudaks' || hangul.test(t)) bad.push(t); }
            else { abc++; if (r.getAttribute('data-g') !== '팝·록') bad.push(r.getAttribute('data-g') + ':' + t); }
          }
          return { n: rows.length, uniq: ids.size, abc: abc, ch: ch, bad: bad.slice(0, 5), cls: document.getElementById('allCount').textContent, moreHid: document.getElementById('moreBtn').hidden };
        }""")
        check("팝·록 탭 604곡 전수 — 604행 · 중복 0 · ABC 157(genre 팝·록) + 4채널 447(한글 없는 영문 곡명)", allpop["n"] == 604 and allpop["uniq"] == 604 and allpop["abc"] == 157 and allpop["ch"] == 447 and allpop["bad"] == [] and allpop["moreHid"] and "604곡 중 604곡 보기" in allpop["cls"], allpop)

        # 전체 탭으로 복귀 — 채널 칩·곡 수 요약이 전체 기준 라벨로 되돌아온다 (가요 3,026 + 팝·록 604 = 3,630)
        pg.evaluate("document.querySelector('#segCatAll').click()")
        pg.wait_for_timeout(450)
        back = pg.evaluate(TAB_JS)
        check("전체 채널 탭 복귀 → 6,291곡 · 채널 칩 8개 라벨 원복 (가요 3,026 + 팝·록 604 = 3,630)", "전체 채널 · 6,291곡 중 6,291곡 보기" in back["cls"] and back["chips"] == ["전체", "ABC채널(643곡)", "부기드럼채널(616곡)", "앳더드럼채널(876곡)", "세영드럼채널(466곡)", "알려드럼채널(1029곡)", "인천쉬운드럼(1914곡)", "CCM·드럼을부탁해(747곡)"] and back["sums"] == ["ABC채널 643곡", "부기드럼 616곡", "앳더드럼 876곡", "세영드럼 466곡", "알려드럼 1029곡", "인천쉬운드럼 1914곡", "드럼을부탁해 747곡"] and back["n"] == 50 and not back["cols"] and not back["sumHid"], back)
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"all\"]').click()")
        pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"alyeodrum\"]').click()")
        pg.wait_for_timeout(350)
        aly = pg.evaluate("() => ({cls: document.getElementById('allCount').textContent, head: (()=>{const h=Array.from(document.querySelectorAll('#chChannelHeads .chheadblock')).filter(x=>!x.hidden)[0]; return h?h.innerText.replace(/\\n/g,' | '):'';})(), ov: document.documentElement.scrollWidth - document.documentElement.clientWidth})")
        check("알려드럼채널 1,029곡 · 채널 안내(@DRUM-KOREA)", "1,029곡 중 1,029곡 보기" in aly["cls"] and "알려드럼채널" in aly["head"] and "@DRUM-KOREA" in aly["head"] and "구독자 28.5만" in aly["head"] and aly["ov"] <= 0, aly)
        pg.evaluate("document.querySelector('#segCatAll').click()")
        pg.wait_for_timeout(350)
        pg.evaluate("document.querySelector('#chChips .chip[data-ch=\"all\"]').click()")
        pg.wait_for_timeout(300)
        coach = pg.inner_text("#coachCard")
        check("하단 안내 카드 🎥 하이브리드 영상 코칭 (준비 중 · 상담 가능)", all(k in coach for k in ("🎥 하이브리드 영상 코칭", "준비 중 · 상담 가능", "영상 제출", "정면·측면 30~60초 연습 영상", "AI 1차 분석", "어깨·팔꿈치·손목 높이", "허리 자세", "좌우 스트로크 대칭", "템포 흔들림", "JDrum 선생님 1분 핵심 피드백", "이용 형태", "건별 / 월정액", "JDrum 연습실")) and "다나존스" not in coach and "존스뮤직" not in coach and not re.search(r"\d{2,}[-\s]\d{2,}[-\s]\d{2,}", coach), coach.replace("\n", " | ")[:160])
        pg.evaluate("document.getElementById('coachCard').scrollIntoView({block:'center'})")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_coach.png"), full_page=False)

        # 3-3) 회색 PDF 버튼 → 요청 문구 즉시 복사 + 하단 시트 (미채보 곡 8pxr-qce13U 바람아 멈추어다오)
        search_all("바람아 멈추어다오")
        REQ_EXP = "JDrum 드럼악보 PDF 채보 요청: 바람아 멈추어다오 — 이지연 (https://youtu.be/8pxr-qce13U)"
        pg.evaluate("document.querySelector('#pageList .row[data-id=\"8pxr-qce13U\"] .chip.pdf.req').click()")
        pg.wait_for_timeout(600)
        sheet = pg.evaluate("""() => ({open: !document.getElementById('pdfSheet').hidden, scrim: !document.getElementById('pdfScrim').hidden, title: document.getElementById('pdfSheetTitle').textContent, msg: document.getElementById('pdfSheetMsg').textContent, stat: document.getElementById('pdfSheetStat').textContent, yt: document.getElementById('pdfYt').getAttribute('href'), tgt: document.getElementById('pdfYt').getAttribute('target'), rel: document.getElementById('pdfYt').getAttribute('rel'), copyBtn: document.getElementById('pdfCopy').textContent.trim(), closeBtn: document.getElementById('pdfClose').textContent.trim()})""")
        check("PDF 요청 시트 열림 · 문구 정확", sheet["open"] and sheet["scrim"] and sheet["title"] == "바람아 멈추어다오" and sheet["msg"] == REQ_EXP, sheet)
        check("PDF 요청 시트 직링크 https://youtu.be/8pxr-qce13U", sheet["yt"] == "https://youtu.be/8pxr-qce13U" and sheet["tgt"] == "_blank" and sheet["rel"] == "noopener", sheet)
        check("PDF 요청 시트 버튼(복사하기 · 닫기)과 상태 '복사됨'", sheet["copyBtn"] == "복사하기" and sheet["closeBtn"] == "닫기" and sheet["stat"] == "복사됨", sheet)
        clip1 = pg.evaluate("navigator.clipboard.readText().catch(e => 'ERR:' + e)")
        check("클릭 즉시 클립보드에 요청 문구 복사", clip1 == REQ_EXP, clip1)
        pg.evaluate("document.getElementById('pdfSheet').scrollIntoView({block:'end'})")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_sheet.png"), full_page=False)
        # 복사하기 버튼으로 다시 복사
        pg.evaluate("navigator.clipboard.writeText('other-text')")
        pg.evaluate("document.getElementById('pdfCopy').click()")
        pg.wait_for_timeout(400)
        clip2 = pg.evaluate("navigator.clipboard.readText().catch(e => 'ERR:' + e)")
        stat2 = pg.inner_text("#pdfSheetStat")
        check("복사하기 버튼 재복사", clip2 == REQ_EXP and stat2 == "복사됨", {"clip": clip2, "stat": stat2})
        pg.evaluate("document.getElementById('pdfClose').click()")
        pg.wait_for_timeout(200)
        closed = pg.evaluate("() => ({sheet: document.getElementById('pdfSheet').hidden, scrim: document.getElementById('pdfScrim').hidden})")
        check("PDF 요청 시트 닫기", closed["sheet"] and closed["scrim"], closed)
        # Esc로도 닫히는지
        pg.evaluate("document.querySelector('#pageList .row .chip.pdf.req').click()")
        pg.wait_for_timeout(300)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        check("PDF 요청 시트 Esc 닫기", pg.evaluate("document.getElementById('pdfSheet').hidden") is True)

        # 3-3b) 원클릭 자동 채보 요청 (Supabase 대기열 score_requests) — RPC를 가로채 검증
        SUBMIT_MSG_Q = "✅ 채보 대기열에 접수됐어요! (자동으로 순서대로 채보해요)"
        SUBMIT_MSG_DUP = "이미 대기열에 올라와 있어요"
        SUBMIT_MSG_ERR = "지금은 자동 접수가 안 돼요 — 복사하기를 눌러 요청 문구를 채팅·메모에 붙여 넣어 주세요."
        SB_URL_EXP = "https://nsmyphrgrxmpgsedvwvm.supabase.co/rest/v1/rpc/jd_submit_score_request"
        SB_KEY_EXP = "sb_publishable_nQ0_4riY6ubIsRP_dW-IUA_yYajSK0M"
        pg.evaluate("document.querySelector('#pageList .row[data-id=\"8pxr-qce13U\"] .chip.pdf.req').click()")
        pg.wait_for_timeout(500)
        sub_ui = pg.evaluate("""() => { const b=document.getElementById('pdfSubmit'); const r=b.getBoundingClientRect(); return {txt:b.textContent.trim(), cls:b.className, hidden:b.hidden, dis:b.disabled, w:Math.round(r.width), h:Math.round(r.height), inSheet:!!b.closest('#pdfSheet'), copyCls:document.getElementById('pdfCopy').className, copyTxt:document.getElementById('pdfCopy').textContent.trim(), closeTxt:document.getElementById('pdfClose').textContent.trim()}; }""")
        check("PDF 시트 ⚡ 자동 채보 요청하기 주요 버튼 · 복사하기는 보조 버튼", sub_ui["txt"] == "⚡ 자동 채보 요청하기" and "primary" in sub_ui["cls"] and "sheetprompt" in sub_ui["cls"] and not sub_ui["hidden"] and not sub_ui["dis"] and sub_ui["inSheet"] and sub_ui["h"] >= 44 and sub_ui["w"] >= 280 and sub_ui["copyTxt"] == "복사하기" and "primary" not in sub_ui["copyCls"] and sub_ui["closeTxt"] == "닫기", sub_ui)
        sub_calls = []
        sub_state = {"mode": "queued"}
        CORS_OK = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "POST, OPTIONS"}
        def _sub_handler(route):
            req = route.request
            if req.method == "OPTIONS":
                route.fulfill(status=204, headers=CORS_OK)
                return
            try:
                body = json.loads(req.post_data or "{}")
            except Exception:
                body = {}
            sub_calls.append({"url": req.url, "method": req.method, "headers": req.headers, "body": body})
            if sub_state["mode"] == "queued":
                route.fulfill(status=200, headers=CORS_OK, content_type="application/json", body=json.dumps({"ok": True, "status": "queued", "request_id": "00000000-0000-0000-0000-000000000000"}))
            elif sub_state["mode"] == "dup":
                route.fulfill(status=200, headers=CORS_OK, content_type="application/json", body=json.dumps({"ok": True, "status": "already_queued", "request_id": "00000000-0000-0000-0000-000000000000"}))
            elif sub_state["mode"] == "http500":
                route.fulfill(status=500, headers=CORS_OK, content_type="application/json", body='{"message":"boom"}')
            else:
                route.abort()
        pg.route("**/rest/v1/rpc/jd_submit_score_request", _sub_handler)
        # (1) 신규 접수 → 성공 문구 · 버튼 다시 활성화
        pg.evaluate("document.getElementById('pdfSubmit').click()")
        pg.wait_for_timeout(600)
        sub1 = pg.evaluate("() => ({stat: document.getElementById('pdfSheetStat').textContent, dis: document.getElementById('pdfSubmit').disabled, busy: document.getElementById('pdfSubmit').getAttribute('aria-busy')})")
        check("⚡ 자동 채보 요청하기 → 대기열 접수 성공 문구", sub1["stat"] == SUBMIT_MSG_Q and sub1["dis"] is False and sub1["busy"] is None, sub1)
        c0 = sub_calls[0] if sub_calls else {}
        check("자동 접수 RPC 호출 — POST 주소·공개 키·요청 본문", len(sub_calls) == 1 and c0.get("method") == "POST" and c0.get("url") == SB_URL_EXP and c0.get("headers", {}).get("apikey") == SB_KEY_EXP and c0.get("headers", {}).get("authorization") == "Bearer " + SB_KEY_EXP and c0.get("body") == {"p_video_id": "8pxr-qce13U", "p_title": "바람아 멈추어다오", "p_channel": "이지연", "p_note": ""}, c0)
        # (2) 이미 대기 중 → 중복 안내
        sub_state["mode"] = "dup"
        pg.evaluate("document.getElementById('pdfSubmit').click()")
        pg.wait_for_timeout(500)
        check("이미 대기 중인 곡 → '이미 대기열에 올라와 있어요'", pg.inner_text("#pdfSheetStat") == SUBMIT_MSG_DUP and len(sub_calls) == 2, pg.inner_text("#pdfSheetStat"))
        # (3) 서버 오류(HTTP 500) → 복사 폴백 안내 + 클립보드에 요청 문구
        pg.evaluate("navigator.clipboard.writeText('other-text')")
        sub_state["mode"] = "http500"
        pg.evaluate("document.getElementById('pdfSubmit').click()")
        pg.wait_for_timeout(600)
        sub3 = pg.evaluate("() => ({stat: document.getElementById('pdfSheetStat').textContent, dis: document.getElementById('pdfSubmit').disabled})")
        clip3 = pg.evaluate("navigator.clipboard.readText().catch(e => 'ERR:' + e)")
        check("자동 접수 서버 오류 → 복사하기 폴백 안내 · 클립보드 복사", sub3["stat"] == SUBMIT_MSG_ERR and sub3["dis"] is False and clip3 == REQ_EXP, {"sub3": sub3, "clip": clip3})
        # (4) 네트워크 끊김(route.abort) → 같은 폴백 안내
        sub_state["mode"] = "abort"
        pg.evaluate("document.getElementById('pdfSubmit').click()")
        pg.wait_for_timeout(700)
        sub4 = pg.evaluate("() => ({stat: document.getElementById('pdfSheetStat').textContent, dis: document.getElementById('pdfSubmit').disabled})")
        check("자동 접수 네트워크 오류 → 복사하기 폴백 안내", sub4["stat"] == SUBMIT_MSG_ERR and sub4["dis"] is False, sub4)
        pg.unroute("**/rest/v1/rpc/jd_submit_score_request")
        pg.evaluate("document.getElementById('pdfClose').click()")
        pg.wait_for_timeout(200)

        pg.fill("#qAll", "")
        pg.wait_for_timeout(300)

        # 4) 오늘의 아카이브 카드 / 내 유튜브
        pg.evaluate("document.querySelector('.area[data-area=\"practice\"]').click()")
        pg.wait_for_timeout(200)
        pg.evaluate("document.querySelector('.tab[data-tab=\"tab2\"]').click()")
        pg.wait_for_timeout(300)
        cards = pg.evaluate("""() => { const cs=Array.from(document.querySelectorAll('#arcList .song')); const bad=cs.filter(c=>{const a=c.querySelector('a.stitle');return !a||!/^https:\\/\\/youtu\\.be\\/[A-Za-z0-9_-]{11}$/.test(a.getAttribute('href'))||a.target!=='_blank';}); const scored=cs.filter(c=>{const id=c.getAttribute('data-id'); return !!(window.JDRUM_SCORES && window.JDRUM_SCORES[id]);}).length; const locked=cs.filter(c=>{const id=c.getAttribute('data-id'); return !!(window.JDRUM_LOCKED && window.JDRUM_LOCKED[id]);}).length; return {n:cs.length,bad:bad.length,scored:scored,locked:locked, pdfOn:cs.filter(c=>c.querySelectorAll('.chip.pdf.on.smp').length===1).length, pdfLock:cs.filter(c=>c.querySelectorAll('.chip.pdf.lock').length===1).length, pdfReq:cs.filter(c=>c.querySelectorAll('.chip.pdf.req').length===1).length, perCard:cs.filter(c=>c.querySelectorAll('.chip.pdf').length!==1).length}; }""")
        check("오늘의 아카이브 카드 전부 직링크 · 카드마다 악보 버튼 1개(전용/요청 · 무료 맛보기 0)", cards["n"] >= 50 and cards["bad"] == 0 and cards["perCard"] == 0 and cards["scored"] == 0 and cards["pdfOn"] == 0 and cards["locked"] > 0 and cards["pdfLock"] == cards["locked"] and cards["pdfOn"] + cards["pdfLock"] + cards["pdfReq"] == cards["n"] and cards["pdfReq"] >= 1, cards)
        pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_today.png"), full_page=False)
        # 오늘의 아카이브 검색: 띄어쓰기 무시
        arc_t = pg.evaluate("() => { const c=document.querySelector('#arcList .song:not([hidden])'); return c ? {id:c.getAttribute('data-id'), title:c.getAttribute('data-title')} : null; }")
        arc_q = re.sub(r"\s+", "", " ".join(arc_t["title"].split()[:2]))
        pg.fill("#qArc", arc_q)
        pg.wait_for_timeout(300)
        arc_hits = pg.evaluate("() => Array.from(document.querySelectorAll('#arcList .song')).filter(c=>!c.hidden).map(c=>c.getAttribute('data-id'))")
        check("오늘의 아카이브 띄어쓰기 무시 검색", arc_t["id"] in arc_hits, {"q": arc_q, "n": len(arc_hits), "id": arc_t["id"]})
        pg.fill("#qArc", "")
        pg.wait_for_timeout(250)
        # 오늘의 아카이브 회색 PDF 버튼 → 요청 시트
        a_req = pg.evaluate("() => { const b=document.querySelector('#arcList .chip.pdf.req'); b.click(); return {vid:b.getAttribute('data-vid'), t:b.getAttribute('data-t'), a:b.getAttribute('data-a')}; }")
        pg.wait_for_timeout(500)
        a_sheet = pg.evaluate("() => ({open: !document.getElementById('pdfSheet').hidden, msg: document.getElementById('pdfSheetMsg').textContent, yt: document.getElementById('pdfYt').getAttribute('href')})")
        a_exp = f"JDrum 드럼악보 PDF 채보 요청: {a_req['t']} — {a_req['a']} (https://youtu.be/{a_req['vid']})"
        check("오늘의 아카이브 회색 PDF 버튼 → 요청 시트", a_sheet["open"] and a_sheet["msg"] == a_exp and a_sheet["yt"] == "https://youtu.be/" + a_req["vid"], a_sheet)
        pg.evaluate("document.getElementById('pdfClose').click()")
        pg.wait_for_timeout(200)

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
        mf_ic = pg.evaluate("fetch('manifest.json').then(r=>r.json()).then(j=>j.icons.map(i=>i.sizes+' '+i.purpose))")
        check("manifest 아이콘 192·512 any + maskable 512", mf_ic == ["192x192 any", "512x512 any", "512x512 maskable"], mf_ic)
        pr = pg.evaluate("fetch('privacy.html').then(r=>r.status).catch(e=>'err:'+e)")
        check("개인정보처리방침 privacy.html 200", pr == 200, pr)
        ftl = pg.evaluate("() => { const a=document.querySelector('footer.foot a.footlink'); return a ? [a.textContent.trim(), a.getAttribute('href')] : null }")
        check("앱 푸터 개인정보처리방침 링크", ftl == ["개인정보처리방침", "privacy.html"], ftl)

        # 9) 콘솔 에러
        check("콘솔 에러 0", len(errors) == 0, errors[:5])

        # 10) 320×568 / 390×844 레이아웃: 가로 넘침 0 · 행 버튼(연습 중·완곡·PDF) 잘림·겹침·화면 이탈 0
        LAYOUT_JS = """() => {
          const root = document.documentElement;
          const ov = root.scrollWidth - root.clientWidth;
          const vw = root.clientWidth;
          const rows = Array.from(document.querySelectorAll('#pageList .row')).slice(0, 12);
          const chips = rows.flatMap(r => Array.from(r.querySelectorAll('.chip')));
          let clipped = 0, small = 0, overlap = 0, offscreen = 0;
          for (const c of chips) {
            const r = c.getBoundingClientRect();
            if (c.scrollWidth > c.clientWidth + 1) clipped++;
            if (r.height < 43.5) small++;
            if (r.left < -0.5 || r.right > vw + 0.5) offscreen++;
          }
          for (const row of rows) {
            const cs = Array.from(row.querySelectorAll('.chip')).map(c => c.getBoundingClientRect());
            for (let i = 0; i < cs.length; i++) for (let j = i + 1; j < cs.length; j++) {
              const a = cs[i], b = cs[j];
              if (a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5) overlap++;
            }
          }
          const titles = rows.map(r => r.querySelector('.stitle'));
          const titleTiny = titles.filter(t => { const r = t.getBoundingClientRect(); return r.width < 60; }).length;
          return {ov, vw, rows: rows.length, chips: chips.length, clipped, small, overlap, offscreen, titleTiny};
        }"""
        CARD_JS = """() => {
          const root = document.documentElement;
          const vw = root.clientWidth;
          const cards = Array.from(document.querySelectorAll('#arcList .song:not([hidden])'));
          const chips = cards.flatMap(c => Array.from(c.querySelectorAll('.chip')));
          let clipped = 0, overlap = 0, offscreen = 0;
          for (const c of chips) {
            const r = c.getBoundingClientRect();
            if (c.scrollWidth > c.clientWidth + 1) clipped++;
            if (r.left < -0.5 || r.right > vw + 0.5) offscreen++;
          }
          for (const card of cards) {
            const cs = Array.from(card.querySelectorAll('.chip')).map(c => c.getBoundingClientRect());
            for (let i = 0; i < cs.length; i++) for (let j = i + 1; j < cs.length; j++) {
              const a = cs[i], b = cs[j];
              if (a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5) overlap++;
            }
          }
          return {n: cards.length, chips: chips.length, clipped, overlap, offscreen};
        }"""
        for w, h in ((320, 568), (390, 844), (430, 932)):
            pg.set_viewport_size({"width": w, "height": h})
            for area, tab in [("practice", "tabPad"), ("archive", None)]:
                pg.evaluate(f"document.querySelector('.area[data-area=\"{area}\"]').click()")
                pg.wait_for_timeout(200)
                if tab:
                    pg.evaluate(f"document.querySelector('.tab[data-tab=\"{tab}\"]').click()")
                pg.wait_for_timeout(250)
                ov = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                check(f"{w}px {area} 가로 넘침 0", ov <= 0, ov)
            # 2027-01-01: 무료 맛보기 오리지널 카드 3장 — 카드 잘림 0 · 화면 이탈 0
            org_lay = pg.evaluate("""() => { const cs = Array.from(document.querySelectorAll('#origSamples .origcard')); const vw = document.documentElement.clientWidth; return { n: cs.length, cut: cs.filter(c => c.scrollWidth > c.clientWidth + 1).length, off: cs.filter(c => { const r = c.getBoundingClientRect(); return r.left < -0.5 || r.right > vw + 0.5; }).length }; }""")
            check(f"{w}px 오리지널 맛보기 카드 3장 잘림 0 · 이탈 0", org_lay["n"] == 3 and org_lay["cut"] == 0 and org_lay["off"] == 0, org_lay)
            # 2027-01-01: 큰 분류 탭 가로 스크롤 — 320/390/430px에서 탭 찌그러짐·잘림 0 · 페이지 가로 넘침 0 · 선택 탭 보임
            segm = pg.evaluate("""() => {
              const s = document.querySelector('.segarc'); const cs = getComputedStyle(s); const bs = Array.from(s.querySelectorAll('.segbtn'));
              return { n: bs.length, ovx: cs.overflowX, disp: cs.display, wrap: cs.flexWrap, sw: s.scrollWidth, cw: s.clientWidth,
                       minW: Math.min(...bs.map(b => Math.round(b.getBoundingClientRect().width))), cut: bs.filter(b => b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 1).length,
                       docOv: document.documentElement.scrollWidth - document.documentElement.clientWidth };
            }""")
            check(f"{w}px 큰 분류 탭 가로 스크롤 (6탭 · overflow-x auto · nowrap · 탭 잘림 0 · 페이지 넘침 0)", segm["n"] == 6 and segm["disp"] == "flex" and segm["ovx"] == "auto" and segm["wrap"] == "nowrap" and segm["sw"] > segm["cw"] and segm["cut"] == 0 and segm["minW"] >= 56 and segm["docOv"] <= 0, segm)
            pg.evaluate("document.querySelector('#segCatPop').click()")
            pg.wait_for_timeout(600)
            popv = pg.evaluate("""() => { const s = document.querySelector('.segarc'); const b = s.querySelector('.segbtn[aria-selected="true"]'); const sr = s.getBoundingClientRect(), br = b.getBoundingClientRect(); return { cat: b.getAttribute('data-cat'), inView: br.left >= sr.left - 1 && br.right <= sr.right + 1, scrollLeft: Math.round(s.scrollLeft), cls: document.getElementById('allCount').textContent, docOv: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
            check(f"{w}px 팝·록 탭 전환 → 선택 탭이 가로 스크롤 안에 보임 · 604곡 · 넘침 0", popv["cat"] == "pop" and popv["inView"] and "팝·록 · 604곡 중 604곡 보기" in popv["cls"] and popv["docOv"] <= 0, popv)
            pg.evaluate("document.querySelector('#segCatAll').click()")
            pg.wait_for_timeout(500)
            lay = pg.evaluate(LAYOUT_JS)
            check(f"{w}px 목록 행 버튼(연습 중·완곡·PDF) 잘림 0·겹침 0·이탈 0", lay["rows"] >= 12 and lay["chips"] >= 36 and lay["clipped"] == 0 and lay["small"] == 0 and lay["overlap"] == 0 and lay["offscreen"] == 0, lay)
            pg.evaluate("document.querySelector('#pageList').scrollIntoView({block:'start'})")
            pg.wait_for_timeout(200)
            pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_{w}_rows.png"), full_page=False)
            # 오늘의 아카이브 카드 버튼 배치
            pg.evaluate("document.querySelector('.area[data-area=\"practice\"]').click()")
            pg.wait_for_timeout(150)
            pg.evaluate("document.querySelector('.tab[data-tab=\"tab2\"]').click()")
            pg.wait_for_timeout(250)
            cl = pg.evaluate(CARD_JS)
            check(f"{w}px 아카이브 카드 버튼 잘림 0·겹침 0·이탈 0", cl["n"] >= 10 and cl["chips"] >= 30 and cl["clipped"] == 0 and cl["overlap"] == 0 and cl["offscreen"] == 0, cl)
            pg.evaluate("document.querySelector('#arcList').scrollIntoView({block:'start'})")
            pg.wait_for_timeout(200)
            pg.screenshot(path=str(HERE / f"{SHOT_PREFIX}_{w}_cards.png"), full_page=False)
            pg.set_viewport_size({"width": 390, "height": 844})
            pg.evaluate("document.querySelector('.area[data-area=\"archive\"]').click()")
            pg.wait_for_timeout(200)
        check("레이아웃 검증 후에도 콘솔 에러 0", len(errors) == 0, errors[:5])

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
