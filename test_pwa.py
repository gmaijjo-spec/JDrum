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
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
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
        # 🔒 공개 정책: 맛보기 3곡만 무료 공개 + 나머지 77곡은 레슨·회원 전용(이미지 경로 없음)
        pol = pg.evaluate("() => ({sc: Object.keys(window.JDRUM_SCORES||{}).sort(), lk: Object.keys(window.JDRUM_LOCKED||{}).length, chLock: Object.keys(window.JDRUM_LOCKED||{}).filter(k=>window.JDRUM_LOCKED[k].src||window.JDRUM_LOCKED[k].prefix).length})")
        check("JDRUM_SCORES = 맛보기 3곡만 · JDRUM_LOCKED 77곡(이미지 경로 0)", pol["sc"] == ["IELlGX859No", "S9soXN5u-Dk", "dLhU9HIj67w"] and pol["lk"] == 77 and pol["chLock"] == 0, pol)
        html_src = pg.evaluate("fetch('./index.html').then(r=>r.text())")
        check("index.html에 '존스뮤직' 0회 (드럼 브랜드 분리)", "존스뮤직" not in html_src)
        leaked = [k for k in pg.evaluate("Object.keys(window.JDRUM_LOCKED||{})") if ("scores/" + k) in html_src]
        src_ids = sorted(set(re.findall(r"scores/([A-Za-z0-9_-]{11})", html_src)))
        check("index.html 소스에 맛보기 3곡 경로만 · 잠금 곡 webp 경로 0건", len(leaked) == 0 and src_ids == ["IELlGX859No", "S9soXN5u-Dk", "dLhU9HIj67w"], {"leaked": leaked[:5], "src_ids": src_ids})
        _base = URL if URL.endswith("/") else URL + "/"
        r_sample = pg.request.get(_base + "scores/dLhU9HIj67w.webp")
        r_locked = pg.request.get(_base + "scores/98AsWOh-Nug.webp")
        files = {"sample": r_sample.status, "locked": r_locked.status}
        check("scores/ 맛보기 파일 200 · 잠금 곡 파일 404", files["sample"] == 200 and files["locked"] == 404, files)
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
        check("1단계 세그먼트 5개 (6,291 / 3,630 / 1,914 / 747)", len(segs) == 5 and "6,291곡" in segs[0] and "3,630곡" in segs[1] and "1,914곡" in segs[2] and "747곡" in segs[3] and "내 유튜브" in segs[4], segs)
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
        mg = pg.evaluate("""() => { const g=document.getElementById('memberGate'); return {open: !g.hidden, title: document.getElementById('mgTitle').textContent, meta: document.getElementById('mgMeta').textContent, imgs: g.querySelectorAll('img').length, txt: g.innerText, links: Array.from(g.querySelectorAll('a')).map(a=>a.getAttribute('href')), svHidden: document.getElementById('scoreViewer').hidden}; }""")
        check("추천 채보 카드 → 레슨·회원 전용 안내 모달(악보 이미지 0)", mg["open"] and mg["svHidden"] and mg["imgs"] == 0 and mg["title"].startswith("Long Train Runnin'") and "A4 5쪽" in mg["meta"], mg)
        check("안내 문구 · 레슨회원/악보회원 두 그룹 · 문의 링크", all(k in mg["txt"] for k in ("전체 PAS 표준 채보 악보(80곡·338쪽)", "JDrum 연습실 레슨·수강 회원 전용", "레슨회원", "무료 사용", "악보회원", "계좌이체", "가입·입금 계좌 안내: JDrum 연습실 문의", "JDrum 연습실 안내", "오리지널 연습 교재·레슨 문의")) and "존스뮤직" not in mg["txt"] and len(mg["links"]) >= 1 and all(u == "https://www.spacecloud.kr/space/83678" for u in mg["links"]), mg["links"])
        check("회원 안내 모달에 🎥 하이브리드 영상 코칭 안내", all(k in mg["txt"] for k in ("🎥 하이브리드 영상 코칭 (준비 중 · 상담 가능)", "정면·측면 30~60초 연습 영상", "어깨·팔꿈치·손목 높이", "허리 자세", "좌우 스트로크 대칭", "템포 흔들림", "JDrum 선생님 1분 핵심 피드백", "건별 / 월정액", "JDrum 연습실 문의")) and "다나존스" not in mg["txt"] and not re.search(r"\d{2,}[-\s]\d{2,}[-\s]\d{2,}", mg["txt"]), mg["txt"][-200:])
        check("계좌번호 노출 0 (안내 문구만)", not re.search(r"\d{2,}[-\s]\d{2,}[-\s]\d{2,}", mg["txt"]), mg["txt"][:60])
        pg.screenshot(path=str(HERE / "verify_locked.png"), full_page=False)
        pg.evaluate("document.getElementById('mgClose').click()")
        pg.wait_for_timeout(200)
        check("회원 안내 모달 닫기", pg.evaluate("document.getElementById('memberGate').hidden") is True)

        # 무료 맛보기 3곡 행 — '무료 맛보기' 배지 → 악보 전체 이미지 뷰어 (Ob-La-Di, Ob-La-Da · 4쪽)
        pg.fill("#qAll", "Ob-La-Di")
        pg.wait_for_timeout(300)
        ob = pg.evaluate("() => { const r=document.querySelector('#pageList .row[data-id=\"dLhU9HIj67w\"] .chip.pdf'); return {txt: r ? r.textContent.replace(/\\s+/g,' ').trim() : '', cls: r ? r.className : '', scoreOpen: r ? r.getAttribute('data-score-open') : ''}; }")
        check("맛보기 곡 행 배지 '무료 맛보기'", ob["txt"] == "무료 맛보기" and "on smp" in ob["cls"] and ob["scoreOpen"] == "dLhU9HIj67w", ob)
        pg.evaluate("document.querySelector('#pageList .row[data-id=\"dLhU9HIj67w\"] .chip.pdf').click()")
        pg.wait_for_timeout(500)
        sv2 = pg.evaluate("""() => { const sv=document.getElementById('scoreViewer'); const img=sv.querySelector('img'); return {open: !sv.hidden, imgs: sv.querySelectorAll('img').length, src: img?img.getAttribute('src'):'', page: document.getElementById('svPage').textContent}; }""")
        check("무료 맛보기 악보 뷰어 열림 (Ob-La-Di · 4쪽)", sv2["open"] and sv2["src"] == "scores/dLhU9HIj67w.webp" and sv2["imgs"] == 4 and sv2["page"] == "1 / 4", sv2)
        pg.evaluate("document.getElementById('svClose').click()")
        pg.fill("#qAll", "")
        pg.wait_for_timeout(200)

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
        svm = pg.evaluate("""() => { const sv=document.getElementById('scoreViewer'); const g=document.getElementById('memberGate'); return {open: !g.hidden, svOpen: !sv.hidden, svImgs: sv.querySelectorAll('img').length, mgImgs: g.querySelectorAll('img').length, title: document.getElementById('mgTitle').textContent, meta: document.getElementById('mgMeta').textContent}; }""")
        check("멈추지 말아요 🔒 레슨·회원 전용 안내 모달 (악보 이미지 0 · A4 3쪽)", svm["open"] and not svm["svOpen"] and svm["svImgs"] == 0 and svm["mgImgs"] == 0 and svm["title"] == "멈추지 말아요" and "A4 3쪽" in svm["meta"], svm)
        pg.evaluate("document.getElementById('mgClose').click()")
        pg.wait_for_timeout(200)

        # 3-2c) 검수 완료 Ra_uCzyNRfE(CCM·찬양 · 드럼을부탁해) 🔒 레슨·회원 전용 (인기 채널 행 · 동적 잠금 배지)
        r_ccm = search_all("빛으로비추시네")
        r_ccm_hit = [x for x in r_ccm if x["id"] == "ch_Ra_uCzyNRfE"]
        check("검색 '빛으로비추시네' → ch_Ra_uCzyNRfE 1건 · 🔒 레슨·회원 전용 배지", len(r_ccm_hit) == 1 and r_ccm_hit[0]["lock"] and not r_ccm_hit[0]["on"] and re.sub(r"\s+", "", r_ccm_hit[0]["pdf"]) == "🔒레슨·회원전용" and "만나워십" in r_ccm_hit[0]["title"] and all(x["lock"] for x in r_ccm if x["id"] == "ch_Ra_uCzyNRfE"), r_ccm)
        check("같은 검색에 알려드럼 신규 2편도 함께 (총 3건)", len(r_ccm) == 3 and {x["id"] for x in r_ccm} == {"ch_Ra_uCzyNRfE", "ch_9Wejt_qEvzc", "ch_wsVrlHCbUUM"}, r_ccm)
        pg.evaluate("document.querySelector('#pageList .row[data-id=\"ch_Ra_uCzyNRfE\"] .chip.pdf.lock').click()")
        pg.wait_for_timeout(500)
        svc = pg.evaluate("""() => { const sv=document.getElementById('scoreViewer'); const g=document.getElementById('memberGate'); return {open: !g.hidden, svOpen: !sv.hidden, svImgs: sv.querySelectorAll('img').length, title: document.getElementById('mgTitle').textContent, meta: document.getElementById('mgMeta').textContent}; }""")
        check("빛으로 비추시네 🔒 레슨·회원 전용 안내 모달 (A4 7쪽 · 이미지 0)", svc["open"] and not svc["svOpen"] and svc["svImgs"] == 0 and svc["title"] == "빛으로 비추시네" and "A4 7쪽" in svc["meta"], svc)
        pg.evaluate("document.getElementById('mgClose').click()")
        pg.wait_for_timeout(200)

        # 3-2d) 검수 완료 50MSofrFuaA(세영드럼 · Endless) 🔒 레슨·회원 전용
        r_se = search_all("Endless")
        r_se_hit = [x for x in r_se if x["id"] == "ch_50MSofrFuaA"]
        check("검색 'Endless' → ch_50MSofrFuaA 1건 · 🔒 레슨·회원 전용 배지", len(r_se_hit) == 1 and r_se_hit[0]["lock"] and not r_se_hit[0]["on"] and re.sub(r"\s+", "", r_se_hit[0]["pdf"]) == "🔒레슨·회원전용" and "플라워" in r_se_hit[0]["title"], r_se)
        pg.evaluate("document.querySelector('#pageList .row[data-id=\"ch_50MSofrFuaA\"] .chip.pdf.lock').click()")
        pg.wait_for_timeout(500)
        sve = pg.evaluate("""() => { const sv=document.getElementById('scoreViewer'); const g=document.getElementById('memberGate'); return {open: !g.hidden, svOpen: !sv.hidden, svImgs: sv.querySelectorAll('img').length, title: document.getElementById('mgTitle').textContent, meta: document.getElementById('mgMeta').textContent}; }""")
        check("Endless 🔒 레슨·회원 전용 안내 모달 (A4 4쪽 · 이미지 0)", sve["open"] and not sve["svOpen"] and sve["svImgs"] == 0 and sve["title"] == "Endless" and "A4 4쪽" in sve["meta"], sve)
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
        pg.evaluate("document.querySelector('#segCatCover').click()")
        pg.wait_for_timeout(400)
        cov = pg.evaluate("() => ({cls: document.getElementById('allCount').textContent, chips: Array.from(document.querySelectorAll('#chChips .chip')).filter(b=>!b.hidden).map(b=>b.textContent.trim()), sums: Array.from(document.querySelectorAll('#chSummary .chsumitem')).filter(b=>!b.hidden).map(b=>b.getAttribute('data-chsum'))})")
        check("가요·팝·밴드 3,630곡 (알려드럼 포함 · 인천쉬운드럼·CCM 칩 숨김)", "3,630곡 중 3,630곡 보기" in cov["cls"] and cov["chips"] == ["전체", "ABC채널(643곡)", "부기드럼채널(616곡)", "앳더드럼채널(876곡)", "세영드럼채널(466곡)", "알려드럼채널(1029곡)"] and cov["sums"] == ["abcdrum", "boogie", "atthedrum", "seyougdrum", "alyeodrum"], cov)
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
        pg.fill("#qAll", "")
        pg.wait_for_timeout(300)

        # 4) 오늘의 아카이브 카드 / 내 유튜브
        pg.evaluate("document.querySelector('.area[data-area=\"practice\"]').click()")
        pg.wait_for_timeout(200)
        pg.evaluate("document.querySelector('.tab[data-tab=\"tab2\"]').click()")
        pg.wait_for_timeout(300)
        cards = pg.evaluate("""() => { const cs=Array.from(document.querySelectorAll('#arcList .song')); const bad=cs.filter(c=>{const a=c.querySelector('a.stitle');return !a||!/^https:\\/\\/youtu\\.be\\/[A-Za-z0-9_-]{11}$/.test(a.getAttribute('href'))||a.target!=='_blank';}); const scored=cs.filter(c=>{const id=c.getAttribute('data-id'); return !!(window.JDRUM_SCORES && window.JDRUM_SCORES[id]);}).length; const locked=cs.filter(c=>{const id=c.getAttribute('data-id'); return !!(window.JDRUM_LOCKED && window.JDRUM_LOCKED[id]);}).length; return {n:cs.length,bad:bad.length,scored:scored,locked:locked, pdfOn:cs.filter(c=>c.querySelectorAll('.chip.pdf.on.smp').length===1).length, pdfLock:cs.filter(c=>c.querySelectorAll('.chip.pdf.lock').length===1).length, pdfReq:cs.filter(c=>c.querySelectorAll('.chip.pdf.req').length===1).length, perCard:cs.filter(c=>c.querySelectorAll('.chip.pdf').length!==1).length}; }""")
        check("오늘의 아카이브 카드 전부 직링크 · 카드마다 악보 버튼 1개(맛보기/전용/요청)", cards["n"] >= 50 and cards["bad"] == 0 and cards["perCard"] == 0 and cards["scored"] == 2 and cards["pdfOn"] == cards["scored"] and cards["pdfLock"] == cards["locked"] and cards["pdfOn"] + cards["pdfLock"] + cards["pdfReq"] == cards["n"] and cards["pdfReq"] >= 1, cards)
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
        for w, h in ((320, 568), (390, 844)):
            pg.set_viewport_size({"width": w, "height": h})
            for area, tab in [("practice", "tabPad"), ("archive", None)]:
                pg.evaluate(f"document.querySelector('.area[data-area=\"{area}\"]').click()")
                pg.wait_for_timeout(200)
                if tab:
                    pg.evaluate(f"document.querySelector('.tab[data-tab=\"{tab}\"]').click()")
                pg.wait_for_timeout(250)
                ov = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                check(f"{w}px {area} 가로 넘침 0", ov <= 0, ov)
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
