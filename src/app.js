/* ============================================================
   JDrum — 앱 스크립트 (JDrum 연습실 + JDrum 아카이브 · 독립 PWA)
   [JDrum 연습실]  패드 연습 12종 · 리듬 연습 10종 · 필인 연습 14종 · 드럼 튜너 · 오늘의 아카이브 · 연습 기록
   [JDrum 아카이브] 전체 채널 6,291곡(ABC 643 + 인기 채널 6곳 5,648) · 가요 3,026 · 팝·록 604 · 쉬운 드럼·트로트 1,914 · CCM·찬양 747 · 내 유튜브
   ⑥ 모든 곡·영상이 실제 <a href="https://youtu.be/{id}" target="_blank" rel="noopener"> — 한 번 누르면 유튜브로 바로 열린다
   ⑦ 풀스크린 악보 뷰어 모달(PDF ✓): scores/{id}.webp 페이지 이미지 · 100%/150% 확대 · 쪽 번호
   저장 키(localStorage): pst_<id> · ch_<videoId> · pad_<videoId> · pbpm_<id> · pmemo_<id> · plog_<ts> · my_yt_<ts>
   ============================================================ */
(function () {
  'use strict';

  /* ─────────── 저장소 도우미 ─────────── */
  var MEM = {};
  function lsGet(k) {
    try { var v = localStorage.getItem(k); return v; } catch (e) { return (k in MEM) ? MEM[k] : null; }
  }
  function lsSet(k, v) {
    MEM[k] = String(v);
    try { localStorage.setItem(k, String(v)); } catch (e) {}
  }
  function lsDel(k) {
    delete MEM[k];
    try { localStorage.removeItem(k); } catch (e) {}
  }
  function lsAll() {
    var out = [];
    try { for (var i = 0; i < localStorage.length; i++) { var k = localStorage.key(i); if (k) out.push(k); } } catch (e) {}
    for (var m in MEM) if (out.indexOf(m) === -1) out.push(m);
    return out;
  }
  function ssGet(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }
  function ssSet(k, v) { try { sessionStorage.setItem(k, v); } catch (e) {} }
  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function pad2(n) { return n < 10 ? '0' + n : '' + n; }
  function fmtDur(sec) { if (!sec) return ''; return Math.floor(sec / 60) + ':' + pad2(sec % 60); }
  function genreClass(g) { return g === '트로트' ? 'g-trot' : (g === '팝·록' ? 'g-pop' : 'g-kayo'); }

  /* ─────────── 검색 도우미: 대소문자·띄어쓰기 무시 ───────────
     예) '멈추지말아요' 로도 '408 멈추지 말아요'(무당) 가 걸리고, '멈추지 말아요' 로도 똑같이 걸린다.
     낱말을 공백으로 여러 개 치면('무당 멈추지') 그 낱말이 모두 들어간 곡(AND)도 찾는다. */
  function squashSpace(s) { return String(s == null ? '' : s).toLowerCase().replace(/\s+/g, ''); }
  function searchMatch(hay, q) {
    var nq = squashSpace(q);
    if (!nq) return true;
    var nh = squashSpace(hay);
    if (nh.indexOf(nq) !== -1) return true;
    var toks = String(q == null ? '' : q).split(/\s+/), n = 0;
    for (var i = 0; i < toks.length; i++) {
      var tk = squashSpace(toks[i]);
      if (!tk) continue;
      n++;
      if (nh.indexOf(tk) === -1) return false;
    }
    return n > 1;
  }

  /* ─────────── 드럼 리듬 패턴 10종 ─────────── */
  var L8 = ['1', '&', '2', '&', '3', '&', '4', '&'];
  var L16 = ['1', 'e', '&', 'a', '2', 'e', '&', 'a', '3', 'e', '&', 'a', '4', 'e', '&', 'a'];
  var L12 = ['1', '&', 'a', '2', '&', 'a', '3', '&', 'a', '4', '&', 'a'];
  function all(n) { var a = []; for (var i = 0; i < n; i++) a.push(i); return a; }
  var BEAT4 = ['1', '2', '3', '4'];

  var PATS = [
    {
      key: 'beat8', name: '8비트 기본', short: '8비트 기본', sub: 'Basic 8-Beat',
      grid: 8, spb: 2, labels: L8, bpm: 90, perSys: 2, ts: '4/4',
      desc: '하이햇 8분음표 위에 1·3박 킥, 2·4박 스네어. 가장 기본이 되는 8비트.',
      bars: [
        { hh: all(8), snare: [2, 6], kick: [0, 4] },
        { hh: all(8), snare: [2, 6], kick: [0, 4] }
      ]
    },
    {
      key: 'beat8_sync', name: '8비트 변형 — 싱코페이션 킥', short: '싱코 8비트', sub: 'Syncopated 8-Beat',
      grid: 8, spb: 2, labels: L8, bpm: 95, perSys: 2, ts: '4/4',
      desc: '킥이 1·2&·3&로 엇박을 밟는 싱코페이션 8비트. 하이햇으로 박을 놓치지 마세요.',
      bars: [
        { hh: all(8), snare: [2, 6], kick: [0, 3, 5] },
        { hh: all(8), snare: [2, 6], kick: [0, 3, 5] }
      ]
    },
    {
      key: 'ballad16', name: '16비트 발라드', short: '16비트 발라드', sub: '16-Beat Ballad',
      grid: 16, spb: 4, labels: L16, bpm: 72, perSys: 1, ts: '4/4',
      desc: '16분음표 하이햇을 얇게 깔고 1박·3&박 킥, 2·4박 스네어. 느린 발라드에.',
      bars: [
        { hh: all(16), snare: [4, 12], kick: [0, 10] },
        { hh: all(16), snare: [4, 12], kick: [0, 10] }
      ]
    },
    {
      key: 'slowrock', name: '슬로우락 (6/8 · 12/8)', short: '슬로우락', sub: 'Slow Rock 12/8',
      grid: 12, spb: 3, labels: L12, bpm: 66, perSys: 2, ts: '12/8',
      desc: '셋잇단 하이햇 12개가 한 마디. 1·3박 킥, 2·4박 스네어로 물결치는 슬로우락.',
      bars: [
        { hh: all(12), snare: [3, 9], kick: [0, 6] },
        { hh: all(12), snare: [3, 9], kick: [0, 6] }
      ]
    },
    {
      key: 'shuffle', name: '셔플', short: '셔플', sub: 'Shuffle',
      grid: 12, spb: 3, labels: L12, bpm: 110, perSys: 2, ts: '4/4',
      desc: '8분음표를 셋잇단의 1·3번째(1, a)로 굴리는 셔플. 스네어는 2·4박.',
      bars: [
        { hh: [0, 2, 3, 5, 6, 8, 9, 11], snare: [3, 9], kick: [0, 6] },
        { hh: [0, 2, 3, 5, 6, 8, 9, 11], snare: [3, 9], kick: [0, 6] }
      ]
    },
    {
      key: 'trot', name: '트로트 / 디스코 기본', short: '트로트 8비트', sub: 'Trot 4/4',
      grid: 16, spb: 4, labels: L16, bpm: 120, perSys: 1, ts: '4/4',
      desc: '트로트 8비트 — 킥 1·2&·3, 하이햇 8분음표, 스네어 2·4박. 둘째 마디 끝은 스네어 16분음표로 다음 마디를 부릅니다.',
      bars: [
        { hh: [0, 2, 4, 6, 8, 10, 12, 14], snare: [4, 12], kick: [0, 6, 8] },
        { hh: [0, 2, 4, 6, 8, 10], snare: [4, 12, 13, 14, 15], kick: [0, 6, 8] }
      ]
    },
    {
      key: 'disco', name: '디스코 오픈하이햇', short: '디스코', sub: 'Disco Groove',
      grid: 8, spb: 2, labels: L8, bpm: 118, perSys: 2, ts: '4/4',
      desc: '네 박 킥 + 2·4박 스네어 + 뒷박 오픈 하이햇. 빠른 트로트·디스코 곡에 그대로 쓰는 그루브.',
      bars: [
        { kick: [0, 2, 4, 6], snare: [2, 6], hh: [0, 2, 4, 6], hhOpen: [1, 3, 5, 7] },
        { kick: [0, 2, 4, 6], snare: [2, 6], hh: [0, 2, 4, 6], hhOpen: [1, 3, 5, 7] }
      ]
    },
    {
      key: 'bossa', name: '보사노바', short: '보사노바', sub: 'Bossa Nova',
      grid: 8, spb: 2, labels: L8, bpm: 100, perSys: 2, ts: '4/4',
      desc: '하이햇 8분음표 + 크로스스틱(3-2 클라베) + 킥 1·2&·3·4&. 두 마디가 한 주기예요.',
      bars: [
        { hh: all(8), rim: [0, 3, 6], kick: [0, 3, 4, 7] },
        { hh: all(8), rim: [2, 4], kick: [0, 3, 4, 7] }
      ]
    },
    {
      key: 'rumba', name: '룸바 / 라틴 기본', short: '룸바', sub: 'Rumba',
      grid: 8, spb: 2, labels: L8, bpm: 104, perSys: 2, ts: '4/4',
      desc: '라틴 룸바 — 크로스스틱 2박, 하이탐(4박)·플로어탐(4&), 킥 1·3·4박.',
      bars: [
        { hh: all(8), rim: [2], tomH: [6], tomF: [7], kick: [0, 4, 6] },
        { hh: all(8), rim: [2], tomH: [6], tomF: [7], kick: [0, 4, 6] }
      ]
    },
    {
      key: 'fill8_16', name: '8비트 + 16분음표 필인', short: '16분음표 필인', sub: '8-Beat + 16th Fill',
      grid: 16, spb: 4, labels: L16, bpm: 85, perSys: 1, ts: '4/4',
      desc: '첫 마디 기본 8비트 뒤, 둘째 마디 3·4박에 스네어→하이탐→미드탐→플로어탐 16분음표 필인.',
      bars: [
        { crash: [0], hh: [2, 4, 6, 8, 10, 12, 14], snare: [4, 12], kick: [0, 8] },
        { kick: [0], hh: [0, 2, 4, 6], snare: [4, 8, 9, 10, 11], tomH: [12, 13], tomM: [14], tomF: [15] }
      ]
    }
  ];

  /* ─────────── 필인 패턴 14종 (기초 4 · 중급 5 · 고급 5) ───────────
     모두 2마디: 1마디 그루브 → 2마디 필인. fill: true 면 필인 연습 탭 카드로 그려진다. */
  var L24 = ['1', '', '', '', '', '', '2', '', '', '', '', '', '3', '', '', '', '', '', '4', '', '', '', '', ''];
  var FILL_LEVELS = { basic: '기초', mid: '중급', adv: '고급' };
  var FILLS = [
    /* ── 기초 필인 4 ── */
    {
      key: 'fill_b_snare4', fill: true, level: 'basic', name: '4분음표 스네어 필인', sub: 'Quarter-Note Snare Fill',
      grid: 16, spb: 4, labels: L16, bpm: 84, perSys: 1, sticking: 'R L R', ts: '4/4',
      desc: '둘째 마디 2·3·4박을 스네어 4분음표로 차는 가장 기본 필인. 손목을 가볍게, 박자를 정확히.',
      bars: [
        { hh: all(8).map(function (i) { return i * 2; }), snare: [4, 12], kick: [0, 8] },
        { crash: [0], hh: [2, 6], snare: [4, 8, 12], kick: [0, 8] }
      ]
    },
    {
      key: 'fill_b_toms8', fill: true, level: 'basic', name: '8분음표 탐 이동', sub: 'Snare → Hi → Mid → Floor',
      grid: 16, spb: 4, labels: L16, bpm: 84, perSys: 1, sticking: 'R L R L', ts: '4/4',
      desc: '둘째 마디 3박부터 8분음표로 스네어→하이탐→미드탐→플로어탐. 탐을 차례로 내려가는 기본형.',
      bars: [
        { hh: all(8).map(function (i) { return i * 2; }), snare: [4, 12], kick: [0, 8] },
        { kick: [0], hh: [0, 2, 4, 6], snare: [4, 8], tomH: [10], tomM: [12], tomF: [14] }
      ]
    },
    {
      key: 'fill_b_16snare', fill: true, level: 'basic', name: '16분 스네어 필인 (3·4박)', sub: '16th Snare Fill',
      grid: 16, spb: 4, labels: L16, bpm: 80, perSys: 1, sticking: 'R L R L R L R L', ts: '4/4',
      desc: '둘째 마디 3박·4박을 16분음표 스네어로 채우는 기본형. 손이 엇갈려도 템포를 놓치지 않기.',
      bars: [
        { hh: all(8).map(function (i) { return i * 2; }), snare: [4, 12], kick: [0, 8] },
        { kick: [0], hh: [0, 2, 4, 6], snare: [4, 8, 9, 10, 11, 12, 13, 14, 15] }
      ]
    },
    {
      key: 'fill_b_crashback', fill: true, level: 'basic', name: '기본 필인 → 크래시 복귀', sub: 'Fill & Crash Back to 1',
      grid: 16, spb: 4, labels: L16, bpm: 84, perSys: 1, sticking: 'R L R L R L', ts: '4/4',
      desc: '크래시로 1박을 열고 8비트를 치다가, 둘째 마디 3박부터 스네어→하이탐→미드탐→플로어탐 뒤 다시 1박 크래시로 돌아오는 기본형.',
      bars: [
        { crash: [0], hh: [2, 4, 6, 8, 10, 12, 14], snare: [4, 12], kick: [0, 8] },
        { kick: [0, 14], hh: [0, 2, 4, 6], snare: [4, 8], tomH: [10], tomM: [12], tomF: [14] }
      ]
    },
    /* ── 중급 필인 5 ── */
    {
      key: 'fill_m_down16', fill: true, level: 'mid', name: '16분 다운 더 톰스', sub: '16th Down the Toms',
      grid: 16, spb: 4, labels: L16, bpm: 84, perSys: 1, sticking: 'R L R L R L R L', ts: '4/4',
      desc: '둘째 마디 3박부터 16분음표로 스네어→하이탐→미드탐→플로어탐을 한 호흡에 내려오는 필인.',
      bars: [
        { hh: all(8).map(function (i) { return i * 2; }), snare: [4, 12], kick: [0, 8] },
        { kick: [0], hh: [0, 2], snare: [4, 8, 9], tomH: [10, 11], tomM: [12, 13], tomF: [14, 15] }
      ]
    },
    {
      key: 'fill_m_sskk', fill: true, level: 'mid', name: '16분 킥·스네어 콤보 (S-S-K-K)', sub: 'Snare-Snare-Kick-Kick',
      grid: 16, spb: 4, labels: L16, bpm: 82, perSys: 1, sticking: 'R L K K  R L K K', ts: '4/4',
      desc: '둘째 마디 3박·4박을 스네어–스네어–킥–킥 순서의 16분음표로 엮는 콤보. 왼손 스네어 뒤 바로 킥이 붙어야 박이 안 밀려요.',
      bars: [
        { hh: all(8).map(function (i) { return i * 2; }), snare: [4, 12], kick: [0, 8] },
        { kick: [0, 10, 11, 14, 15], hh: [0, 2, 4, 6], snare: [4, 8, 9, 12, 13] }
      ]
    },
    {
      key: 'fill_m_triplet', fill: true, level: 'mid', name: '3연음 기본 필인', sub: 'Triplet Fill',
      grid: 12, spb: 3, labels: L12, bpm: 76, perSys: 1, sticking: 'R L R L R L R L R', ts: '4/4',
      desc: '셋잇단(3연음)으로 스네어→하이탐→플로어탐을 내려가는 필인. 한 박을 정확히 셋으로 나눠요.',
      bars: [
        { hh: [0, 2, 3, 5, 6, 8, 9, 11], snare: [3, 9], kick: [0, 6] },
        { kick: [0], hh: [0, 2], snare: [3, 4, 5], tomH: [6, 7, 8], tomF: [9, 10, 11] }
      ]
    },
    {
      key: 'fill_m_openhh', fill: true, level: 'mid', name: '오픈 하이햇 + 스네어 브레이크', sub: 'Open HH & Snare Break',
      grid: 16, spb: 4, labels: L16, bpm: 86, perSys: 1, sticking: 'R L R (오픈) L R L R L R L', ts: '4/4',
      desc: '첫 마디 4&에 오픈 하이햇을 섞고, 둘째 마디는 3박 오픈 하이햇 뒤 16분 스네어 브레이크로 끊어 주는 필인.',
      bars: [
        { hh: [0, 2, 4, 6, 8, 10, 12], hhOpen: [14], snare: [4, 12], kick: [0, 8] },
        { kick: [0, 8], hh: [0, 2], snare: [4, 6, 10, 11, 12, 13, 14, 15], hhOpen: [8] }
      ]
    },
    {
      key: 'fill_m_sync', fill: true, level: 'mid', name: '당김음 필인 (싱코페이션)', sub: 'Syncopated Fill',
      grid: 16, spb: 4, labels: L16, bpm: 86, perSys: 1, sticking: 'R L R L R L R L', ts: '4/4',
      desc: '둘째 마디를 2&·3&·4& 엇박 위주로 치는 당김음 필인. 스네어와 탐이 번갈아 엇박을 밀어 줍니다.',
      bars: [
        { hh: all(8).map(function (i) { return i * 2; }), snare: [4, 12], kick: [0, 8] },
        { kick: [0, 8], hh: [0, 2], snare: [4, 6, 12], tomH: [10], tomM: [14], tomF: [15] }
      ]
    },
    /* ── 고급 필인 5 ── */
    {
      key: 'fill_a_paradiddle', fill: true, level: 'adv', name: '파라디들 오케스트레이션 (RLRR LRLL)', sub: 'Paradiddle Around the Kit',
      grid: 16, spb: 4, labels: L16, bpm: 84, perSys: 1, sticking: 'R L R R  L R L L', ts: '4/4',
      desc: '둘째 마디 3박부터 RLRR LRLL 파라디들을 스네어·하이탐·미드탐·플로어탐에 나눠 얹는 필인. 악센트는 각 묶음의 첫 타.',
      bars: [
        { hh: all(8).map(function (i) { return i * 2; }), snare: [4, 12], kick: [0, 8] },
        { kick: [0], hh: [0, 2], snare: [4, 8, 9], tomH: [10, 11, 13], tomM: [12], tomF: [14, 15] }
      ]
    },
    {
      key: 'fill_a_gospel', fill: true, level: 'adv', name: '가스펠 트리플렛 필인', sub: 'Gospel Triplet Fill',
      grid: 12, spb: 3, labels: L12, bpm: 72, perSys: 1, sticking: 'R L R L R L R L R L R', ts: '4/4',
      desc: '가스펠 그루브 위에서 셋잇단으로 스네어→하이탐→플로어탐을 굴리는 필인. 셋잇단의 첫 타에 살짝 무게를 실어요.',
      bars: [
        { hh: [0, 2, 3, 5, 6, 8, 9, 11], snare: [3, 9], kick: [0, 6] },
        { kick: [0], hh: [0, 2], snare: [3, 4, 5], tomH: [6, 7, 8], tomF: [9, 10, 11] }
      ]
    },
    {
      key: 'fill_a_sextuplet', fill: true, level: 'adv', name: '6연음 락 필인', sub: 'Sextuplet Rock Fill',
      grid: 24, spb: 6, labels: L24, bpm: 70, perSys: 1, sticking: 'R L R L R L  R L R L R L', ts: '4/4',
      desc: '한 박을 여섯으로 나눠(6연음) 둘째 마디 2·3·4박을 스네어→하이탐→미드탐→플로어탐→스네어로 굴리는 락 필인. 손을 번갈아 부드럽게.',
      bars: [
        { hh: [0, 3, 6, 9, 12, 15, 18, 21], snare: [6, 18], kick: [0, 12] },
        { kick: [0], snare: [6, 7, 8, 9, 10, 11, 21, 22, 23], tomH: [12, 13, 14], tomM: [15, 16, 17], tomF: [18, 19, 20] }
      ]
    },
    {
      key: 'fill_a_linear', fill: true, level: 'adv', name: '리니어 필인 (R‑L‑K 조합)', sub: 'Linear Fill',
      grid: 16, spb: 4, labels: L16, bpm: 84, perSys: 1, sticking: 'R K L K  R K L K', ts: '4/4',
      desc: '둘째 마디 3박부터 손과 킥이 겹치지 않게 번갈아 치는 리니어 필인. 스네어·하이탐·플로어탐 사이를 킥이 메워 줍니다.',
      bars: [
        { hh: all(8).map(function (i) { return i * 2; }), snare: [4, 12], kick: [0, 8] },
        { kick: [0, 9, 11, 13, 15], hh: [0, 2, 4, 6], snare: [4, 8, 10], tomH: [12], tomF: [14] }
      ]
    },
    {
      key: 'fill_a_ghost', fill: true, level: 'adv', name: '16분 고스트·액센트 다이내믹 필인', sub: 'Ghost & Accent Fill',
      grid: 16, spb: 4, labels: L16, bpm: 80, perSys: 1, sticking: 'R (g) (g) (g)  R (g) (g) (g)', ts: '4/4',
      desc: '첫 마디 8비트에 고스트 노트를 섞고, 둘째 마디 3·4박은 스네어 액센트 사이를 고스트 노트로 채우는 다이내믹 필인. 옅은 작은 ●는 고스트(작게).',
      bars: [
        { hh: all(8).map(function (i) { return i * 2; }), snare: [4, 12], ghost: [5, 7, 13, 15], kick: [0, 8] },
        { kick: [0, 4], hh: [0, 2, 6], snare: [4, 8, 12], ghost: [9, 10, 11, 13, 14, 15] }
      ]
    }
  ];

  function fillByKey(k) { for (var i = 0; i < FILLS.length; i++) if (FILLS[i].key === k) return FILLS[i]; return null; }

  /* ─────────── 패드 연습 패턴 12종 (2026-12-30 추가) ───────────
     스네어/패드 한 면 — 16분 리듬 4 · 루디먼트 4 · 악센트·플램 4, 모두 1마디 4/4.
     bars[].snare 타점 · stick = 스텝별 R/L 스티킹 16글자(소문자=작은 탭, '-'=쉼) ·
     accent = 악센트(>) 스텝 · flam = 작은 앞타 1개 · drag = 작은 앞타 2개. pad: true 면 패드 연습 탭 카드로 그려진다. */
  var PAD_CAT_TAG = { sixteen: ['16분 리듬', 'p16'], rudiment: ['루디먼트', 'rud'], accent: ['악센트·플램', 'acc'] };
  var PADS = [
    /* ── 16분 리듬 4 (1박 리듬을 1마디 내내 반복) ── */
    {
      key: 'pad_16_run', pad: true, cat: 'sixteen', name: '16분 4연타 — 1 e & a', sub: 'RLRL · Sixteenth-Note Singles',
      grid: 16, spb: 4, labels: L16, bpm: 80, perSys: 1, ts: '4/4', svgH: 148,
      sticking: 'R L R L — 16분음표 4연타',
      desc: '한 박을 16분음표 네 번으로 채우는 가장 기본 패드 리듬. 오른손·왼손 번갈아 R L R L, 손목을 가볍게 튕겨요.',
      bars: [{ snare: all(16), stick: 'RLRLRLRLRLRLRLRL' }]
    },
    {
      key: 'pad_16_8th2', pad: true, cat: 'sixteen', name: '8분 + 16분 2타 — R RL', sub: '8th + Two 16ths · R RL',
      grid: 16, spb: 4, labels: L16, bpm: 80, perSys: 1, ts: '4/4', svgH: 148,
      sticking: 'R R L — 1 & a',
      desc: '한 박 안에서 8분음표 하나(R) 뒤에 16분음표 두 개(R L)를 붙이는 리듬. 두 번째 타가 약해지지 않게 같은 세기로 쳐요.',
      bars: [{ snare: [0, 2, 3, 4, 6, 7, 8, 10, 11, 12, 14, 15], stick: 'RRLRRLRRLRRLRRL' }]
    },
    {
      key: 'pad_16_2_8th', pad: true, cat: 'sixteen', name: '16분 2타 + 8분 — RL R', sub: 'Two 16ths + 8th · RL R',
      grid: 16, spb: 4, labels: L16, bpm: 80, perSys: 1, ts: '4/4', svgH: 148,
      sticking: 'R L R — 1 e &',
      desc: '16분음표 두 개(R L)로 시작해 8분음표 하나(R)로 끝나는 리듬. 빠른 두 타 뒤 긴 타의 길이를 끝까지 채워요.',
      bars: [{ snare: [0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14], stick: 'RLRRLRRLRRLRRLR' }]
    },
    {
      key: 'pad_16_sync', pad: true, cat: 'sixteen', name: '싱코페이션 — 1 e a', sub: 'Syncopated 16th · R L R',
      grid: 16, spb: 4, labels: L16, bpm: 80, perSys: 1, ts: '4/4', svgH: 148,
      sticking: 'R L R / L R L — 1 e a',
      desc: '박의 2번째 16분(e)을 쉬고 1·e·a 세 타만 치는 당김음 리듬. 매박 손이 바뀌어요(1박 RLR, 2박 LRL).',
      bars: [{ snare: [0, 1, 3, 4, 5, 7, 8, 9, 11, 12, 13, 15], stick: 'RL-RLR-LRL-RLR-L' }]
    },
    /* ── 루디먼트 4 ── */
    {
      key: 'pad_rud_single', pad: true, cat: 'rudiment', name: '싱글 스트로크 롤 — R L R L', sub: 'Single Stroke Roll',
      grid: 16, spb: 4, labels: L16, bpm: 80, perSys: 1, ts: '4/4', svgH: 148,
      sticking: 'R L R L — 16분음표 번갈아',
      desc: '양손으로 번갈아 R L R L… 치는 16분음표 싱글 스트로크 롤. 두 손의 소리 크기와 간격이 똑같이 나오게 해요.',
      bars: [{ snare: all(16), stick: 'RLRLRLRLRLRLRLRL' }]
    },
    {
      key: 'pad_rud_double', pad: true, cat: 'rudiment', name: '더블 스트로크 롤 — R R L L', sub: 'Double Stroke Roll',
      grid: 16, spb: 4, labels: L16, bpm: 72, perSys: 1, ts: '4/4', svgH: 148,
      sticking: 'R R L L — 한 손으로 두 번씩',
      desc: '오른손 두 번(R R), 왼손 두 번(L L)을 번갈아 치는 더블 스트로크 롤. 두 번째 타를 손가락으로 가볍게 채워요.',
      bars: [{ snare: all(16), stick: 'RRLLRRLLRRLLRRLL' }]
    },
    {
      key: 'pad_rud_paradiddle', pad: true, cat: 'rudiment', name: '싱글 패러디들 — RLRR LRLL', sub: 'Single Paradiddle',
      grid: 16, spb: 4, labels: L16, bpm: 72, perSys: 1, ts: '4/4', svgH: 148,
      sticking: 'R L R R · L R L L — 1타 악센트(>)',
      desc: '파라디들 RLRR LRLL을 16분음표로 두 번 반복해요. 묶음의 첫 타에 악센트(>)를 살짝 주면 리듬이 또렷해져요.',
      bars: [{ snare: all(16), stick: 'RlrrLrllRlrrLrll', accent: [0, 4, 8, 12] }]
    },
    {
      key: 'pad_rud_sextuplet', pad: true, cat: 'rudiment', name: '6연음 트리플렛 롤 — RLRLRL', sub: 'Sextuplet · 6-Stroke Roll',
      grid: 24, spb: 6, labels: L24, bpm: 70, perSys: 1, ts: '4/4', svgH: 148,
      sticking: 'R L R L R L — 한 박에 여섯 타',
      desc: '한 박을 여섯으로 나눠(6연음) R L R L R L을 굴려요. 16분음표보다 촘촘해서 손목을 더 가볍고 작게 움직여요.',
      bars: [{ snare: all(24), stick: 'RLRLRLRLRLRLRLRLRLRLRLRL' }]
    },
    /* ── 악센트·플램 4 ── */
    {
      key: 'pad_acc_move', pad: true, cat: 'accent', name: '1박 악센트 이동 — >R l r l', sub: 'Moving Accent · 16ths',
      grid: 16, spb: 4, labels: L16, bpm: 76, perSys: 1, ts: '4/4', svgH: 148,
      sticking: '>R l r l — 악센트가 1 → e → & → a 로 이동',
      desc: '16분음표 4연타를 치면서 악센트(>)가 1박 → 2박 e → 3박 & → 4박 a로 한 칸씩 옮겨 다녀요. 악센트는 높게, 나머지는 낮게(작은 탭).',
      bars: [{ snare: all(16), stick: 'RlrlrLrlrlRlrlrL', accent: [0, 5, 10, 15] }]
    },
    {
      key: 'pad_acc_down', pad: true, cat: 'accent', name: '다운·탭 스트로크 — 2박 악센트', sub: 'Down & Tap Strokes · 8ths',
      grid: 16, spb: 4, labels: L16, bpm: 80, perSys: 1, ts: '4/4', svgH: 148,
      sticking: 'R l r l — 1·3박 다운 스트로크',
      desc: '8분음표로 1박·3박은 높이 치는 다운 스트로크(>R), 2·4박은 낮게 떨어뜨리는 탭 스트로크(l r l)로 치는 악센트 연습이에요.',
      bars: [{ snare: [0, 2, 4, 6, 8, 10, 12, 14], stick: 'R-l-r-l-L-r-l-r-', accent: [0, 8] }]
    },
    {
      key: 'pad_acc_flam', pad: true, cat: 'accent', name: '플램 — lR · rL', sub: 'Flam · lR rL',
      grid: 16, spb: 4, labels: L16, bpm: 72, perSys: 1, ts: '4/4', svgH: 148,
      sticking: 'lR · rL — 4분음표마다 플램',
      desc: '4분음표마다 작은 왼손(l)을 바로 앞에 붙인 플램(lR)과 작은 오른손(rL)이 번갈아 나와요. 작은 앞타와 큰 타가 거의 동시에 “따닥” 한 소리로 들려야 해요.',
      bars: [{ snare: [0, 4, 8, 12], stick: 'R---L---R---L---', flam: [0, 4, 8, 12] }]
    },
    {
      key: 'pad_acc_drag', pad: true, cat: 'accent', name: '드래그 — llR · rrL', sub: 'Drag · llR rrL',
      grid: 16, spb: 4, labels: L16, bpm: 72, perSys: 1, ts: '4/4', svgH: 148,
      sticking: 'llR · rrL — 8분음표 박마다 드래그',
      desc: '8분음표로 치면서 1·2·3·4박마다 두 번의 작은 타(ll · rr)를 앞에 붙인 드래그를 섞어요. 작은 두 타는 아주 빠르게, 본타는 또렷하게.',
      bars: [{ snare: [0, 2, 4, 6, 8, 10, 12, 14], stick: 'R-l-L-r-R-l-L-r-', drag: [0, 4, 8, 12] }]
    }
  ];
  function padByKey(k) { for (var i = 0; i < PADS.length; i++) if (PADS[i].key === k) return PADS[i]; return null; }

  function patByKey(k) {
    var i;
    for (i = 0; i < PATS.length; i++) if (PATS[i].key === k) return PATS[i];
    for (i = 0; i < FILLS.length; i++) if (FILLS[i].key === k) return FILLS[i];
    for (i = 0; i < PADS.length; i++) if (PADS[i].key === k) return PADS[i];
    return null;
  }
  function totalSteps(p) { return p.grid * p.bars.length; }
  function patCard(k) { return document.querySelector('.pat[data-key="' + k + '"]'); }

  /* ─────────── 5선 드럼 악보 SVG ───────────
     2026-12-30 (사용자 지적: 음표 머리만 찍혀 음 길이를 알 수 없다):
     머리 + 기둥(손=위 / 킥=아래) + 빔(8분 1줄·16분 2줄·3연음·6연음) + 깃발 + 쉼표(4분·8분·16분) +
     잇단음표 숫자(3·6)와 브래킷 + 박자표(4/4·12/8)를 모두 SVG 도형·경로로 직접 그린다.
     (유니코드 음악 기호 폰트에 기대지 않고 currentColor 로 다크모드까지 그대로 따라간다.) */
  var INSTR = {
    crash: { y: -1.3, head: 'x', ledger: true },
    hh: { y: -0.5, head: 'x' },
    hhOpen: { y: -0.5, head: 'xo' },
    rim: { y: 1.5, head: 'x' },
    tomH: { y: 0.5, head: 'd' },
    tomM: { y: 1.0, head: 'd' },
    snare: { y: 1.5, head: 'd' },
    ghost: { y: 1.5, head: 'g' },
    tomF: { y: 2.5, head: 'd' },
    kick: { y: 3.5, head: 'd' }
  };
  var INST_ORDER = ['crash', 'hh', 'hhOpen', 'rim', 'snare', 'ghost', 'tomH', 'tomM', 'tomF', 'kick'];
  // 상성(Hands) — 기둥 위로. 아래 INST_ORDER 와 달리 손에 드는 악기만 모은 목록
  var HAND_INSTS = ['crash', 'hh', 'hhOpen', 'rim', 'snare', 'ghost', 'tomH', 'tomM', 'tomF'];

  var SVG_G = 7, SVG_X0 = 36, SVG_X1 = 334, SVG_YST = 50, SVG_H = 128, SVG_W = 340;

  function noteSVG(def, cx, cy) {
    var s = '';
    if (def.head === 'x' || def.head === 'xo') {
      var q = 3.0;
      if (def.ledger) s += '<line class="lgr" x1="' + (cx - 5.6).toFixed(1) + '" y1="' + cy.toFixed(1) + '" x2="' + (cx + 5.6).toFixed(1) + '" y2="' + cy.toFixed(1) + '"/>';
      if (def.head === 'xo') s += '<circle class="oh" cx="' + cx.toFixed(1) + '" cy="' + (cy - 6.6).toFixed(1) + '" r="2.3"/>';
      s += '<path class="nxs" d="M' + (cx - q).toFixed(1) + ' ' + (cy - q).toFixed(1) + 'L' + (cx + q).toFixed(1) + ' ' + (cy + q).toFixed(1) + 'M' + (cx + q).toFixed(1) + ' ' + (cy - q).toFixed(1) + 'L' + (cx - q).toFixed(1) + ' ' + (cy + q).toFixed(1) + '"/>';
    } else if (def.head === 'g') {
      s += '<ellipse class="nt gh" cx="' + cx.toFixed(1) + '" cy="' + cy.toFixed(1) + '" rx="2.7" ry="1.9"/>';
    } else {
      s += '<ellipse class="nt" cx="' + cx.toFixed(1) + '" cy="' + cy.toFixed(1) + '" rx="3.6" ry="2.6"/>';
    }
    return s;
  }

  function patTS(p) { return p.ts || '4/4'; }

  // 한 박 안에서 이어지는 음표의 길이(스텝 수) → 음표 모양 {beams:0|1|2, dot, tup:0|3|6}
  function durInfo(dSteps, spb, is128) {
    var f = dSteps / spb;
    var r = { beams: 0, dot: false, tup: 0 };
    if (f > 0.999) { r.dot = is128; return r; }                       // 한 박 전체: 4분음표(12/8는 점4분음표)
    if (Math.abs(f - 0.5) < 0.02) { r.beams = 1; return r; }          // 8분음표
    if (Math.abs(f - 0.25) < 0.02) { r.beams = 2; return r; }         // 16분음표
    if (Math.abs(f - 0.75) < 0.02) { r.beams = 1; r.dot = true; return r; } // 점8분음표
    if (Math.abs(f - 1 / 3) < 0.03) { r.beams = 1; r.tup = (is128 ? 0 : (spb === 3 || spb === 6) ? 3 : 0); return r; } // 셋잇단 8분
    if (Math.abs(f - 2 / 3) < 0.03) { r.tup = (spb === 3 && !is128) ? 3 : 0; return r; } // 4/4 셋잇단 안의 4분 길이
    if (Math.abs(f - 1 / 6) < 0.03) { r.beams = 2; r.tup = 6; return r; } // 여섯잇단 16분
    return r;
  }

  // 쉼표 글리프 — 유니코드 폰트 없이 SVG 경로·점으로 직접 그린다 (kind: 'q' 4분 · '8' 8분 · '16' 16분)
  function restSVG(kind, cx, cy) {
    var d;
    if (kind === 'q') {
      d = 'M' + (cx + 1.6).toFixed(1) + ' ' + (cy - 6.2).toFixed(1) +
          'L' + (cx - 1.9).toFixed(1) + ' ' + (cy - 2.6).toFixed(1) +
          'L' + (cx + 1.9).toFixed(1) + ' ' + (cy + 0.6).toFixed(1) +
          'L' + (cx - 1.9).toFixed(1) + ' ' + (cy + 3.7).toFixed(1) +
          'L' + (cx + 1.3).toFixed(1) + ' ' + (cy + 6.2).toFixed(1);
      return '<path class="rst" d="' + d + '"/>';
    }
    if (kind === '8') {
      d = 'M' + (cx + 2.2).toFixed(1) + ' ' + (cy - 5.4).toFixed(1) +
          'C' + (cx + 0.7).toFixed(1) + ' ' + (cy - 1.8).toFixed(1) + ' ' + (cx - 0.7).toFixed(1) + ' ' + (cy + 1.5).toFixed(1) + ' ' + (cx - 2.4).toFixed(1) + ' ' + (cy + 5.4).toFixed(1);
      return '<path class="rst" d="' + d + '"/><circle class="rstd" cx="' + (cx - 1.5).toFixed(1) + '" cy="' + (cy - 3.0).toFixed(1) + '" r="1.3"/>';
    }
    d = 'M' + (cx + 2.3).toFixed(1) + ' ' + (cy - 6.4).toFixed(1) +
        'C' + (cx + 0.8).toFixed(1) + ' ' + (cy - 2.4).toFixed(1) + ' ' + (cx - 0.8).toFixed(1) + ' ' + (cy + 1.8).toFixed(1) + ' ' + (cx - 2.4).toFixed(1) + ' ' + (cy + 5.4).toFixed(1);
    return '<path class="rst" d="' + d + '"/><circle class="rstd" cx="' + (cx - 1.8).toFixed(1) + '" cy="' + (cy - 5.0).toFixed(1) + '" r="1.15"/><circle class="rstd" cx="' + (cx - 1.8).toFixed(1) + '" cy="' + (cy - 1.4).toFixed(1) + '" r="1.15"/>';
  }

  // 박 앞쪽의 빈 스텝(gap)을 쉼표 길이로 나눈다
  function restSeq(gap, spb) {
    var out = [];
    if (spb === 2) { if (gap >= 1) out.push({ k: '8', o: 0, n: 1 }); }
    else if (spb === 4) {
      if (gap === 1) out.push({ k: '16', o: 0, n: 1 });
      else if (gap === 2) out.push({ k: '8', o: 0, n: 2 });
      else if (gap === 3) { out.push({ k: '8', o: 0, n: 2 }); out.push({ k: '16', o: 2, n: 1 }); }
      else if (gap === 4) out.push({ k: 'q', o: 0, n: 4 });
    } else if (spb === 3) {
      if (gap === 1) out.push({ k: '8', o: 0, n: 1 });
      else if (gap === 2) out.push({ k: 'q', o: 0, n: 2 });
      else if (gap === 3) out.push({ k: 'q', o: 0, n: 3 });
    } else if (spb === 6) {
      if (gap === 1) out.push({ k: '16', o: 0, n: 1 });
      else if (gap === 2) out.push({ k: '8', o: 0, n: 2 });
      else if (gap === 3) out.push({ k: '8', o: 0, n: 3 });
      else if (gap === 4) { out.push({ k: '8', o: 0, n: 2 }); out.push({ k: '8', o: 2, n: 2 }); }
      else if (gap === 5) { out.push({ k: '8', o: 0, n: 3 }); out.push({ k: '16', o: 3, n: 1 }); out.push({ k: '16', o: 4, n: 1 }); }
      else if (gap === 6) out.push({ k: 'q', o: 0, n: 6 });
    }
    return out;
  }

  // 한 성부(손=기둥 위·빔 위 / 킥=기둥 아래·빔 아래)의 한 마디를 SVG 문자열로 그린다
  function voiceSVG(hitsMap, isKick, bx, dx, spb, is128, ySt, ySb, g) {
    var out = '';
    var restCy = isKick ? (ySb + 11) : (ySt + 2 * g);
    for (var b = 0; b < 4; b++) {
      var bs = b * spb, be = bs + spb, s, i;
      var steps = [];
      for (s = bs; s < be; s++) if (hitsMap[s]) steps.push(s);
      if (!steps.length) {
        var rcx = bx + (bs + spb / 2) * dx;
        out += restSVG('q', rcx, restCy);
        if (is128) out += '<circle class="rstd" cx="' + (rcx + 4.8).toFixed(1) + '" cy="' + restCy.toFixed(1) + '" r="1.25"/>';
        continue;
      }
      var gap = steps[0] - bs;
      if (gap > 0) {
        var rl = restSeq(gap, spb);
        for (i = 0; i < rl.length; i++) {
          var rr = rl[i];
          out += restSVG(rr.k, bx + (bs + rr.o + rr.n / 2) * dx, restCy);
        }
      }
      // 음표 이벤트: 길이는 다음 음표(또는 박 끝)까지
      var evs = [];
      for (i = 0; i < steps.length; i++) {
        var pos = steps[i];
        var end = (i + 1 < steps.length) ? steps[i + 1] : be;
        var ev = { pos: pos, d: end - pos, cx: bx + (pos + 0.5) * dx, info: durInfo(end - pos, spb, is128), inBeam: false, beam: null };
        if (isKick) {
          ev.cy = ySt + INSTR.kick.y * g;
          ev.stemX = ev.cx - 3.4;
          ev.topNeed = ev.cy + 24.5;
          ev.stemEnd = ev.cy - 0.4;
          ev.half = 3.5;
          ev.dotCy = ev.cy;
        } else {
          var insts = hitsMap[pos], ys = [], half = 0, q;
          for (q = 0; q < insts.length; q++) {
            var def = INSTR[insts[q]];
            ys.push(ySt + def.y * g);
            var hw = (def.head === 'x' || def.head === 'xo') ? 3.1 : (def.head === 'g' ? 2.7 : 3.5);
            if (hw > half) half = hw;
          }
          var topCy = Math.min.apply(null, ys), botCy = Math.max.apply(null, ys);
          ev.insts = insts; ev.ys = ys; ev.half = half;
          ev.stemX = ev.cx + half;
          ev.topNeed = Math.min(topCy - 15, botCy - 24.5);
          ev.stemEnd = botCy + 0.4;
          ev.dotCy = ys[0];
        }
        evs.push(ev);
      }
      // 빔 묶음: 같은 박 안에서 이어진 8분·16분·셋잇단·여섯잇단 음표
      var groups = [], cur = null, gi, e;
      for (i = 0; i < evs.length; i++) {
        if (evs[i].info.beams >= 1) {
          if (!cur) { cur = []; groups.push(cur); }
          cur.push(evs[i]);
        } else cur = null;
      }
      for (gi = 0; gi < groups.length; gi++) {
        var grp = groups[gi];
        if (grp.length >= 2) {
          var by = grp[0].topNeed;
          for (i = 1; i < grp.length; i++) by = isKick ? Math.max(by, grp[i].topNeed) : Math.min(by, grp[i].topNeed);
          for (i = 0; i < grp.length; i++) { grp[i].inBeam = true; grp[i].beam = by; }
        }
      }
      // 기둥
      for (i = 0; i < evs.length; i++) {
        e = evs[i];
        var sx = e.stemX.toFixed(1), yA = e.inBeam ? e.beam : e.topNeed;
        out += '<line class="stm" x1="' + sx + '" y1="' + (isKick ? e.stemEnd : yA).toFixed(1) + '" x2="' + sx + '" y2="' + (isKick ? yA : e.stemEnd).toFixed(1) + '"/>';
      }
      // 빔(1차) + 2차 빔(16분·여섯잇단 구간만, 홀로 있으면 옆 음표 쪽으로 짧게)
      for (gi = 0; gi < groups.length; gi++) {
        var bg = groups[gi];
        if (bg.length < 2) continue;
        var x1b = bg[0].stemX - 0.65, x2b = bg[bg.length - 1].stemX + 0.65, by2 = bg[0].beam;
        out += '<rect class="bm" x="' + x1b.toFixed(1) + '" y="' + (by2 - 1.3).toFixed(1) + '" width="' + (x2b - x1b).toFixed(1) + '" height="2.6"/>';
        var runs = [], run = null;
        for (i = 0; i < bg.length; i++) {
          if (bg[i].info.beams >= 2) { if (!run) { run = []; runs.push(run); } run.push(bg[i]); } else run = null;
        }
        for (var rj = 0; rj < runs.length; rj++) {
          var rn = runs[rj], rx1, rx2;
          if (rn.length >= 2) { rx1 = rn[0].stemX - 0.65; rx2 = rn[rn.length - 1].stemX + 0.65; }
          else if (rn[0] === bg[bg.length - 1]) { rx1 = rn[0].stemX - 6.4; rx2 = rn[0].stemX + 0.65; }
          else { rx1 = rn[0].stemX - 0.65; rx2 = rn[0].stemX + 6.4; }
          out += '<rect class="bm" x="' + rx1.toFixed(1) + '" y="' + (isKick ? by2 - 5.7 : by2 + 3.5).toFixed(1) + '" width="' + (rx2 - rx1).toFixed(1) + '" height="2.2"/>';
        }
      }
      // 깃발: 빔 없이 혼자 있는 8분·16분 음표
      for (i = 0; i < evs.length; i++) {
        e = evs[i];
        if (e.inBeam || e.info.beams < 1) continue;
        for (var f = 0; f < e.info.beams; f++) {
          var fy = isKick ? (e.topNeed - f * 3.6) : (e.topNeed + f * 3.6), sxf = e.stemX;
          var fd = isKick
            ? 'M' + sxf.toFixed(1) + ' ' + fy.toFixed(1) + 'C' + (sxf + 5.2).toFixed(1) + ' ' + (fy - 2.0).toFixed(1) + ' ' + (sxf + 5.4).toFixed(1) + ' ' + (fy - 6.0).toFixed(1) + ' ' + (sxf + 3.0).toFixed(1) + ' ' + (fy - 9.0).toFixed(1)
            : 'M' + sxf.toFixed(1) + ' ' + fy.toFixed(1) + 'C' + (sxf + 5.2).toFixed(1) + ' ' + (fy + 2.0).toFixed(1) + ' ' + (sxf + 5.4).toFixed(1) + ' ' + (fy + 6.0).toFixed(1) + ' ' + (sxf + 3.0).toFixed(1) + ' ' + (fy + 9.0).toFixed(1);
          out += '<path class="flg" d="' + fd + '"/>';
        }
      }
      // 점음표 점
      for (i = 0; i < evs.length; i++) {
        e = evs[i];
        if (e.info.dot) out += '<circle class="rstd" cx="' + (e.cx + e.half + 2.6).toFixed(1) + '" cy="' + e.dotCy.toFixed(1) + '" r="1.35"/>';
      }
      // 음표 머리
      for (i = 0; i < evs.length; i++) {
        e = evs[i];
        if (isKick) out += noteSVG(INSTR.kick, e.cx, e.cy);
        else for (var q2 = 0; q2 < e.insts.length; q2++) out += noteSVG(INSTR[e.insts[q2]], e.cx, ySt + INSTR[e.insts[q2]].y * g);
      }
      // 잇단음표 숫자(3·6): 다 빔으로 묶였으면 빔 위에 숫자만, 아니면 브래킷+숫자
      if (!isKick && ((spb === 3 && !is128) || spb === 6)) {
        var tupN = 0;
        if (spb === 3) tupN = 3;
        else for (i = 0; i < evs.length; i++) { if (evs[i].info.tup === 6) { tupN = 6; break; } if (evs[i].info.tup === 3) tupN = 3; }
        if (tupN) {
          var tev = [];
          for (i = 0; i < evs.length; i++) if (evs[i].info.tup === tupN) tev.push(evs[i]);
          if (tev.length) {
            var mid = (tev[0].cx + tev[tev.length - 1].cx) / 2;
            var allBeam = tev.length >= 2;
            for (i = 0; i < tev.length; i++) if (!tev[i].inBeam) allBeam = false;
            if (allBeam) for (i = 1; i < tev.length; i++) if (tev[i].beam !== tev[0].beam) allBeam = false;
            if (allBeam) {
              out += '<text class="tup" x="' + mid.toFixed(1) + '" y="' + (tev[0].beam - 4.4).toFixed(1) + '" text-anchor="middle">' + tupN + '</text>';
            } else {
              var topY = evs[0].inBeam ? evs[0].beam : evs[0].topNeed;
              for (i = 1; i < evs.length; i++) { var ty = evs[i].inBeam ? evs[i].beam : evs[i].topNeed; if (ty < topY) topY = ty; }
              var bktY = topY - 5.4, bx1 = tev[0].cx - 3.5, bx2 = tev[tev.length - 1].cx + 4.5;
              out += '<path class="brk" d="M' + bx1.toFixed(1) + ' ' + (bktY + 3.2).toFixed(1) + 'L' + bx1.toFixed(1) + ' ' + bktY.toFixed(1) + 'L' + bx2.toFixed(1) + ' ' + bktY.toFixed(1) + 'L' + bx2.toFixed(1) + ' ' + (bktY + 3.2).toFixed(1) + '"/>';
              out += '<text class="tup" x="' + mid.toFixed(1) + '" y="' + (bktY - 2.2).toFixed(1) + '" text-anchor="middle">' + tupN + '</text>';
            }
          }
        }
      }
    }
    return out;
  }

  // 한 마디 = 손 성부(기둥 위) + 킥 성부(기둥 아래). 킥이 없는 마디(패드 연습)는 킥 성부를 그리지 않는다.
  function barNotation(bar, bx, dx, spb, is128, ySt, ySb, g) {
    var hands = {}, kicks = {}, ii, h;
    for (ii = 0; ii < HAND_INSTS.length; ii++) {
      var inst = HAND_INSTS[ii], hits = bar[inst];
      if (!hits) continue;
      for (h = 0; h < hits.length; h++) { var s = hits[h]; if (!hands[s]) hands[s] = []; hands[s].push(inst); }
    }
    var kh = bar.kick || [];
    for (h = 0; h < kh.length; h++) kicks[kh[h]] = 1;
    var out = voiceSVG(hands, false, bx, dx, spb, is128, ySt, ySb, g);
    if (kh.length) out += voiceSVG(kicks, true, bx, dx, spb, is128, ySt, ySb, g);
    return out;
  }

  // 악센트(>) — 음표·빔 위에 그리는 꺾쇠 (패드 연습)
  function accentSVG(bar, bx, dx, yAcc) {
    var acc = bar.accent; if (!acc || !acc.length) return '';
    var out = '';
    for (var i = 0; i < acc.length; i++) {
      var cx = bx + (acc[i] + 0.5) * dx;
      out += '<path class="acc" d="M' + (cx - 3.2).toFixed(1) + ' ' + (yAcc - 5).toFixed(1) + 'L' + (cx + 3.2).toFixed(1) + ' ' + yAcc.toFixed(1) + 'L' + (cx - 3.2).toFixed(1) + ' ' + (yAcc + 5).toFixed(1) + '"/>';
    }
    return out;
  }

  // 플램(작은 앞타 1개) · 드래그(작은 앞타 2개): 본타 바로 왼쪽에 작은 머리 + 짧은 기둥 + 깃발
  function graceSVG(bar, bx, dx, ySt, g) {
    var out = '';
    var cy = ySt + INSTR.snare.y * g;
    var kinds = ['flam', 'drag'];
    for (var k = 0; k < kinds.length; k++) {
      var list = bar[kinds[k]]; if (!list || !list.length) continue;
      var n = k === 0 ? 1 : 2;
      for (var i = 0; i < list.length; i++) {
        var cx0 = bx + (list[i] + 0.5) * dx;
        for (var j = 0; j < n; j++) {
          var gx = cx0 - 4.6 - (n - 1 - j) * 3.6, stx = gx + 1.7;
          out += '<ellipse class="nt gr" cx="' + gx.toFixed(1) + '" cy="' + cy.toFixed(1) + '" rx="2.0" ry="1.5"/>';
          out += '<line class="stm" x1="' + stx.toFixed(1) + '" y1="' + cy.toFixed(1) + '" x2="' + stx.toFixed(1) + '" y2="' + (cy - 9).toFixed(1) + '"/>';
          out += '<path class="flg" d="M' + stx.toFixed(1) + ' ' + (cy - 9).toFixed(1) + 'C' + (stx + 3.6).toFixed(1) + ' ' + (cy - 7.6).toFixed(1) + ' ' + (stx + 3.8).toFixed(1) + ' ' + (cy - 4.4).toFixed(1) + ' ' + (stx + 2.0).toFixed(1) + ' ' + (cy - 2.4).toFixed(1) + '"/>';
        }
      }
    }
    return out;
  }

  function buildSVG(p) {
    var g = SVG_G, x0 = SVG_X0, x1 = SVG_X1, ySt = SVG_YST, ySb = ySt + 4 * g, H = p.svgH || SVG_H, W = SVG_W;
    var grid = p.grid, perSys = p.perSys, nb = p.bars.length, spb = p.spb;
    var ts = patTS(p), is128 = ts === '12/8';
    var systems = [];
    for (var i = 0; i < nb; i += perSys) {
      var arr = [];
      for (var j = 0; j < perSys && i + j < nb; j++) arr.push(i + j);
      systems.push(arr);
    }
    var out = '<svg viewBox="0 0 ' + W + ' ' + (systems.length * H) + '" role="img" aria-label="' + esc(p.name) + (p.pad ? ' 패드 악보' : ' 드럼 악보') + '">';
    for (var si = 0; si < systems.length; si++) {
      var bars = systems[si], cols = bars.length * grid, dx = (x1 - x0) / cols;
      out += '<g transform="translate(0,' + (si * H) + ')">';
      for (var b = 0; b < bars.length; b++) {
        out += '<text class="mno" x="' + (x0 + b * grid * dx + 1).toFixed(1) + '" y="10">' + (bars[b] + 1) + '</text>';
      }
      for (var k = 0; k < 5; k++) {
        var y = ySt + k * g;
        out += '<line class="stf" x1="' + (x0 - 7) + '" y1="' + y + '" x2="' + (x1 + 5) + '" y2="' + y + '"/>';
      }
      // 퍼커션 클레프(두 기둥) + 박자표(4/4 · 12/8)
      out += '<rect class="nt" x="7.5" y="' + ySt + '" width="2.4" height="' + (4 * g) + '"/>';
      out += '<rect class="nt" x="11.9" y="' + ySt + '" width="2.4" height="' + (4 * g) + '"/>';
      out += '<text class="tsig" x="24.2" y="' + (ySt + 2 * g - 0.6).toFixed(1) + '" text-anchor="middle">' + esc(ts.split('/')[0]) + '</text>';
      out += '<text class="tsig" x="24.2" y="' + (ySt + 4 * g - 0.6).toFixed(1) + '" text-anchor="middle">' + esc(ts.split('/')[1]) + '</text>';
      out += '<line class="bar" x1="' + (x0 - 7) + '" y1="' + ySt + '" x2="' + (x0 - 7) + '" y2="' + ySb + '"/>';
      out += '<line class="bar" x1="' + (x1 + 5) + '" y1="' + ySt + '" x2="' + (x1 + 5) + '" y2="' + ySb + '"/>';
      for (var bb = 1; bb < bars.length; bb++) {
        var bx = x0 + bb * grid * dx;
        out += '<line class="bar" x1="' + bx.toFixed(1) + '" y1="' + ySt + '" x2="' + bx.toFixed(1) + '" y2="' + ySb + '"/>';
      }
      for (var hb = 0; hb < bars.length; hb++) {
        var hx = x0 + hb * grid * dx;
        out += '<rect class="hl" data-bar="' + bars[hb] + '" data-x0="' + hx.toFixed(2) + '" data-dx="' + dx.toFixed(3) + '" x="' + hx.toFixed(2) + '" y="15" width="' + dx.toFixed(2) + '" height="92" rx="3" visibility="hidden"/>';
      }
      for (var b2 = 0; b2 < bars.length; b2++) {
        var bx2 = x0 + b2 * grid * dx, bar2 = p.bars[bars[b2]];
        out += barNotation(bar2, bx2, dx, spb, is128, ySt, ySb, g);
        out += accentSVG(bar2, bx2, dx, ySt - 24);
        out += graceSVG(bar2, bx2, dx, ySt, g);
      }
      for (var lb = 0; lb < bars.length; lb++) {
        for (var st = 0; st < grid; st++) {
          var lab = p.labels[st];
          if (!lab) continue;
          var lx = x0 + (lb * grid + st + 0.5) * dx;
          var beat = BEAT4.indexOf(lab) !== -1;
          out += '<text class="lb' + (beat ? ' beat' : '') + '" x="' + lx.toFixed(1) + '" y="' + (ySb + 41) + '" text-anchor="middle">' + lab + '</text>';
        }
      }
      // 패드 연습: 박자 아래 R/L 스티킹 줄 (대문자=보통·악센트 타, 소문자=작은 탭)
      for (var sb = 0; sb < bars.length; sb++) {
        var stk = p.bars[bars[sb]].stick;
        if (!stk) continue;
        for (var ss = 0; ss < grid; ss++) {
          var ch = stk.charAt(ss);
          if (!ch || ch === '-') continue;
          var sx = x0 + (sb * grid + ss + 0.5) * dx;
          var low = ch !== ch.toUpperCase();
          out += '<text class="stk' + (low ? ' low' : '') + '" x="' + sx.toFixed(1) + '" y="' + (ySb + 58) + '" text-anchor="middle">' + esc(ch.toUpperCase()) + '</text>';
        }
      }
      out += '</g>';
    }
    out += '</svg>';
    return out;
  }

  /* ─────────── 재생 상태 ─────────── */
  var pb = { on: false, key: 'beat8', bpm: 90, metro: false, count: false };
  var sched = { timer: null, raf: null, gain: null, nextTime: 0, stepIdx: 0, countLeft: 0, queue: [] };

  /* ─────────── Web Audio 드럼 신스 ─────────── */
  var audio = { ctx: null, master: null, noise: null };

  function getCtx() {
    if (!audio.ctx) {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) { setNowPat('이 기기에서는 소리를 낼 수 없어요', true); return null; }
      audio.ctx = new AC();
      audio.master = audio.ctx.createGain();
      audio.master.gain.value = 0.85;
      audio.master.connect(audio.ctx.destination);
      var sr = audio.ctx.sampleRate, len = Math.floor(sr * 1.2);
      var buf = audio.ctx.createBuffer(1, len, sr), dd = buf.getChannelData(0);
      for (var i = 0; i < len; i++) dd[i] = Math.random() * 2 - 1;
      audio.noise = buf;
    }
    if (audio.ctx.state === 'suspended') { try { audio.ctx.resume(); } catch (e) {} }
    return audio.ctx;
  }

  function sNoise(c, dest, t, v, dur, ftype, freq, q, peak) {
    var src = c.createBufferSource(); src.buffer = audio.noise; src.loop = true;
    var f = c.createBiquadFilter(); f.type = ftype; f.frequency.value = freq; f.Q.value = q || 0.7;
    var g = c.createGain();
    g.gain.setValueAtTime(peak * v, t);
    g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
    src.connect(f); f.connect(g); g.connect(dest);
    src.start(t, Math.random() * 0.4); src.stop(t + dur + 0.03);
  }
  function sKick(c, d, t, v) {
    var o = c.createOscillator(), g = c.createGain();
    o.type = 'sine';
    o.frequency.setValueAtTime(155, t);
    o.frequency.exponentialRampToValueAtTime(46, t + 0.12);
    g.gain.setValueAtTime(0.0008, t);
    g.gain.exponentialRampToValueAtTime(0.95 * v, t + 0.005);
    g.gain.exponentialRampToValueAtTime(0.0008, t + 0.26);
    o.connect(g); g.connect(d); o.start(t); o.stop(t + 0.28);
    var oc = c.createOscillator(), gc = c.createGain();
    oc.type = 'triangle';
    oc.frequency.setValueAtTime(1100, t);
    oc.frequency.exponentialRampToValueAtTime(320, t + 0.02);
    gc.gain.setValueAtTime(0.22 * v, t);
    gc.gain.exponentialRampToValueAtTime(0.0008, t + 0.03);
    oc.connect(gc); gc.connect(d); oc.start(t); oc.stop(t + 0.04);
  }
  function sSnare(c, d, t, v) {
    sNoise(c, d, t, v, 0.2, 'bandpass', 1900, 0.8, 0.6);
    sNoise(c, d, t, v, 0.11, 'highpass', 5200, 0.6, 0.22);
    var o = c.createOscillator(), g = c.createGain();
    o.type = 'triangle';
    o.frequency.setValueAtTime(190, t);
    o.frequency.exponentialRampToValueAtTime(120, t + 0.08);
    g.gain.setValueAtTime(0.4 * v, t);
    g.gain.exponentialRampToValueAtTime(0.0008, t + 0.12);
    o.connect(g); g.connect(d); o.start(t); o.stop(t + 0.14);
  }
  function sHH(c, d, t, v, open) {
    sNoise(c, d, t, v, open ? 0.3 : 0.05, 'highpass', open ? 6200 : 7600, 0.7, open ? 0.34 : 0.26);
  }
  function sCrash(c, d, t, v) {
    sNoise(c, d, t, v, 1.1, 'highpass', 4000, 0.6, 0.32);
    sNoise(c, d, t, v, 0.6, 'bandpass', 6200, 1.0, 0.2);
  }
  function sTom(c, d, t, v, f0, f1, dur) {
    var o = c.createOscillator(), g = c.createGain();
    o.type = 'sine';
    o.frequency.setValueAtTime(f0, t);
    o.frequency.exponentialRampToValueAtTime(f1, t + dur * 0.85);
    g.gain.setValueAtTime(0.0008, t);
    g.gain.exponentialRampToValueAtTime(0.75 * v, t + 0.004);
    g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
    o.connect(g); g.connect(d); o.start(t); o.stop(t + dur + 0.02);
    sNoise(c, d, t, v, 0.045, 'bandpass', f0 * 2.6, 1.2, 0.12);
  }
  function sRim(c, d, t, v) {
    var o = c.createOscillator(), g = c.createGain();
    o.type = 'triangle';
    o.frequency.setValueAtTime(1250, t);
    o.frequency.exponentialRampToValueAtTime(880, t + 0.02);
    g.gain.setValueAtTime(0.5 * v, t);
    g.gain.exponentialRampToValueAtTime(0.0008, t + 0.05);
    o.connect(g); g.connect(d); o.start(t); o.stop(t + 0.06);
    sNoise(c, d, t, v, 0.028, 'bandpass', 2700, 2.2, 0.34);
  }
  function sClick(c, d, t, v, accent) {
    var o = c.createOscillator(), g = c.createGain();
    o.type = 'square';
    o.frequency.setValueAtTime(accent ? 1760 : 1180, t);
    g.gain.setValueAtTime(0.0008, t);
    g.gain.exponentialRampToValueAtTime((accent ? 0.42 : 0.3) * v, t + 0.002);
    g.gain.exponentialRampToValueAtTime(0.0008, t + 0.04);
    o.connect(g); g.connect(d); o.start(t); o.stop(t + 0.05);
  }
  function playInst(c, inst, t, d, v) {
    var vv = (v == null) ? 1 : v;
    switch (inst) {
      case 'kick': sKick(c, d, t, vv); break;
      case 'snare': sSnare(c, d, t, vv); break;
      case 'ghost': sSnare(c, d, t, 0.3 * vv); break;
      case 'hh': sHH(c, d, t, vv, false); break;
      case 'hhOpen': sHH(c, d, t, vv, true); break;
      case 'crash': sCrash(c, d, t, vv); break;
      case 'rim': sRim(c, d, t, vv); break;
      case 'tomH': sTom(c, d, t, vv, 240, 150, 0.22); break;
      case 'tomM': sTom(c, d, t, vv, 185, 118, 0.26); break;
      case 'tomF': sTom(c, d, t, vv, 135, 84, 0.32); break;
    }
  }

  /* ─────────── 재생기 ─────────── */
  function setNowPat(text, isCount) {
    var np = $('nowPat');
    if (!np) return;
    np.textContent = text;
    if (isCount) np.classList.add('count'); else np.classList.remove('count');
  }
  function patternNameNow() { var p = patByKey(pb.key); return p ? p.name : ''; }

  function clearHighlight() {
    var card = patCard(pb.key);
    if (!card) return;
    var rects = card.querySelectorAll('.hl');
    for (var i = 0; i < rects.length; i++) rects[i].setAttribute('visibility', 'hidden');
  }
  function highlightStep(step) {
    var card = patCard(pb.key), p = patByKey(pb.key);
    if (!card || !p) return;
    var rects = card.querySelectorAll('.hl');
    for (var i = 0; i < rects.length; i++) rects[i].setAttribute('visibility', 'hidden');
    var b = Math.floor(step / p.grid), ls = step % p.grid;
    var r = card.querySelector('.hl[data-bar="' + b + '"]');
    if (r) {
      var x0 = parseFloat(r.getAttribute('data-x0')), dx = parseFloat(r.getAttribute('data-dx'));
      r.setAttribute('x', (x0 + ls * dx).toFixed(2));
      r.setAttribute('visibility', 'visible');
    }
  }

  function scheduleAhead() {
    var c = audio.ctx; if (!c || !pb.on) return;
    var p = patByKey(pb.key); if (!p) return;
    var beatDur = 60 / pb.bpm;
    var total = totalSteps(p);
    while (sched.nextTime < c.currentTime + 0.14) {
      if (sched.countLeft > 0) {
        var beatNo = 5 - sched.countLeft;
        sClick(c, sched.gain, sched.nextTime, 1, beatNo === 1);
        sched.queue.push({ t: sched.nextTime, step: -1, count: beatNo });
        sched.nextTime += beatDur;
        sched.countLeft--;
      } else {
        var s = sched.stepIdx;
        var bar = p.bars[Math.floor(s / p.grid)], local = s % p.grid, t = sched.nextTime;
        // 악센트가 있는 마디(패드 악센트·패러디들)는 악센트 타를 크게, 나머지 스네어 타를 작게
        var accHit = !!(bar.accent && bar.accent.indexOf(local) !== -1);
        var snareV = (bar.accent && bar.accent.length) ? (accHit ? 1.2 : 0.6) : 1;
        for (var ii = 0; ii < INST_ORDER.length; ii++) {
          var inst = INST_ORDER[ii], hits = bar[inst];
          if (hits && hits.indexOf(local) !== -1) playInst(c, inst, t, sched.gain, inst === 'snare' ? snareV : 1);
        }
        if (pb.metro && local % p.spb === 0) sClick(c, sched.gain, t, 0.9, local === 0);
        sched.queue.push({ t: t, step: s });
        sched.nextTime += beatDur / p.spb;
        sched.stepIdx = (s + 1) % total;
      }
    }
  }

  function uiTick() {
    if (!pb.on || !audio.ctx) return;
    var now = audio.ctx.currentTime;
    while (sched.queue.length && sched.queue[0].t <= now + 0.035) {
      var e = sched.queue.shift();
      if (e.step >= 0) { setNowPat(patternNameNow(), false); highlightStep(e.step); }
      else { setNowPat('카운트인 ' + e.count, true); }
    }
    sched.raf = requestAnimationFrame(uiTick);
  }

  function setPlayUI() {
    var use = $('playIco').querySelector('use');
    if (use) use.setAttribute('href', pb.on ? '#glyph-pause' : '#glyph-play');
    $('playLbl').textContent = pb.on ? '정지' : '재생';
    $('playBtn').setAttribute('aria-pressed', pb.on ? 'true' : 'false');
    var tags = document.querySelectorAll('.pat .tag-playing');
    for (var i = 0; i < tags.length; i++) tags[i].hidden = true;
    if (pb.on) {
      var card = patCard(pb.key);
      if (card) { var tg = card.querySelector('.tag-playing'); if (tg) tg.hidden = false; }
    }
  }

  function revealSelectedCard() {
    var card = patCard(pb.key); if (!card) return;
    var stickH = stickyOffset();
    var r = card.getBoundingClientRect();
    if (r.top < stickH + 6 || r.top > window.innerHeight - 120) {
      var top = r.top + window.pageYOffset - stickH - 10;
      window.scrollTo({ top: top < 0 ? 0 : top, behavior: 'smooth' });
    }
  }

  function stopPlay() {
    if (sched.timer) { clearInterval(sched.timer); sched.timer = null; }
    if (sched.raf) { cancelAnimationFrame(sched.raf); sched.raf = null; }
    pb.on = false;
    sched.queue = [];
    if (sched.gain && audio.ctx) {
      try {
        sched.gain.gain.cancelScheduledValues(audio.ctx.currentTime);
        sched.gain.gain.setValueAtTime(0, audio.ctx.currentTime);
        sched.gain.disconnect();
      } catch (e) {}
      sched.gain = null;
    }
    clearHighlight();
    setNowPat(patternNameNow(), false);
    setPlayUI();
  }

  function startPlay() {
    var c = getCtx();
    if (!c) return;
    stopPlay();
    var p = patByKey(pb.key); if (!p) return;
    sched.gain = c.createGain();
    sched.gain.gain.value = 1;
    sched.gain.connect(audio.master);
    pb.on = true;
    sched.queue = [];
    sched.stepIdx = 0;
    sched.countLeft = pb.count ? 4 : 0;
    sched.nextTime = c.currentTime + 0.09;
    sched.timer = setInterval(scheduleAhead, 25);
    scheduleAhead();
    sched.raf = requestAnimationFrame(uiTick);
    setPlayUI();
    revealSelectedCard();
  }

  function setBpm(v) {
    v = Math.round(Number(v));
    if (isNaN(v)) v = 90;
    if (v < 50) v = 50;
    if (v > 180) v = 180;
    pb.bpm = v;
    $('bpmNum').textContent = v;
    $('bpmRange').value = v;
  }

  function selectPattern(key, opts) {
    var p = patByKey(key); if (!p) return;
    var changed = pb.key !== key;
    pb.key = key;
    var hasSongBpm = !!(opts && opts.bpm && Number(opts.bpm) >= 50 && Number(opts.bpm) <= 180);
    if (hasSongBpm) setBpm(opts.bpm);
    else if (changed) setBpm(p.bpm);
    var cards = document.querySelectorAll('.pat');
    for (var i = 0; i < cards.length; i++) {
      cards[i].setAttribute('aria-pressed', cards[i].getAttribute('data-key') === key ? 'true' : 'false');
    }
    setNowPat(p.name, false);
    if (pb.on) { stopPlay(); startPlay(); }
    if (opts && opts.reveal) {
      showArea('practice');
      showTab(p.pad ? 'tabPad' : (p.fill ? 'tabFill' : 'tab1'));
      window.scrollTo(0, 0);
      var card = patCard(key);
      if (card) {
        var top = card.getBoundingClientRect().top + window.pageYOffset - stickyOffset() - 10;
        window.scrollTo({ top: top < 0 ? 0 : top, behavior: 'auto' });
      }
    }
  }

  function buildPatternCards() {
    var host = $('pats'), html = '';
    for (var i = 0; i < PATS.length; i++) {
      var p = PATS[i];
      html += '<button class="pat" type="button" data-key="' + p.key + '" aria-pressed="' + (p.key === pb.key ? 'true' : 'false') + '">' +
        '<div class="phead"><span class="pno">' + pad2(i + 1) + '</span><span class="pname">' + esc(p.name) + '</span><span class="psub">' + esc(p.sub) + '</span><span class="tag-playing" hidden>재생 중</span></div>' +
        '<div class="score">' + buildSVG(p) + '</div>' +
        '<p class="pdesc">' + esc(p.desc) + '</p>' +
        '</button>';
    }
    host.innerHTML = html;
  }

  /* ─────────── 필인 연습: 카드 그리기 · 난이도 칩 ─────────── */
  var fFill = { lv: 'all' };

  function buildFillCards() {
    var host = $('patsFill'), html = '';
    for (var i = 0; i < FILLS.length; i++) {
      var f = FILLS[i], lv = FILL_LEVELS[f.level] || '';
      html += '<button class="pat fpat" type="button" data-key="' + f.key + '" data-lv="' + f.level + '" aria-pressed="' + (f.key === pb.key ? 'true' : 'false') + '">' +
        '<div class="phead"><span class="pno">' + pad2(i + 1) + '</span><span class="flv ' + f.level + '">' + lv + '</span><span class="pname">' + esc(f.name) + '</span><span class="psub">' + esc(f.sub) + '</span><span class="tag-playing" hidden>재생 중</span></div>' +
        '<div class="score">' + buildSVG(f) + '</div>' +
        '<p class="pstk"><b>스티킹</b> ' + esc(f.sticking) + '</p>' +
        '<p class="pdesc">' + esc(f.desc) + '</p>' +
        '</button>';
    }
    host.innerHTML = html;
    var fc = $('fillCount');
    if (fc) fc.textContent = FILLS.length + '패턴';
  }

  function firstVisiblePatternKey(hostId) {
    var cards = document.querySelectorAll('#' + hostId + ' .pat');
    for (var i = 0; i < cards.length; i++) if (!cards[i].hidden) return cards[i].getAttribute('data-key');
    return null;
  }

  function applyFillFilter() {
    var cards = document.querySelectorAll('#patsFill .pat');
    var shown = 0;
    for (var i = 0; i < cards.length; i++) {
      var ok = fFill.lv === 'all' || cards[i].getAttribute('data-lv') === fFill.lv;
      cards[i].hidden = !ok;
      if (ok) shown++;
    }
    $('fillEmpty').hidden = shown !== 0;
    // 보고 있는 카드가 필터 밖으로 사라지면 그 카드를 선택해 둔다 (플레이 중이면 새 패턴으로 이어 재생)
    var cur = patByKey(pb.key);
    if (cur && cur.fill) {
      var curCard = patCard(pb.key);
      if (curCard && curCard.hidden && shown > 0) selectPattern(firstVisiblePatternKey('patsFill'));
    }
  }

  /* ─────────── 패드 연습: 카드 그리기 · 분류 칩 (2026-12-30) ─────────── */
  var fPad = { cat: 'all' };

  function buildPadCards() {
    var host = $('patsPad'), html = '';
    for (var i = 0; i < PADS.length; i++) {
      var d = PADS[i], tg = PAD_CAT_TAG[d.cat] || ['', ''];
      html += '<button class="pat ppat" type="button" data-key="' + d.key + '" data-padcat="' + d.cat + '" aria-pressed="' + (d.key === pb.key ? 'true' : 'false') + '">' +
        '<div class="phead"><span class="pno">' + pad2(i + 1) + '</span><span class="flv ' + tg[1] + '">' + esc(tg[0]) + '</span><span class="pname">' + esc(d.name) + '</span><span class="psub">' + esc(d.sub) + '</span><span class="tag-playing" hidden>재생 중</span></div>' +
        '<div class="score">' + buildSVG(d) + '</div>' +
        '<p class="pstk"><b>스티킹</b> ' + esc(d.sticking) + '</p>' +
        '<p class="pdesc">' + esc(d.desc) + '</p>' +
        '</button>';
    }
    host.innerHTML = html;
    var pc = $('padCount');
    if (pc) pc.textContent = PADS.length + '패턴';
    applyPadFilter();
  }

  function applyPadFilter() {
    var cards = document.querySelectorAll('#patsPad .pat');
    var shown = 0;
    for (var i = 0; i < cards.length; i++) {
      var ok = fPad.cat === 'all' || cards[i].getAttribute('data-padcat') === fPad.cat;
      cards[i].hidden = !ok;
      if (ok) shown++;
    }
    $('padEmpty').hidden = shown !== 0;
    // 보고 있는 카드가 분류 밖으로 사라지면 그 카드를 선택해 둔다 (플레이 중이면 새 패턴으로 이어 재생)
    var cur = patByKey(pb.key);
    if (cur && cur.pad) {
      var curCard = patCard(pb.key);
      if (curCard && curCard.hidden && shown > 0) selectPattern(firstVisiblePatternKey('patsPad'));
    }
  }

  /* ─────────── 패드 연습 참고 영상: Sight Read Drums 쇼츠 (실제 <a href> 링크 + 주소 복사 · 2026-12-30) ─────────── */
  var PAD_REF_URL = 'https://youtu.be/47adS7JIj4c';
  function padRefResetCopy() { var b = $('padRefCopy'); if (b) b.textContent = '유튜브 주소 복사'; }
  function copyPadRef() {
    var btn = $('padRefCopy');
    copyTextToClipboard(PAD_REF_URL, function () {
      btn.textContent = '복사했어요';
      setTimeout(padRefResetCopy, 1600);
    }, function () {
      btn.textContent = '주소는 youtu.be/47adS7JIj4c';
      setTimeout(padRefResetCopy, 2600);
    });
  }

  /* ─────────── 패드 연습 유튜브 영상 196편 (pad-data.js · 2026-12-30 저녁) ───────────
     · 행 제목이 실제 <a href="https://youtu.be/{id}" target="_blank" rel="noopener"> — 한 번 누르면 유튜브로 바로 열린다.
     · 기본 정렬: 추천 워크아웃(exact_workout) → 따라치기(playalong_rudiment) → 레슨(structured_lesson), 같은 등급은 원래 순서.
     · 상태(연습 중/완곡): localStorage 'pad_<videoId>' = 'doing' | 'done' (곡의 pst_<id>와 섞지 않는다). */
  var PV_GRADE_ORDER = { exact_workout: 0, playalong_rudiment: 1, structured_lesson: 2 };
  var PV_GRADE_LABEL = { exact_workout: '추천 워크아웃', playalong_rudiment: '따라치기', structured_lesson: '레슨' };
  var PV_PAGE = 30;
  var PV_ALL = [], PV_BY_ID = {};
  var fPv = { grade: 'all', lang: 'all', cat: 'all', q: '', limit: PV_PAGE };

  function padStatusOf(vid) { var v = lsGet('pad_' + vid); return (v === 'doing' || v === 'done') ? v : ''; }
  function setPadStatus(vid, st) {
    if (!vid) return;
    var cur = padStatusOf(vid), nv = (st && cur !== st) ? st : '';
    if (nv) lsSet('pad_' + vid, nv); else lsDel('pad_' + vid);
    refreshPadStatusUI();
  }
  function refreshPadStatusUI() {
    var rows = document.querySelectorAll('#pvList .pvrow');
    for (var i = 0; i < rows.length; i++) {
      var st = padStatusOf(rows[i].getAttribute('data-pv-vid'));
      var btns = rows[i].querySelectorAll('.st');
      for (var j = 0; j < btns.length; j++) btns[j].setAttribute('aria-pressed', btns[j].getAttribute('data-st') === st ? 'true' : 'false');
    }
  }

  function loadPadVideos() {
    var raw = (typeof window.JDRUM_PAD_VIDEOS !== 'undefined' && window.JDRUM_PAD_VIDEOS) || [];
    PV_ALL = []; PV_BY_ID = {};
    for (var i = 0; i < raw.length; i++) {
      var v = raw[i]; if (!v || !v.id) continue;
      var lang = String(v.lang || 'EN').toUpperCase();
      var grp = (lang === 'KO' || lang === 'EN' || lang === 'JA') ? lang : 'OTHER';
      var it = {
        id: v.id, title: String(v.title || ''), channel: String(v.channel || ''), lang: lang, grp: grp,
        shorts: !!v.shorts, dur: String(v.dur || ''), grade: String(v.grade || ''), cat: String(v.cat || ''),
        bpm: String(v.bpm || ''), nv: !!v.nv, sv: !!v.sv, bv: !!v.bv,
        hay: (String(v.title || '') + ' ' + String(v.channel || '')).toLowerCase(), idx: i
      };
      PV_ALL.push(it);
    }
    PV_ALL.sort(function (a, b) {
      var ga = PV_GRADE_ORDER[a.grade] == null ? 9 : PV_GRADE_ORDER[a.grade];
      var gb = PV_GRADE_ORDER[b.grade] == null ? 9 : PV_GRADE_ORDER[b.grade];
      return ga !== gb ? ga - gb : (a.idx - b.idx);
    });
    for (var k = 0; k < PV_ALL.length; k++) PV_BY_ID[PV_ALL[k].id] = PV_ALL[k];
    return PV_ALL.length;
  }
  function padVidById(vid) { return PV_BY_ID[vid] || null; }

  function padVideosFiltered() {
    var q = fPv.q, out = [];
    for (var i = 0; i < PV_ALL.length; i++) {
      var v = PV_ALL[i];
      if (fPv.grade !== 'all' && v.grade !== fPv.grade) continue;
      if (fPv.lang !== 'all' && v.grp !== fPv.lang) continue;
      if (fPv.cat !== 'all' && v.cat !== fPv.cat) continue;
      if (q.trim() && !searchMatch(v.hay, q)) continue;
      out.push(v);
    }
    return out;
  }

  function pdfReqBtnHTML(vid, title, artist) {
    if (window.JDRUM_SCORES && window.JDRUM_SCORES[vid]) {
      // build_pwa.py 가 정적 버튼 수를 세므로 완료 버튼 클래스 문자열을 둘로 나눠 만든다
      var adone = title + ' 드럼악보 무료 맛보기 바로 보기';
      return '<button class="chip pdf ' + 'on smp" type="button" data-pdf="sample" data-score-open="' + esc(vid) + '" aria-label="' + esc(adone) + '"><span class="cl1">무료 </span><span class="cl2">맛보기</span></button>';
    }
    if (window.JDRUM_LOCKED && window.JDRUM_LOCKED[vid]) {
      // 기성곡 검수 완료곡(2027-01-01 81/81) — 악보 이미지 대신 레슨·회원 안내 모달만
      var alock = title + ' 드럼악보 레슨·회원 전용 안내 보기';
      return '<button class="chip pdf ' + 'lock" type="button" data-pdf="locked" data-member-gate="' + esc(vid) + '" aria-label="' + esc(alock) + '"><span class="cl1">🔒 레슨·</span><span class="cl2">회원 전용</span></button>';
    }
    var aria = title + ' 드럼악보 PDF 채보 요청 — 요청 문구 복사';
    return '<button class="chip pdf req" type="button" data-pdf="req" data-vid="' + esc(vid) + '" data-t="' + esc(title) + '" data-a="' + esc(artist) + '" aria-label="' + esc(aria) + '">PDF</button>';
  }

  function padRowHTML(v) {
    var durTxt = v.dur ? v.dur : (v.shorts ? 'Shorts' : '');
    var st = padStatusOf(v.id);
    var bads = '';
    if (v.nv) bads += '<span class="pvb pv-n">악보</span>';
    if (v.sv) bads += '<span class="pvb pv-s">R/L</span>';
    if (v.bv) bads += '<span class="pvb pv-b">BPM</span>';
    if (v.bpm) bads += '<span class="pvb pv-h">♩ ' + esc(v.bpm) + '</span>';
    return '<li class="pvrow" data-id="pad_' + esc(v.id) + '" data-pv-vid="' + esc(v.id) + '" data-pv-grade="' + esc(v.grade) + '" data-pv-lang="' + esc(v.grp) + '" data-pv-cat="' + esc(v.cat) + '">' +
      '<a class="hit pvh" href="https://youtu.be/' + esc(v.id) + '" target="_blank" rel="noopener" aria-label="' + esc(v.title + ' — ' + v.channel + ', 유튜브에서 열기') + '">' +
      '<span class="stitle pvtitle">' + esc(v.title) + '</span>' +
      '<span class="smeta pvmeta"><span class="pvgrade">' + esc(PV_GRADE_LABEL[v.grade] || v.grade) + '</span>' +
      '<span class="pvlang l-' + esc(v.lang) + '">' + esc(v.lang) + '</span>' +
      '<span class="pvchan">' + esc(v.channel) + '</span>' +
      (durTxt ? '<span class="pvdur">' + esc(durTxt) + '</span>' : '') + '</span>' +
      '</a>' +
      '<div class="pvfoot"><span class="pvbads">' + bads + '</span>' +
      '<span class="pvst">' +
      '<button class="chip st" type="button" data-st="doing" aria-pressed="' + (st === 'doing' ? 'true' : 'false') + '" aria-label="' + esc(v.title + ' 연습 중으로 표시') + '">연습 중</button>' +
      '<button class="chip st" type="button" data-st="done" aria-pressed="' + (st === 'done' ? 'true' : 'false') + '" aria-label="' + esc(v.title + ' 완곡으로 표시') + '">완곡</button>' +
      pdfReqBtnHTML(v.id, v.title, v.channel) +
      '</span></div></li>';
  }

  function renderPadVideos() {
    var host = $('pvList'); if (!host) return;
    var list = padVideosFiltered();
    var show = list.slice(0, fPv.limit);
    var html = '';
    for (var i = 0; i < show.length; i++) html += padRowHTML(show[i]);
    host.innerHTML = html;
    var allOff = fPv.grade === 'all' && fPv.lang === 'all' && fPv.cat === 'all' && !fPv.q.trim();
    var head = allOff ? ('전체 ' + PV_ALL.length + '편') : ('조건에 맞는 ' + list.length + '편');
    $('pvCount').textContent = head + (show.length < list.length ? ' · ' + show.length + '편 보기' : '');
    $('pvMore').hidden = show.length >= list.length;
    $('pvEmpty').hidden = list.length !== 0;
  }

  function parseDurText(t) {
    var m = String(t || '').match(/^(\d+):(\d{2})(?::(\d{2}))?$/); if (!m) return 0;
    return m[3] ? (+m[1] * 3600 + +m[2] * 60 + +m[3]) : (+m[1] * 60 + +m[2]);
  }

  /* ─────────── 영역: JDrum 연습실 / JDrum 아카이브 ─────────── */
  var AREAS = ['practice', 'archive'];
  var AREA_SEC = { practice: 'areaPractice', archive: 'areaArchive' };
  var TABS = ['tabPad', 'tab1', 'tabFill', 'tabTuner', 'tab2', 'tab3'];

  function showArea(id) {
    if (AREAS.indexOf(id) === -1) id = 'practice';
    for (var i = 0; i < AREAS.length; i++) {
      var on = AREAS[i] === id;
      var sec = $(AREA_SEC[AREAS[i]]);
      var btn = document.querySelector('.area[data-area="' + AREAS[i] + '"]');
      if (sec) sec.hidden = !on;
      if (btn) { btn.setAttribute('aria-selected', on ? 'true' : 'false'); btn.tabIndex = on ? 0 : -1; }
    }
    if (id !== 'practice' && pb.on) stopPlay();
    if (id !== 'practice' && tuner.micOn) stopTunerMic();
    ssSet('jdrum_area', id);
  }

  function showTab(id) {
    if (TABS.indexOf(id) === -1) id = 'tab1';
    for (var i = 0; i < TABS.length; i++) {
      var on = TABS[i] === id;
      var sec = $(TABS[i]);
      var btn = document.querySelector('.tab[data-tab="' + TABS[i] + '"]');
      if (sec) sec.hidden = !on;
      if (btn) { btn.setAttribute('aria-selected', on ? 'true' : 'false'); btn.tabIndex = on ? 0 : -1; }
    }
    $('player').hidden = (id !== 'tabPad' && id !== 'tab1' && id !== 'tabFill');
    if (id !== 'tabPad' && id !== 'tab1' && id !== 'tabFill' && pb.on) stopPlay();
    if (id !== 'tabTuner' && tuner.micOn) stopTunerMic();
    ssSet('abcdrum_tab', id);
    // 탭에 맞는 패턴을 하나 골라 둔다: 패드 ↔ 리듬 ↔ 필인을 오갈 때 선택·플레이어가 그 탭의 패턴을 가리키게
    if (id === 'tabPad' || id === 'tab1' || id === 'tabFill') {
      var cur = patByKey(pb.key);
      var mismatch = !cur || (id === 'tabPad' ? !cur.pad : (id === 'tabFill' ? !cur.fill : (!!cur.pad || !!cur.fill)));
      if (mismatch) {
        var firstKey = firstVisiblePatternKey(id === 'tabPad' ? 'patsPad' : (id === 'tabFill' ? 'patsFill' : 'pats'));
        if (firstKey) selectPattern(firstKey);
      }
    }
  }

  function updateAreaHeight() {
    var nav = document.querySelector('.areanav');
    if (!nav) return;
    document.documentElement.style.setProperty('--areah', nav.offsetHeight + 'px');
  }

  function stickyOffset() {
    var stick = document.querySelector('.stick');
    var nav = document.querySelector('.areanav');
    return (stick ? stick.offsetHeight : 0) + (nav ? nav.offsetHeight : 0);
  }

  /* ─────────── 곡 정보 (ABC 643곡 + 오늘의 아카이브 + 6개 채널 롱폼 5,648편) ─────────── */
  var SONGINFO = {};
  function buildSongInfo() {
    var rows = document.querySelectorAll('#vlist .row');
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i], id = r.getAttribute('data-id');
      SONGINFO[id] = {
        id: id,
        title: r.getAttribute('data-title') || '',
        artist: r.getAttribute('data-artist') || '',
        genre: r.getAttribute('data-g') || '',
        dur: parseInt(r.getAttribute('data-d'), 10) || 0,
        url: 'https://youtu.be/' + id,
        rank: parseInt(r.getAttribute('data-r'), 10) || 0,
        vol: r.getAttribute('data-vol') || '',
        rk: '',
        ad: '',
        bpm: null,
        added: false,
        pdf: r.getAttribute('data-pdf') === 'sample'
      };
    }
    var arc = window.ABDRUM_SONGS || [];
    for (var j = 0; j < arc.length; j++) {
      var s = arc[j];
      if (!SONGINFO[s.id]) SONGINFO[s.id] = { id: s.id, title: s.title, artist: s.artist, genre: s.genre, dur: s.dur || 0, url: s.url, rank: 0, vol: '', rk: s.rhythm_key || '', ad: s.added_date || '', bpm: s.bpm_est || null, added: true, pdf: false };
      else {
        SONGINFO[s.id].rk = s.rhythm_key || SONGINFO[s.id].rk;
        SONGINFO[s.id].ad = s.added_date || SONGINFO[s.id].ad;
        SONGINFO[s.id].bpm = s.bpm_est || SONGINFO[s.id].bpm || null;
        SONGINFO[s.id].added = !!SONGINFO[s.id].ad;
      }
    }
    // 6개 채널 롱폼 5,648편: id = ch_<videoId> · 실제 유튜브 주소 https://youtu.be/<videoId>
    var full = window.JDRUM_CHANNELS_FULL || { channels: [] };
    var chans = full.channels || [];
    for (var c = 0; c < chans.length; c++) {
      var cd = chans[c], def = CH_BY_KEY[cd.key];
      if (!def) continue;
      var vids = cd.videos || [];
      for (var v = 0; v < vids.length; v++) {
        var vd = vids[v], cid = 'ch_' + vd.id;
        SONGINFO[cid] = {
          id: cid, title: vd.t || '', artist: def.short, genre: cd.category_label || '', dur: parseDurStr(vd.d),
          url: 'https://youtu.be/' + vd.id, rank: 0, vol: '', rk: '', ad: '', bpm: null, added: false, pdf: false,
          ch: cd.key, chName: def.name, vid: vd.id
        };
      }
    }
  }

  // 연습 상태 키: ABC 643곡·오늘의 아카이브는 pst_<id>, 채널 영상은 ch_<videoId> (기존 ch_<채널>_<번호>는 init에서 이관)
  function statusKeyOf(id) { return String(id).indexOf('ch_') === 0 ? String(id) : 'pst_' + id; }
  function getStatus(id) { var v = lsGet(statusKeyOf(id)); return (v === 'doing' || v === 'done') ? v : ''; }
  function setStatus(id, st) {
    var cur = getStatus(id);
    var nv = (st && cur !== st) ? st : '';
    var key = statusKeyOf(id);
    if (nv) lsSet(key, nv); else lsDel(key);
    refreshStatusUI();
    refreshSummary();
    applyAll({ keepPage: true });
  }

  /* ─────────── 오늘의 아카이브 (연습실 탭2) ─────────── */
  var fArc = { q: '', g: 'all', st: 'all', date: 'latest' };
  var ARC_LATEST = '';

  function latestAddedDate() {
    var cards = document.querySelectorAll('#arcList .song'), d = '';
    for (var i = 0; i < cards.length; i++) {
      var a = cards[i].getAttribute('data-added') || '';
      if (a > d) d = a;
    }
    return d;
  }

  function applyArc() {
    var cards = document.querySelectorAll('#arcList .song');
    var q = fArc.q;
    var shown = 0;
    for (var i = 0; i < cards.length; i++) {
      var c = cards[i], id = c.getAttribute('data-id');
      var ok = true;
      if (fArc.date === 'latest' && c.getAttribute('data-added') !== ARC_LATEST) ok = false;
      if (ok && fArc.g !== 'all' && c.getAttribute('data-genre') !== fArc.g) ok = false;
      if (ok && fArc.st !== 'all' && getStatus(id) !== fArc.st) ok = false;
      if (ok && q.trim() && !searchMatch(c.getAttribute('data-search') || '', q)) ok = false;
      c.hidden = !ok;
      if (ok) shown++;
    }
    $('arcCount').textContent = '오늘의 아카이브 ' + cards.length + '곡 중 ' + shown + '곡 보기';
    $('arcEmpty').hidden = shown !== 0;
  }

  /* ─────────── JDrum 아카이브: 3단계 계층 (큰 분류 → 채널 → 세부 필터 · 50곡씩 더 보기) ─────────── */
  var PAGE_SIZE = 50;
  var fAll = { cat: 'all', ch: 'all', q: '', g: 'all', st: 'all', vol: 'all', page: 1 };
  var CH_DEF = [
    { key: 'abcdrum', name: 'ABC채널', short: 'ABC채널', handle: '@abcdrum', cat: 'cover' },
    { key: 'boogie', name: '부기드럼채널', short: '부기드럼', handle: '@BoogieDrum', cat: 'cover' },
    { key: 'atthedrum', name: '앳더드럼채널', short: '앳더드럼', handle: '@atthedrum', cat: 'cover' },
    { key: 'seyougdrum', name: '세영드럼채널', short: '세영드럼', handle: '@seyougdrum', cat: 'cover' },
    { key: 'alyeodrum', name: '알려드럼채널', short: '알려드럼', handle: '@DRUM-KOREA', cat: 'cover' },
    { key: 'incheondrum', name: '인천쉬운드럼K뮤직', short: '인천쉬운드럼', handle: '@인천쉬운드럼', cat: 'easy' },
    { key: 'rladudaks', name: '드럼을부탁해 김영만', short: '드럼을부탁해', handle: '@rladudaks', cat: 'ccm' }
  ];
  var CH_BY_KEY = {};
  for (var _ci = 0; _ci < CH_DEF.length; _ci++) CH_BY_KEY[CH_DEF[_ci].key] = CH_DEF[_ci];
  var COVER_CHANNELS = ['abcdrum', 'boogie', 'atthedrum', 'seyougdrum', 'alyeodrum'];
  var EASY_CHANNELS = ['incheondrum'];
  var CCM_CHANNELS = ['rladudaks'];
  var ALL_CHANNELS = ['abcdrum', 'boogie', 'atthedrum', 'seyougdrum', 'alyeodrum', 'incheondrum', 'rladudaks'];
  // 2027-01-01 가요 / 팝·록 탭 분리: 가요·팝·밴드(3,630곡)를 곡 단위로 나눈 기준
  //   · 팝·록 = ABC는 genre가 팝·록(팝/록/Pop/Rock)인 곡 + 나머지 4채널은 곡 제목에 한글([가-힣])이 없는 곡(영문 곡명)
  //   · 가요   = 그 외 전부 (가요 + 팝·록 === 3,630)
  var SPLIT_CHANNELS = ['boogie', 'atthedrum', 'seyougdrum', 'alyeodrum'];
  var CAT_SPLIT = { gayo: true, pop: true };
  var CAT_LABEL = { all: '전체 채널', gayo: '가요', pop: '팝·록', easy: '쉬운 드럼·트로트', ccm: 'CCM·찬양' };
  var HANGUL_RE = /[가-힣]/;
  var POPGENRE_RE = /(팝|록|pop|rock)/i;
  var ABC_ITEMS = [];
  var CH_ITEMS = {};
  var FILTERED = [];

  function isCoverCat(cat) { return cat === 'gayo' || cat === 'pop'; }
  function isPopGenre(g) { return POPGENRE_RE.test(String(g || '')); }
  function itemInSplit(it, cat) { return cat === 'pop' ? !!it.pop : (cat === 'gayo' ? !it.pop : true); }
  // 해당 채널(들)에서 이 탭(가요/팝·록)에 속하는 곡 수
  function splitCount(keys, cat) {
    var n = 0;
    for (var i = 0; i < keys.length; i++) {
      var key = keys[i], list = key === 'abcdrum' ? ABC_ITEMS : (CH_ITEMS[key] || []);
      for (var j = 0; j < list.length; j++) if (itemInSplit(list[j], cat)) n++;
    }
    return n;
  }

  function fmtNum(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function parseDurStr(d) {
    if (!d) return 0;
    var p = String(d).split(':');
    var nums = [];
    for (var i = 0; i < p.length; i++) { var v = parseInt(p[i], 10); if (isNaN(v)) return 0; nums.push(v); }
    if (nums.length === 2) return nums[0] * 60 + nums[1];
    if (nums.length === 3) return nums[0] * 3600 + nums[1] * 60 + nums[2];
    return 0;
  }
  function chCount(key) {
    if (key === 'abcdrum') return ABC_ITEMS.length;
    return (CH_ITEMS[key] || []).length;
  }

  function initChannelItems() {
    // 1) ABC 643곡: 정적 #vlist 행(전부 실제 <a href> 유튜브 직링크)을 그대로 아이템으로 감싼다 (이동식 풀)
    ABC_ITEMS = [];
    var pool = $('vlist');
    var lis = pool ? pool.querySelectorAll('li.row') : [];
    for (var i = 0; i < lis.length; i++) {
      var li = lis[i];
      ABC_ITEMS.push({
        type: 'abc',
        id: li.getAttribute('data-id') || '',
        li: li,
        rank: parseInt(li.getAttribute('data-r'), 10) || (i + 1),
        title: li.getAttribute('data-title') || '',
        q: ((li.getAttribute('data-q') || '') + ' abc채널 abcdrum 커버').toLowerCase(),
        g: li.getAttribute('data-g') || '',
        vol: li.getAttribute('data-vol') || '',
        dur: parseInt(li.getAttribute('data-d'), 10) || 0,
        pop: isPopGenre(li.getAttribute('data-g'))
      });
    }
    // 2) 6개 채널 롱폼 5,648편: channels-data.js (window.JDRUM_CHANNELS_FULL)
    CH_ITEMS = {};
    var full = window.JDRUM_CHANNELS_FULL || { channels: [] };
    var chans = full.channels || [];
    for (var c = 0; c < chans.length; c++) {
      var cd = chans[c], def = CH_BY_KEY[cd.key];
      if (!def) continue;
      var arr = [], vids = cd.videos || [];
      var extra = (def.name + ' ' + def.short + ' ' + (cd.name || '') + ' ' + (cd.handle || '') + ' ' + (cd.category_label || '') + ' ' + cd.key).toLowerCase();
      for (var j = 0; j < vids.length; j++) {
        var v = vids[j];
        arr.push({
          type: 'ch',
          ch: cd.key,
          vid: v.id,
          id: 'ch_' + v.id,
          rank: j + 1,
          title: v.t || '',
          durStr: v.d || '',
          dur: parseDurStr(v.d),
          q: ((v.t || '') + ' ' + extra).toLowerCase(),
          // 4채널(부기·앳더·세영·알려드럼)만 가요/팝·록 분류 대상 — 제목에 한글이 없으면 영문 곡명(팝·록)
          pop: SPLIT_CHANNELS.indexOf(cd.key) !== -1 && !HANGUL_RE.test(v.t || '')
        });
      }
      CH_ITEMS[cd.key] = arr;
    }
  }

  // 기존 인기 채널 최신 영상 8곡의 연습 상태(ch_<채널>_<번호>)를 새 ID 키(ch_<videoId>)로 이관 (기존 키는 지우지 않음)
  function migrateOldChannelKeys() {
    var map = { boogie: 'boogie', atthedrum: 'atthedrum', seyoung: 'seyougdrum', kimyoungman: 'rladudaks' };
    for (var ok in map) {
      if (!Object.prototype.hasOwnProperty.call(map, ok)) continue;
      var nk = map[ok], list = CH_ITEMS[nk] || [];
      for (var i = 0; i < 8 && i < list.length; i++) {
        var ov = lsGet('ch_' + ok + '_' + (i + 1));
        if (ov === 'doing' || ov === 'done') {
          var nkey = 'ch_' + list[i].vid;
          if (!lsGet(nkey)) lsSet(nkey, ov);
        }
      }
    }
  }

  function chipLabelOf(key) {
    var el = document.querySelector('#chChips .chip[data-ch="' + key + '"]');
    if (el) return el.textContent.trim();
    var d = CH_BY_KEY[key];
    return d ? (d.name + '(' + chCount(key) + '곡)') : key;
  }

  function sumCount(keys) {
    var t = 0;
    for (var i = 0; i < keys.length; i++) t += chCount(keys[i]);
    return t;
  }

  function scopeInfo() {
    var cat = fAll.cat;
    if (fAll.ch !== 'all') {
      var d = CH_BY_KEY[fAll.ch];
      var nm = d ? d.name : fAll.ch;
      if (isCoverCat(cat)) return { label: CAT_LABEL[cat] + ' · ' + nm, total: splitCount([fAll.ch], cat) };
      return { label: nm, total: chCount(fAll.ch) };
    }
    if (isCoverCat(cat)) return { label: CAT_LABEL[cat], total: splitCount(COVER_CHANNELS, cat) };
    if (cat === 'easy') return { label: '쉬운 드럼·트로트', total: sumCount(EASY_CHANNELS) };
    if (cat === 'ccm') return { label: 'CCM·찬양', total: sumCount(CCM_CHANNELS) };
    return { label: '전체 채널', total: sumCount(ALL_CHANNELS) };
  }

  function computeFiltered() {
    var cat = fAll.cat, ch = fAll.ch;
    if (cat === 'yt') return [];
    var keys;
    if (ch !== 'all') keys = [ch];
    else if (isCoverCat(cat)) keys = COVER_CHANNELS;
    else if (cat === 'easy') keys = EASY_CHANNELS;
    else if (cat === 'ccm') keys = CCM_CHANNELS;
    else keys = ALL_CHANNELS;
    var split = isCoverCat(cat) ? cat : '';
    var q = fAll.q;
    var out = [];
    for (var k = 0; k < keys.length; k++) {
      var key = keys[k];
      var list = key === 'abcdrum' ? ABC_ITEMS : (CH_ITEMS[key] || []);
      for (var i = 0; i < list.length; i++) {
        var it = list[i];
        // 가요 / 팝·록 탭: 그 탭에 속하는 곡만 (채널을 골라도 탭 안에서 거른다)
        if (split && !itemInSplit(it, split)) continue;
        if (key === 'abcdrum' && ch === 'abcdrum') {
          if (fAll.vol !== 'all' && it.vol !== fAll.vol) continue;
          if (fAll.g !== 'all' && it.g !== fAll.g) continue;
        }
        if (q.trim() && !searchMatch(it.q, q)) continue;
        out.push(it);
      }
    }
    return out;
  }

  function chRowHTML(it) {
    var def = CH_BY_KEY[it.ch] || {};
    var st = getStatus(it.id);
    var meta = esc(def.short || def.name || it.ch) + ' · ' + esc(it.durStr || fmtDur(it.dur));
    var aria = it.title + ' — ' + (def.short || '') + ' (유튜브에서 열기)';
    return '<li class="row chrow" data-id="' + esc(it.id) + '" data-ch="' + esc(it.ch) + '" data-vid="' + esc(it.vid) + '" data-title="' + esc(it.title) + '" data-pdf="none">' +
      '<span class="rank">' + it.rank + '</span>' +
      '<a class="hit" href="https://youtu.be/' + esc(it.vid) + '" target="_blank" rel="noopener" aria-label="' + esc(aria) + '">' +
      '<span class="stitle">' + esc(it.title) + '</span><span class="smeta">' + meta + '</span></a>' +
      '<button class="chip st" type="button" data-st="doing" aria-pressed="' + (st === 'doing' ? 'true' : 'false') + '" aria-label="' + esc(it.title + ' 연습 중으로 표시') + '">연습 중</button>' +
      '<button class="chip st" type="button" data-st="done" aria-pressed="' + (st === 'done' ? 'true' : 'false') + '" aria-label="' + esc(it.title + ' 완곡으로 표시') + '">완곡</button>' +
      pdfReqBtnHTML(it.vid, it.title, def.name || def.short || it.ch) +
      '</li>';
  }

  // 현재 페이지(50곡씩)만 DOM에 그린다. ABC 정적 행은 #vlist(풀)와 #pageList 사이를 옮겨 다닌다.
  // 필터가 바뀌면 처음부터 다시(reset), '더 보기'면 새 페이지 50곡만 덧붙인다(전체 다시 그리지 않음).
  var RENDERED = 0;
  function renderPage(reset) {
    var host = $('pageList'), pool = $('vlist');
    if (!host || !pool) return;
    if (reset) {
      var existing = host.querySelectorAll('li.row');
      for (var i = 0; i < existing.length; i++) {
        var el = existing[i];
        if (!el.getAttribute('data-ch')) pool.appendChild(el);
      }
      host.innerHTML = '';
      RENDERED = 0;
    }
    var end = Math.min(FILTERED.length, fAll.page * PAGE_SIZE);
    if (end > RENDERED) {
      var html = '';
      for (var j = RENDERED; j < end; j++) {
        var it = FILTERED[j];
        if (it.type === 'abc') host.appendChild(it.li);
        else html += chRowHTML(it);
      }
      if (html) {
        var tpl = document.createElement('template');
        tpl.innerHTML = html;
        host.appendChild(tpl.content);
      }
      RENDERED = end;
    }
    var remain = FILTERED.length - end;
    var more = $('moreBtn');
    if (more) {
      if (remain > 0) {
        more.hidden = false;
        more.textContent = '50곡 더 보기 (남은 ' + fmtNum(remain) + '곡)';
      } else {
        more.hidden = true;
      }
    }
  }

  function applyAll(opts) {
    var keepPage = !!(opts && opts.keepPage);
    var scope = computeFiltered();
    var doing = 0, done = 0, list = [];
    for (var i = 0; i < scope.length; i++) {
      var st = getStatus(scope[i].id);
      if (st === 'doing') doing++; else if (st === 'done') done++;
      if (fAll.st !== 'all' && st !== fAll.st) continue;
      list.push(scope[i]);
    }
    FILTERED = list;
    var reset = !keepPage;
    if (reset) fAll.page = 1;
    var maxPage = Math.max(1, Math.ceil(FILTERED.length / PAGE_SIZE));
    if (fAll.page > maxPage) { fAll.page = maxPage; reset = true; }
    renderPage(reset);
    refreshStatusUI();

    var si = scopeInfo();
    var cnt = si.label + ' · ' + fmtNum(si.total) + '곡 중 ' + fmtNum(FILTERED.length) + '곡 보기';
    if (fAll.ch === 'abcdrum' && fAll.vol !== 'all') {
      var vchip = document.querySelector('#volChips .chip[data-vol="' + fAll.vol + '"]');
      if (vchip) cnt = si.label + ' · ' + (vchip.getAttribute('data-label') || '') + ' · ' + fmtNum(si.total) + '곡 중 ' + fmtNum(FILTERED.length) + '곡 보기';
    }
    if (fAll.q.trim()) cnt += ' (검색어: ' + fAll.q.trim() + ')';
    $('allCount').textContent = cnt;
    $('statSum').textContent = '연습 중 ' + fmtNum(doing) + ' · 완곡 ' + fmtNum(done);
    $('allEmpty').hidden = FILTERED.length !== 0;
  }

  function resetChips(hostId, attr, val) {
    var chips = document.querySelectorAll('#' + hostId + ' .chip');
    for (var i = 0; i < chips.length; i++) {
      setChip(chips[i], chips[i].getAttribute(attr) === val);
    }
  }

  // 1단계 큰 분류 + 2단계 채널 + 3단계 세부 필터 표시를 한 번에 맞춘다
  function syncHierarchy() {
    var cat = fAll.cat, ch = fAll.ch;
    var segs = document.querySelectorAll('.segarc .segbtn');
    for (var i = 0; i < segs.length; i++) {
      var on = segs[i].getAttribute('data-cat') === cat;
      segs[i].setAttribute('aria-selected', on ? 'true' : 'false');
      segs[i].tabIndex = on ? 0 : -1;
    }
    var isYt = cat === 'yt';
    $('archBody').hidden = isYt;
    $('viewArcYt').hidden = !isYt;
    if (isYt) return;

    // 2단계: 채널 선택 칩 (한 채널뿐인 쉬운드럼·트로트 / CCM·찬양은 자동 선택이라 숨김 · 가요·팝·록 탭에서는 나머지 카테고리 칩 숨김)
    $('chChipsRow').hidden = (cat === 'ccm' || cat === 'easy');
    var chips = document.querySelectorAll('#chChips .chip');
    for (var c = 0; c < chips.length; c++) {
      var ck = chips[c].getAttribute('data-ch');
      chips[c].setAttribute('aria-pressed', ck === ch ? 'true' : 'false');
      if (ck === 'rladudaks' || ck === 'incheondrum') chips[c].hidden = isCoverCat(cat);
    }
    // 전체 상태 상단: 채널별 곡 수 요약 (누르면 그 채널로 이동)
    $('chSummary').hidden = (ch !== 'all');
    var sums = document.querySelectorAll('#chSummary .chsumitem');
    for (var s = 0; s < sums.length; s++) {
      var sk = sums[s].getAttribute('data-chsum');
      sums[s].hidden = (isCoverCat(cat) && (sk === 'rladudaks' || sk === 'incheondrum'));
    }
    // 가요 / 팝·록 탭이면 채널 칩·곡 수 요약을 그 탭 안 건수로 바꿔 보여 준다
    refreshTabCounts();
    // 3단계: 권·장르는 ABC채널일 때만 + 추천 채보 카드
    var isAbc = (ch === 'abcdrum');
    $('abcFilters').hidden = !isAbc;
    $('trCard').hidden = !isAbc;
    // 선택한 채널(ABC 제외) 안내 + 공식 유튜브 채널 링크 1개
    var heads = document.querySelectorAll('#chChannelHeads .chheadblock');
    for (var h = 0; h < heads.length; h++) {
      heads[h].hidden = !(ch !== 'all' && ch !== 'abcdrum' && heads[h].getAttribute('data-chhead') === ch);
    }
    // 검색창 안내
    var qi = $('qAll');
    if (qi) {
      if (ch === 'all') {
        if (isCoverCat(cat)) qi.placeholder = CAT_LABEL[cat] + ' ' + fmtNum(scopeInfo().total) + '곡에서 곡명·가수·채널 찾기';
        else if (cat === 'ccm') qi.placeholder = 'CCM·찬양 ' + fmtNum(scopeInfo().total) + '곡에서 곡명·가수 찾기';
        else qi.placeholder = fmtNum(scopeInfo().total) + '곡 전체에서 곡명·가수·채널 찾기';
      } else {
        qi.placeholder = ((CH_BY_KEY[ch] || {}).name || '') + '에서 곡명·가수 찾기';
      }
    }
  }

  // 가요 / 팝·록 탭에서는 채널 칩·채널별 곡 수 요약을 "그 탭 안에서의 건수"로 바꿔 보여 준다.
  // 다른 탭에서는 원래 라벨(전체 채널 기준)로 되돌린다.
  function refreshTabCounts() {
    var cat = fAll.cat, split = isCoverCat(cat);
    var chips = document.querySelectorAll('#chChips .chip');
    for (var c = 0; c < chips.length; c++) {
      var el = chips[c], ck = el.getAttribute('data-ch');
      if (!el.getAttribute('data-base')) el.setAttribute('data-base', el.textContent.trim());
      var base = el.getAttribute('data-base');
      if (!split || ck === 'all' || COVER_CHANNELS.indexOf(ck) === -1) { el.textContent = base; continue; }
      el.textContent = ((CH_BY_KEY[ck] || {}).name || ck) + '(' + splitCount([ck], cat) + '곡)';
    }
    var sums = document.querySelectorAll('#chSummary .chsumitem');
    for (var s = 0; s < sums.length; s++) {
      var item = sums[s], sk = item.getAttribute('data-chsum'), sp = item.querySelector('span');
      if (!sp) continue;
      if (!item.getAttribute('data-base')) item.setAttribute('data-base', sp.textContent.trim());
      var sb = item.getAttribute('data-base');
      if (!split || COVER_CHANNELS.indexOf(sk) === -1) { sp.textContent = sb; continue; }
      sp.textContent = splitCount([sk], cat) + '곡';
    }
  }

  // 선택한 큰 분류 탭이 가로 스크롤 줄 안에서 가운데로 부드럽게 보이도록
  function centerSegTab(btn) {
    if (!btn) return;
    try {
      btn.scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' });
    } catch (e) {
      var box = btn.parentNode;
      if (box && box.scrollWidth > box.clientWidth) {
        box.scrollLeft = Math.max(0, btn.offsetLeft - (box.clientWidth - btn.offsetWidth) / 2);
      }
    }
  }

  function setChannel(key) {
    if (key !== 'all' && !CH_BY_KEY[key]) key = 'all';
    if (fAll.cat === 'ccm') key = 'rladudaks';
    else if (fAll.cat === 'easy') key = 'incheondrum';
    else if (isCoverCat(fAll.cat) && key !== 'all' && COVER_CHANNELS.indexOf(key) === -1) return;
    if (key !== 'abcdrum') {
      fAll.vol = 'all'; fAll.g = 'all';
      resetChips('volChips', 'vol', 'all');
      resetChips('genreChipsB', 'g', 'all');
    }
    fAll.ch = key;
    syncHierarchy();
    applyAll();
  }

  function setCategory(cat) {
    if (['all', 'gayo', 'pop', 'easy', 'ccm', 'yt'].indexOf(cat) === -1) cat = 'all';
    fAll.cat = cat;
    fAll.ch = (cat === 'ccm') ? 'rladudaks' : (cat === 'easy' ? 'incheondrum' : 'all');
    fAll.vol = 'all'; fAll.g = 'all';
    resetChips('volChips', 'vol', 'all');
    resetChips('genreChipsB', 'g', 'all');
    ssSet('jdrum_cat', cat);
    syncHierarchy();
    centerSegTab(document.querySelector('.segarc .segbtn[data-cat="' + cat + '"]'));
    if (cat === 'yt') { renderYt(); return; }
    applyAll();
  }

  function setChip(chip, on) { chip.setAttribute('aria-pressed', on ? 'true' : 'false'); }

  /* ─────────── 상태 반영 ─────────── */

  function refreshStatusUI() {
    var items = document.querySelectorAll('#arcList .song, #pageList .row');
    for (var i = 0; i < items.length; i++) {
      var id = items[i].getAttribute('data-id'), st = getStatus(id);
      var btns = items[i].querySelectorAll('.st');
      for (var j = 0; j < btns.length; j++) btns[j].setAttribute('aria-pressed', btns[j].getAttribute('data-st') === st ? 'true' : 'false');
    }
  }

  /* ─────────── 연습 기록 (연습실 탭3) ─────────── */
  var myFilter = 'doing';

  function getTracked() {
    var doing = [], done = [];
    var keys = lsAll();
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i];
      if (k.indexOf('pst_') !== 0) continue;
      var id = k.slice(4), s = SONGINFO[id], st = lsGet(k);
      if (!s) continue;
      if (st === 'doing') doing.push(s); else if (st === 'done') done.push(s);
    }
    function byRank(a, b) { return a.rank - b.rank; }
    doing.sort(byRank); done.sort(byRank);
    return { doing: doing, done: done };
  }

  function refreshSummary() {
    var t = getTracked();
    $('cntDoing').textContent = t.doing.length;
    $('cntDone').textContent = t.done.length;
    $('sumDoing').setAttribute('aria-pressed', myFilter === 'doing' ? 'true' : 'false');
    $('sumDone').setAttribute('aria-pressed', myFilter === 'done' ? 'true' : 'false');
    var list = myFilter === 'doing' ? t.doing : t.done;
    $('myTitle').textContent = myFilter === 'doing' ? '연습 중인 곡' : '완곡한 곡';
    $('myCount').textContent = list.length + '곡';
    var host = $('myList');
    if (!list.length) {
      host.innerHTML = '';
      $('myEmpty').hidden = false;
      $('myEmpty').textContent = myFilter === 'doing'
        ? '아직 연습 중으로 표시한 곡이 없어요. ‘JDrum 아카이브’에서 연습할 곡을 ‘연습 중’으로 체크해 보세요.'
        : '아직 완곡으로 표시한 곡이 없어요. 연습을 마친 곡에 ‘완곡’을 눌러 보세요.';
      return;
    }
    $('myEmpty').hidden = true;
    var html = '';
    for (var i = 0; i < list.length; i++) {
      var s = list[i];
      var gv = lsGet('pbpm_' + s.id), mv = lsGet('pmemo_' + s.id);
      var notes = '';
      if (gv) notes += '목표 <b>' + esc(gv) + ' BPM</b>';
      if (gv && mv) notes += ' · ';
      if (mv) notes += '메모: ' + esc(mv);
      html += '<div class="mitem" data-id="' + esc(s.id) + '">' +
        '<a class="mtitle" href="https://youtu.be/' + esc(s.id) + '" target="_blank" rel="noopener">' + esc(s.title) + '</a>' +
        '<p class="mmeta"><span class="dot ' + genreClass(s.genre) + '"></span>' + esc(s.genre) + ' · ' + esc(s.artist) + (s.added ? ' · 곡장' : '') + '</p>' +
        (notes ? '<p class="mnotes">' + notes + '</p>' : '') +
        '<div class="mrow">' +
        (s.rk ? '<button class="rb" type="button" data-rk="' + esc(s.rk) + '"' + (s.bpm ? ' data-bpm="' + esc(s.bpm) + '"' : '') + '>리듬 · ' + esc(patByKey(s.rk) ? patByKey(s.rk).short : '') + '<svg class="glyph" aria-hidden="true"><use href="#glyph-chevron-right"></use></svg></button>' : '') +
        '<button class="chip st" type="button" data-st="doing" aria-pressed="' + (myFilter === 'doing' ? 'true' : 'false') + '">연습 중</button>' +
        '<button class="chip st" type="button" data-st="done" aria-pressed="' + (myFilter === 'done' ? 'true' : 'false') + '">완곡</button>' +
        '</div>' +
        '</div>';
    }
    host.innerHTML = html;
  }

  /* ─────────── 연습 일지 ─────────── */
  function todayStr() {
    var t = new Date(), m = t.getMonth() + 1, d = t.getDate();
    return t.getFullYear() + '-' + pad2(m) + '-' + pad2(d);
  }
  function dateLabel(ds) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(ds || '');
    if (!m) return ds || '';
    var dt = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
    var wd = ['일', '월', '화', '수', '목', '금', '토'][dt.getDay()];
    var nowY = new Date().getFullYear();
    return (Number(m[1]) !== nowY ? m[1] + '년 ' : '') + Number(m[2]) + '월 ' + Number(m[3]) + '일 (' + wd + ')';
  }
  function loadLogs() {
    var keys = lsAll(), out = [];
    for (var i = 0; i < keys.length; i++) {
      if (keys[i].indexOf('plog_') !== 0) continue;
      try { var e = JSON.parse(lsGet(keys[i])); if (e && e.ts) out.push(e); } catch (err) {}
    }
    out.sort(function (a, b) {
      if (a.d !== b.d) return a.d < b.d ? 1 : -1;
      return b.ts - a.ts;
    });
    return out;
  }
  function renderJournal() {
    var area = $('jArea');
    var logs = loadLogs();
    if (!logs.length) {
      area.innerHTML = '<p class="empty">아직 연습 일지가 없어요. 오늘 연습한 곡과 메모를 위에서 남겨 보세요.</p>';
      return;
    }
    var html = '', curDay = '';
    for (var i = 0; i < logs.length; i++) {
      var e = logs[i];
      if (e.d !== curDay) {
        if (curDay !== '') html += '</ul>';
        curDay = e.d;
        html += '<p class="jday">' + esc(dateLabel(e.d)) + '</p><ul class="jgroup">';
      }
      var songTxt = e.sname || '';
      var memo = e.m || '';
      var title = songTxt || memo || '연습';
      var sub = songTxt && memo ? memo : '';
      html += '<li class="jitem' + (e.done ? ' done' : '') + '" data-ts="' + e.ts + '">' +
        '<button class="jchk" type="button" aria-pressed="' + (e.done ? 'true' : 'false') + '" aria-label="연습 완료 표시"><span class="box"><svg class="glyph" aria-hidden="true"><use href="#glyph-check"></use></svg></span></button>' +
        '<div class="jbody"><div class="jsong">' + esc(title) + '</div>' + (sub ? '<p class="jmemo">' + esc(sub) + '</p>' : '') + '</div>' +
        '<button class="jdel" type="button" aria-label="일지 항목 삭제"><svg class="glyph" aria-hidden="true"><use href="#glyph-trash"></use></svg></button>' +
        '</li>';
    }
    html += '</ul>';
    area.innerHTML = html;
  }
  function buildSongSelect() {
    var sel = $('jSong');
    var ids = Object.keys(SONGINFO);
    ids.sort(function (a, b) { return SONGINFO[a].rank - SONGINFO[b].rank; });
    var arc = [], rest = [];
    for (var i = 0; i < ids.length; i++) {
      var s = SONGINFO[ids[i]];
      if (s.ch) continue; // 6개 채널 롱폼 5,648편은 연습 일지 선택지에서 제외 (ABC 643곡 + 오늘의 아카이브만)
      if (s.added) arc.push(s); else rest.push(s);
    }
    function opts(list) {
      var h = '';
      for (var j = 0; j < list.length; j++) h += '<option value="' + esc(list[j].id) + '">' + esc(list[j].title + ' — ' + list[j].artist) + '</option>';
      return h;
    }
    sel.innerHTML = '<option value="none">곡 선택 (안 해도 돼요)</option>' +
      (arc.length ? '<optgroup label="오늘의 아카이브">' + opts(arc) + '</optgroup>' : '') +
      '<optgroup label="ABC채널(643곡)">' + opts(rest) + '</optgroup>';
  }

  /* ─────────── 내 유튜브 아카이브 (아카이브 영역) ─────────── */
  var YT_CATS = ['레슨', '커버', '내 연주', '기타'];
  var ytFilter = { q: '', cat: 'all' };

  function ytRkName(key) {
    var p = patByKey(key);
    return p ? p.short : '';
  }
  function buildYtRkOptions() {
    var sel = $('ytRk'), h = '<option value="">리듬 태그 없음</option>';
    for (var i = 0; i < PATS.length; i++) {
      h += '<option value="' + esc(PATS[i].key) + '">' + esc(PATS[i].short) + '</option>';
    }
    sel.innerHTML = h;
  }

  function ytCleanId(v) {
    v = String(v || '').trim();
    return /^[A-Za-z0-9_-]{11}$/.test(v) ? v : '';
  }
  // watch?v=… · youtu.be/… · shorts/… · live/… · embed/… · 11자리 영상 ID
  function extractYtId(raw) {
    var s = String(raw || '').trim();
    if (!s) return '';
    var bare = ytCleanId(s);
    if (bare) return bare;
    var withScheme = /^[a-z][a-z0-9+.-]*:\/\//i.test(s) ? s : 'https://' + s;
    try {
      var u = new URL(withScheme);
      var host = u.hostname.replace(/^www\./i, '').toLowerCase();
      if (host === 'youtu.be') {
        var p = u.pathname.split('/').filter(Boolean);
        return p.length ? ytCleanId(p[0]) : '';
      }
      if (host === 'youtube.com' || host === 'm.youtube.com' || host === 'music.youtube.com' || host === 'youtube-nocookie.com') {
        var v = u.searchParams.get('v');
        if (v) return ytCleanId(v);
        var parts = u.pathname.split('/').filter(Boolean);
        if (parts.length >= 2 && (parts[0] === 'shorts' || parts[0] === 'live' || parts[0] === 'embed' || parts[0] === 'v')) {
          return ytCleanId(parts[1]);
        }
      }
    } catch (e) {}
    var m = s.match(/(?:youtu\.be\/|[?&]v=|\/shorts\/|\/live\/|\/embed\/)([A-Za-z0-9_-]{11})/);
    return m ? m[1] : '';
  }

  function ytUpdatePreview() {
    var raw = $('ytUrl').value;
    var id = extractYtId(raw);
    var hint = $('ytHint'), prev = $('ytPrev'), pid = $('ytPrevId'), txt = $('ytPrevTxt');
    hint.classList.remove('bad');
    hint.classList.remove('good');
    if (!String(raw || '').trim()) {
      hint.textContent = '유튜브 주소(watch·youtu.be·shorts·live)를 붙여 넣으면 영상 번호를 찾아요.';
      prev.hidden = true;
      pid.textContent = '';
      return;
    }
    if (!id) {
      hint.textContent = '유튜브 영상 주소가 아닌 것 같아요. watch?v=… · youtu.be/… · shorts/… · live/… 주소를 붙여 넣어 주세요.';
      hint.classList.add('bad');
      prev.hidden = true;
      pid.textContent = '';
      return;
    }
    hint.textContent = '영상 번호를 찾았어요: ' + id;
    hint.classList.add('good');
    pid.textContent = id;
    txt.textContent = 'https://youtu.be/' + id;
    prev.hidden = false;
  }

  function loadYtItems() {
    var keys = lsAll(), out = [];
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i];
      if (k.indexOf('my_yt_') !== 0 || !/^\d+$/.test(k.slice(6))) continue;
      try {
        var e = JSON.parse(lsGet(k));
        if (e && e.url) { e._key = k; out.push(e); }
      } catch (err) {}
    }
    out.sort(function (a, b) { return (b.ts || 0) - (a.ts || 0); });
    return out;
  }
  function ytFind(key) {
    var raw = lsGet(key);
    if (!raw) return null;
    try { var o = JSON.parse(raw); if (o) { o._key = key; return o; } } catch (e) {}
    return null;
  }

  function renderYt() {
    var host = $('ytList');
    var all = loadYtItems();
    var q = ytFilter.q;
    var html = '', shown = 0;
    for (var i = 0; i < all.length; i++) {
      var e = all[i];
      var rn = ytRkName(e.rk);
      var hay = [e.title || '', e.channel || '', e.cat || '', rn, e.memo || '', e.vid || ''].join(' ').toLowerCase();
      if (ytFilter.cat !== 'all' && e.cat !== ytFilter.cat) continue;
      if (q.trim() && !searchMatch(hay, q)) continue;
      shown++;
      var meta = '<span class="ytcat">' + esc(e.cat || '기타') + '</span>';
      if (e.channel) meta += ' · ' + esc(e.channel);
      if (rn) meta += ' · 리듬 ' + esc(rn);
      html += '<article class="ytitem card" data-key="' + esc(e._key) + '" data-cat="' + esc(e.cat || '기타') + '">' +
        '<div class="yttop">' +
        '<div class="ythumbwrap" aria-hidden="true"><svg class="glyph"><use href="#glyph-play"></use></svg><span class="ytthumbid">' + esc(e.vid || '') + '</span></div>' +
        '<div class="ytinfo">' +
        '<a class="yttitle" href="' + esc(e.url) + '" target="_blank" rel="noopener">' + esc(e.title || '유튜브 영상') + '</a>' +
        '<p class="ytmeta">' + meta + '</p>' +
        (e.memo ? '<p class="ytmemo">' + esc(e.memo) + '</p>' : '') +
        '</div></div>' +
        '<div class="ytrow">' +
        '<button class="chip ytcopy" type="button" data-ytcopy="' + esc(e.url) + '">주소 복사</button>' +
        '<button class="chip ytdel" type="button" data-ytdel="' + esc(e._key) + '" aria-label="' + esc(e.title || '영상') + ' 삭제">삭제</button>' +
        '</div></article>';
    }
    host.innerHTML = html;
    $('ytCountLine').textContent = '저장한 영상 ' + all.length + '개' + (all.length ? ' 중 ' + shown + '개 보기' : '');
    var segc = $('ytSegCount');
    if (segc) segc.textContent = all.length ? ' ' + all.length : '';
    var emptyEl = $('ytEmpty');
    emptyEl.hidden = shown !== 0;
    emptyEl.textContent = all.length
      ? '조건에 맞는 영상이 없어요. 검색어나 분류를 바꿔 보세요.'
      : '아직 저장한 유튜브 영상이 없어요. 위에 주소를 붙여 넣어 저장해 보세요.';
  }

  function ytShowErr(msg) {
    var el = $('ytErr');
    el.textContent = msg;
    el.hidden = !msg;
  }

  function ytSave(ev) {
    ev.preventDefault();
    ytShowErr('');
    var raw = $('ytUrl').value.trim();
    var id = extractYtId(raw);
    if (!id) {
      ytShowErr('유튜브 주소에서 영상 번호를 찾지 못했어요. 주소를 확인해 주세요.');
      $('ytUrl').focus();
      return;
    }
    var title = ($('ytTitle').value || '').trim();
    if (!title) title = '유튜브 영상 · ' + id;
    var channel = ($('ytChannel').value || '').trim();
    var cat = $('ytCat').value || '기타';
    if (YT_CATS.indexOf(cat) === -1) cat = '기타';
    var rk = $('ytRk').value || '';
    if (rk && !patByKey(rk)) rk = '';
    var memo = ($('ytMemo').value || '').trim();
    var ts = Date.now();
    while (lsGet('my_yt_' + ts) !== null) ts++;
    var entry = {
      ts: ts, vid: id, url: 'https://youtu.be/' + id, title: title, channel: channel,
      cat: cat, rk: rk, memo: memo, at: new Date(ts).toISOString()
    };
    lsSet('my_yt_' + ts, JSON.stringify(entry));
    $('ytForm').reset();
    ytUpdatePreview();
    renderYt();
    var btn = $('ytAddBtn');
    btn.textContent = '저장했어요';
    setTimeout(function () { btn.textContent = '아카이브에 저장'; }, 1500);
  }

  function selectElText(el) {
    try {
      var range = document.createRange();
      range.selectNodeContents(el);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
    } catch (e) {}
  }

  function copyTextToClipboard(text, ok, fail) {
    if (!text) return;
    if (fallbackCopy(text)) { ok(); return; }
    if (fail) fail();
  }

  // 비동기 복사: navigator.clipboard.writeText → 안 되면 textarea fallback
  function copyTextAsync(text, ok, fail) {
    if (!text) return;
    var settled = false;
    function okOnce() { if (settled) return; settled = true; if (ok) ok(); }
    function fb() { if (settled) return; if (fallbackCopy(text)) okOnce(); else { settled = true; if (fail) fail(); } }
    if (window.isSecureContext && navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      try { navigator.clipboard.writeText(text).then(okOnce, fb); return; } catch (e) {}
    }
    fb();
  }

  function ytDelete(key) {
    if (!key) return;
    lsDel(key);
    renderYt();
  }

  /* ─────────── 클립보드 도우미 ─────────── */
  function fallbackCopy(text) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed'; ta.style.top = '0'; ta.style.left = '0'; ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.focus(); ta.select(); ta.setSelectionRange(0, text.length);
      var ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return ok;
    } catch (e) { return false; }
  }

  /* ─────────── 풀스크린 악보 뷰어 모달 (PDF ✓ → 앱 안에서 바로 보기) ─────────── */
  var svId = null;
  function svMeta(id) {
    var og = (window.JDRUM_ORIG_SAMPLES || {})[id];
    if (og) {
      return {
        title: og.title || '',
        artist: og.badge || 'JDrum 연습실 오리지널',
        version: og.meta || '',
        pages: og.pages || 1,
        prefix: 'scores/' + id,
        src: og.src || ('scores/' + id + '.webp'),
        orig: true,
        url: ''
      };
    }
    var sc = (window.JDRUM_SCORES || {})[id];
    if (!sc) return null;
    var info = SONGINFO[id];
    return {
      title: (info && info.title) || sc.title || '',
      artist: (info && info.artist) || sc.artist || '',
      version: sc.version || '',
      pages: sc.pages || 0,
      prefix: sc.prefix || ('scores/' + id),
      src: sc.src || ((sc.prefix || ('scores/' + id)) + '.webp'),
      url: 'https://youtu.be/' + id
    };
  }
  function svCurrentPage() {
    var sc = $('svScroll'), figs = $('svPages').querySelectorAll('.svfig');
    if (!figs.length || !sc) return 1;
    var r = sc.getBoundingClientRect();
    var line = r.top + sc.clientHeight * 0.4;
    var cur = 1;
    for (var i = 0; i < figs.length; i++) {
      var fr = figs[i].getBoundingClientRect();
      if (fr.top <= line) cur = i + 1;
    }
    if (sc.scrollTop + sc.clientHeight >= sc.scrollHeight - 4) cur = figs.length;
    return cur;
  }
  function svUpdatePage() {
    if ($('scoreViewer').hidden) return;
    var figs = $('svPages').querySelectorAll('.svfig');
    if (!figs.length) return;
    var txt = svCurrentPage() + ' / ' + figs.length;
    if ($('svPage').textContent !== txt) $('svPage').textContent = txt;
  }
  function svSetZoom(z) {
    var sv = $('scoreViewer');
    var cur = svCurrentPage();
    if (z === 150) sv.classList.add('zoom150'); else sv.classList.remove('zoom150');
    $('svZoom100').setAttribute('aria-pressed', z === 150 ? 'false' : 'true');
    $('svZoom150').setAttribute('aria-pressed', z === 150 ? 'true' : 'false');
    var figs = $('svPages').querySelectorAll('.svfig'), sc = $('svScroll');
    if (figs[cur - 1]) {
      var top = figs[cur - 1].getBoundingClientRect().top - sc.getBoundingClientRect().top + sc.scrollTop;
      sc.scrollTop = Math.max(0, top - 6);
    }
    svUpdatePage();
  }
  function openScoreViewer(id) {
    var m = svMeta(id);
    if (!m) {
      // 오리지널 맛보기 3종이 아닌 검수 완료곡 — 이미지 대신 회원 안내 모달(2027-01-01 기성곡 81/81 잠금)
      if (window.JDRUM_LOCKED && window.JDRUM_LOCKED[id]) openMemberGate(id);
      return;
    }
    if (!m.pages) return;
    svId = id;
    $('svTitle').textContent = m.title;
    var meta = [];
    if (m.orig) {
      if (m.artist) meta.push(m.artist);
      if (m.version) meta.push(m.version);
    } else {
      if (m.artist) meta.push(m.artist);
      if (m.version) meta.push(m.version.split(' · ').slice(0, 2).join(' · '));
    }
    meta.push('A4 ' + m.pages + '쪽');
    $('svMeta').textContent = meta.join(' · ');
    var pages = $('svPages');
    pages.innerHTML = '';
    for (var i = 1; i <= m.pages; i++) {
      var fig = document.createElement('figure');
      fig.className = 'svfig';
      fig.setAttribute('data-page', String(i));
      var frame = document.createElement('div');
      frame.className = 'svframe';
      var img = document.createElement('img');
      img.setAttribute('src', m.src);
      img.setAttribute('alt', m.title + ' 드럼악보 ' + i + '쪽 / ' + m.pages + '쪽');
      img.setAttribute('width', '1200');
      img.setAttribute('height', '1698');
      img.setAttribute('decoding', 'async');
      img.style.top = (-(i - 1) * 100) + '%';
      frame.appendChild(img);
      fig.appendChild(frame);
      var cap = document.createElement('figcaption');
      cap.textContent = i + ' / ' + m.pages;
      fig.appendChild(cap);
      pages.appendChild(fig);
    }
    $('svPage').textContent = '1 / ' + m.pages;
    var sv = $('scoreViewer');
    sv.classList.remove('zoom150');
    $('svZoom100').setAttribute('aria-pressed', 'true');
    $('svZoom150').setAttribute('aria-pressed', 'false');
    sv.hidden = false;
    document.body.classList.add('svopen');
    $('svScroll').scrollTop = 0;
    try { $('svClose').focus({ preventScroll: true }); } catch (e) { $('svClose').focus(); }
  }
  function closeScoreViewer() {
    var sv = $('scoreViewer');
    if (!sv || sv.hidden) return;
    sv.hidden = true;
    sv.classList.remove('zoom150');
    document.body.classList.remove('svopen');
    $('svPages').innerHTML = '';
    svId = null;
  }

  /* ─────────── 🔒 레슨·회원 전용 안내 모달 (기성곡 검수 완료곡 81곡 전원) ─────────── */
  var mgId = null;
  function openMemberGate(id) {
    var m = (window.JDRUM_LOCKED || {})[id];
    var info = SONGINFO[id];
    var title = (m && m.title) || (info && info.title) || '';
    var artist = (m && m.artist) || (info && info.artist) || '';
    var pages = m && m.pages;
    var g = $('memberGate');
    if (!g) return;
    mgId = id;
    $('mgTitle').textContent = title || '레슨·회원 전용 악보';
    var meta = [];
    if (artist) meta.push(artist);
    if (pages) meta.push('A4 ' + pages + '쪽');
    meta.push('PAS 표준 채보 악보');
    $('mgMeta').textContent = meta.join(' · ');
    // 🔑 관리자 PDF 열기 — 비공개 드라이브(소유자 구글 계정 전용) · JDRUM_DRIVE_PDF 매핑이 있는 곡만
    var mgAdmin = $('mgAdmin'), mgPdf = $('mgAdminPdf');
    var driveFid = (window.JDRUM_DRIVE_PDF || {})[id] || '';
    if (mgAdmin && mgPdf) {
      if (driveFid) {
        mgPdf.setAttribute('href', 'https://drive.google.com/file/d/' + encodeURIComponent(driveFid) + '/view');
        mgAdmin.hidden = false;
      } else {
        mgPdf.setAttribute('href', '#');
        mgAdmin.hidden = true;
      }
    }
    g.hidden = false;
    document.body.classList.add('svopen');
    try { $('mgScroll').scrollTop = 0; } catch (e) {}
    try { $('mgClose').focus({ preventScroll: true }); } catch (e2) { $('mgClose').focus(); }
  }
  function closeMemberGate() {
    var g = $('memberGate');
    if (!g || g.hidden) return;
    g.hidden = true;
    document.body.classList.remove('svopen');
    mgId = null;
  }
  /* ─────────── 미채보 곡 PDF 요청(복사) 시트 ───────────
     회색 'PDF' 버튼 → 요청 문구를 클립보드에 바로 복사하고 하단 시트를 연다.
     문구: JDrum 드럼악보 PDF 채보 요청: {곡 제목} — {아티스트 또는 채널명} (https://youtu.be/{videoId}) */
  /* ─────────── GitHub Actions 자동 채보 (토큰을 저장한 기기 전용) ───────────
     · 'jdrum_gh_pat' — Fine-grained GitHub PAT(gmaijjo-spec/JDrum · Actions: Read and write).
       이 브라우저 localStorage 에만 저장한다. 코드·저장소·URL·복사 문구에 넣지 않는다.
     · '⚡ 바로 채보 시작' → GitHub workflow_dispatch(transcribe.yml) → 실행 상태를 5~6초마다 확인.
     · 'jdrum_gh_last' — 마지막 요청 {vid, t, runId, done} (시트를 닫았다 열어도 진행 상태 표시). */
  var GH_PAT_KEY = 'jdrum_gh_pat';
  var GH_LAST_KEY = 'jdrum_gh_last';
  var GH_REPO = 'gmaijjo-spec/JDrum';
  var GH_WORKFLOW = 'transcribe.yml';
  var GH_API = 'https://api.github.com/repos/' + GH_REPO;
  var autoVid = '', autoTitle = '', autoArtist = '', autoBusy = false, autoTimer = null;

  function ghPat() { var v = lsGet(GH_PAT_KEY); return (v && v.length > 10) ? v : ''; }
  function ghHeaders(pat) {
    return { 'Authorization': 'Bearer ' + pat, 'Accept': 'application/vnd.github+json',
      'X-GitHub-Api-Version': '2022-11-28', 'Content-Type': 'application/json' };
  }
  function autoStat(msg) { var el = $('pdfAutoStat'); if (el) el.textContent = msg; }
  function autoLast() { try { return JSON.parse(lsGet(GH_LAST_KEY) || 'null'); } catch (e) { return null; } }
  function autoRunLink(runId) {
    var a = $('pdfAutoRun'); if (!a) return;
    a.setAttribute('href', runId ? ('https://github.com/' + GH_REPO + '/actions/runs/' + runId) : ('https://github.com/' + GH_REPO + '/actions'));
    a.hidden = !runId;
  }
  function ghErrMsg(status) {
    if (status === 401) return '토큰이 만료됐거나 잘못됐어요. 설정에서 새 토큰을 넣어 주세요.';
    if (status === 403) return '권한이 없거나 요청 한도를 넘었어요 — 토큰의 Actions 권한(Read and write)을 확인해 주세요.';
    if (status === 404) return '자동 채보 워크플로(transcribe.yml)나 저장소를 찾지 못했어요.';
    if (status === 422) return '요청 값이 올바르지 않아요(영상 ID 등).';
    return '요청 실패 (HTTP ' + status + ')';
  }
  function autoRefreshUI() {
    var has = !!ghPat();
    if ($('pdfAuto')) $('pdfAuto').hidden = !has;
    if ($('pdfPatOpen')) $('pdfPatOpen').hidden = has;
    if (has) { if ($('pdfPatBox')) $('pdfPatBox').hidden = true; autoRestore(); }
    else { autoStat(''); autoRunLink(0); if ($('pdfAutoReload')) $('pdfAutoReload').hidden = true; }
  }
  function autoRestore() {
    var last = autoLast();
    if (!last || last.vid !== autoVid) { autoStat(''); autoRunLink(0); if ($('pdfAutoReload')) $('pdfAutoReload').hidden = true; return; }
    if (Date.now() - last.t > 20 * 60 * 1000) { lsDel(GH_LAST_KEY); autoStat(''); autoRunLink(0); return; }
    if (last.done) { autoRunLink(last.runId || 0); autoStat('완료! 새로고침을 누르면 PDF ✓ 로 바뀝니다.'); if ($('pdfAutoReload')) $('pdfAutoReload').hidden = false; return; }
    if ($('pdfAutoReload')) $('pdfAutoReload').hidden = true;
    if (last.runId) autoRunLink(last.runId); else autoRunLink(0);
    autoStat('진행 상황 확인 중…');
    autoPoll(last.t, last.runId || 0);
  }
  function autoDispatch() {
    if (autoBusy) return;
    var pat = ghPat(); if (!pat) { autoStat('토큰을 먼저 설정해 주세요.'); return; }
    if (!autoVid) return;
    autoBusy = true;
    autoStat('요청 보내는 중…');
    if ($('pdfAutoReload')) $('pdfAutoReload').hidden = true;
    var startedAt = Date.now();
    fetch(GH_API + '/actions/workflows/' + GH_WORKFLOW + '/dispatches', {
      method: 'POST', headers: ghHeaders(pat),
      body: JSON.stringify({ ref: 'main', inputs: { video_id: autoVid, title: autoTitle || '', artist: autoArtist || '', channel: '' } })
    }).then(function (res) {
      if (res.status === 204) {
        lsSet(GH_LAST_KEY, JSON.stringify({ vid: autoVid, t: startedAt, runId: 0, done: false, title: autoTitle, artist: autoArtist }));
        autoStat('채보 시작! 보통 2~4분 걸려요. 창을 닫아도 계속돼요.');
        autoPoll(startedAt, 0);
        return;
      }
      autoBusy = false;
      autoStat(ghErrMsg(res.status));
    }).catch(function () { autoBusy = false; autoStat('인터넷 연결을 확인해 주세요.'); });
  }
  function autoPoll(startedAt, runId) {
    if (autoTimer) { clearTimeout(autoTimer); autoTimer = null; }
    if (!ghPat()) return;
    var pat = ghPat();
    fetch(GH_API + '/actions/workflows/' + GH_WORKFLOW + '/runs?event=workflow_dispatch&per_page=10', { headers: ghHeaders(pat) })
      .then(function (res) { if (!res.ok) throw new Error('HTTP ' + res.status); return res.json(); })
      .then(function (data) {
        var runs = (data && data.workflow_runs) || [], run = null;
        for (var i = 0; i < runs.length; i++) {
          var r = runs[i];
          if (runId && r.id === runId) { run = r; break; }
          if (!runId && r.created_at && Date.parse(r.created_at) >= startedAt - 60000) { run = r; break; }
        }
        if (!run) { autoStat('대기열에 들어가는 중…'); autoTimer = setTimeout(function () { autoPoll(startedAt, runId); }, 5000); return; }
        var last = autoLast() || { vid: autoVid, t: startedAt };
        last.runId = run.id; lsSet(GH_LAST_KEY, JSON.stringify(last));
        autoRunLink(run.id);
        if (run.status === 'completed') {
          autoBusy = false;
          if (run.conclusion === 'success') {
            last.done = true; lsSet(GH_LAST_KEY, JSON.stringify(last));
            autoStat('완료! 새로고침을 누르면 PDF ✓ 로 바뀝니다.');
            if ($('pdfAutoReload')) $('pdfAutoReload').hidden = false;
          } else {
            lsDel(GH_LAST_KEY);
            autoStat('채보에 실패했어요 (' + (run.conclusion || '실패') + '). 진행 상황 보기에서 로그를 확인해 주세요.');
          }
          return;
        }
        if (run.status === 'in_progress') autoStat('채보 중… (Gemini 분석 → PDF → 앱 반영, 보통 2~4분)');
        else autoStat('차례를 기다리는 중…');
        autoTimer = setTimeout(function () { autoPoll(startedAt, run.id); }, run.status === 'in_progress' ? 6000 : 5000);
      }).catch(function () { autoTimer = setTimeout(function () { autoPoll(startedAt, runId); }, 8000); });
  }
  function saveGhPat() {
    var inp = $('pdfPatInput'); var v = (inp ? inp.value : '').trim();
    if (!/^(github_pat_|ghp_|gho_|ghu_|ghs_)[A-Za-z0-9_]+$/.test(v) || v.length < 20) { autoStat('토큰 형식이 아니에요 (github_pat_…).'); return; }
    lsSet(GH_PAT_KEY, v);
    if (inp) inp.value = '';
    if ($('pdfPatBox')) $('pdfPatBox').hidden = true;
    autoRefreshUI();
    autoStat('토큰 저장 완료 — 이 기기에만 저장됐어요.');
  }
  function clearGhPat() {
    lsDel(GH_PAT_KEY); lsDel(GH_LAST_KEY);
    if (autoTimer) { clearTimeout(autoTimer); autoTimer = null; }
    autoBusy = false;
    if ($('pdfPatBox')) $('pdfPatBox').hidden = true;
    autoRefreshUI();
  }

  var pdfReqText = '';
  function pdfReqStatus(msg) { var el = $('pdfSheetStat'); if (el) el.textContent = msg; }
  function pdfReqCopy() {
    if (!pdfReqText) return;
    copyTextAsync(pdfReqText, function () { pdfReqStatus('복사됨'); },
      function () { pdfReqStatus('아래 문구를 눌러 복사하세요'); });
  }
  /* ─────────── 원클릭 자동 채보 요청 (Supabase 대기열 score_requests) ───────────
     · JDrum Supabase 프로젝트에 공개(publishable) 키로 RPC jd_submit_score_request만 호출한다.
       (공개 키로는 요청 표를 읽을 수 없고, pending 접수만 가능하다.)
     · '⚡ 자동 채보 요청하기' → 접수되면 '✅ 채보 대기열에 접수됐어요!', 이미 있으면 '이미 대기열에 올라와 있어요'.
     · 네트워크 오류면 요청 문구를 클립보드에 복사해 두고 복사하기 안내를 보여 준다. */
  var SB_URL = 'https://nsmyphrgrxmpgsedvwvm.supabase.co';
  var SB_ANON = 'sb_publishable_nQ0_4riY6ubIsRP_dW-IUA_yYajSK0M';
  var PDF_SUBMIT_QUEUED = '✅ 채보 대기열에 접수됐어요! (자동으로 순서대로 채보해요)';
  var PDF_SUBMIT_DUP = '이미 대기열에 올라와 있어요';
  var PDF_SUBMIT_FALLBACK = '지금은 자동 접수가 안 돼요 — 복사하기를 눌러 요청 문구를 채팅·메모에 붙여 넣어 주세요.';
  var pdfSubBusy = false;
  function pdfSubmitBtn() { return $('pdfSubmit'); }
  function pdfSubmitSetBusy(on) {
    pdfSubBusy = on;
    var b = pdfSubmitBtn();
    if (!b) return;
    b.disabled = on;
    if (on) b.setAttribute('aria-busy', 'true'); else b.removeAttribute('aria-busy');
  }
  function pdfSubmitFailFallback() {
    pdfSubmitSetBusy(false);
    if (pdfReqText) copyTextAsync(pdfReqText, function () {}, function () {});
    pdfReqStatus(PDF_SUBMIT_FALLBACK);
  }
  function pdfSubmitRequest() {
    if (pdfSubBusy || !autoVid) return;
    pdfSubmitSetBusy(true);
    pdfReqStatus('접수 중…');
    var ctrl = (typeof AbortController !== 'undefined') ? new AbortController() : null;
    var timer = ctrl ? setTimeout(function () { try { ctrl.abort(); } catch (e) {} }, 10000) : null;
    var opts = {
      method: 'POST',
      headers: { 'apikey': SB_ANON, 'Authorization': 'Bearer ' + SB_ANON, 'Content-Type': 'application/json' },
      body: JSON.stringify({ p_video_id: autoVid, p_title: autoTitle || '', p_channel: autoArtist || '', p_note: '' })
    };
    if (ctrl) opts.signal = ctrl.signal;
    fetch(SB_URL + '/rest/v1/rpc/jd_submit_score_request', opts)
      .then(function (res) {
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return res.json();
      })
      .then(function (data) {
        if (timer) clearTimeout(timer);
        pdfSubmitSetBusy(false);
        var st = data && data.status;
        if (data && data.ok && st === 'queued') { pdfReqStatus(PDF_SUBMIT_QUEUED); return; }
        if (data && data.ok && st === 'already_queued') { pdfReqStatus(PDF_SUBMIT_DUP); return; }
        if (data && data.message) { pdfReqStatus(data.message + ' — 복사하기를 눌러 요청 문구를 채팅·메모에 붙여 넣어 주세요.'); return; }
        pdfReqStatus(PDF_SUBMIT_FALLBACK);
      })
      .catch(function () {
        if (timer) clearTimeout(timer);
        pdfSubmitFailFallback();
      });
  }
  function openPdfReqSheet(btn) {
    var vid = btn.getAttribute('data-vid') || '';
    var title = btn.getAttribute('data-t') || '';
    var artist = btn.getAttribute('data-a') || '';
    if (!vid) return;
    autoVid = vid; autoTitle = title; autoArtist = artist;
    if ($('pdfAutoReload')) $('pdfAutoReload').hidden = true;
    pdfReqText = 'JDrum 드럼악보 PDF 채보 요청: ' + title + ' — ' + artist + ' (https://youtu.be/' + vid + ')';
    $('pdfSheetTitle').textContent = title || '제목 없음';
    $('pdfSheetMeta').textContent = artist ? (artist + ' · PDF 채보 요청') : 'PDF 채보 요청';
    $('pdfSheetMsg').textContent = pdfReqText;
    var yt = $('pdfYt');
    yt.setAttribute('href', 'https://youtu.be/' + vid);
    yt.setAttribute('target', '_blank');
    yt.setAttribute('rel', 'noopener');
    yt.setAttribute('aria-label', (title || '곡') + ' 유튜브에서 열기');
    $('pdfSheetStat').textContent = '';
    pdfSubBusy = false;
    if ($('pdfSubmit')) { $('pdfSubmit').disabled = false; $('pdfSubmit').removeAttribute('aria-busy'); }
    $('pdfScrim').hidden = false;
    $('pdfSheet').hidden = false;
    document.body.classList.add('sheetopen');
    try { $('pdfSubmit').focus({ preventScroll: true }); } catch (e) {}
    autoRefreshUI();
    // 버튼을 누른 그 자리에서 바로 복사 시도
    pdfReqCopy();
  }
  function closePdfReqSheet() {
    var sh = $('pdfSheet');
    if (!sh || sh.hidden) return;
    sh.hidden = true;
    $('pdfScrim').hidden = true;
    document.body.classList.remove('sheetopen');
    pdfReqText = '';
  }

  /* ─────────── 드럼 튜너: 프리셋 · 러그 밸런스 링(SVG) · 마이크 Hz 감지 · 기준음 재생기 ─────────── */
  var TUNER_TOL = 2; // ±2Hz = 일치
  var TUNER_MIC_FALLBACK = '이 화면에서는 마이크가 제한돼 아래 기준음 재생기로 귀 튜닝을 쓰실 수 있어요';
  // Tune-Bot 참고치(배터 러그 Hz)를 바탕으로 한 저/중/고 텐션 목표 — 레조넌트(스네어사이드 · 프런트) 비율 안내 포함
  var TUNER_DRUMS = [
    { key: 'snare14', name: '스네어 14"', lugs: 10, ratio: '스네어사이드(레조넌트)를 배터보다 25~30% 높게',
      low: { b: 252, r: 343 }, mid: { b: 290, r: 371 }, high: { b: 326, r: 400 } },
    { key: 'tom1_10', name: '탐1 10"', lugs: 6, ratio: '레조넌트를 배터보다 10~15% 높게',
      low: { b: 192, r: 222 }, mid: { b: 224, r: 259 }, high: { b: 253, r: 292 } },
    { key: 'tom2_12', name: '탐2 12"', lugs: 6, ratio: '레조넌트를 배터보다 10~15% 높게',
      low: { b: 152, r: 176 }, mid: { b: 184, r: 213 }, high: { b: 213, r: 246 } },
    { key: 'floor14', name: '플로어 탐 14"', lugs: 8, ratio: '레조넌트를 배터보다 8~15% 높게',
      low: { b: 129, r: 149 }, mid: { b: 152, r: 166 }, high: { b: 178, r: 197 } },
    { key: 'floor16', name: '플로어 탐 16"', lugs: 8, ratio: '레조넌트를 배터보다 8~15% 높게',
      low: { b: 104, r: 114 }, mid: { b: 128, r: 140 }, high: { b: 150, r: 168 } },
    { key: 'kick22', name: '킥 22"', lugs: 8, ratio: '프런트(레조넌트)를 배터보다 5~10% 높게',
      low: { b: 68, r: 73 }, mid: { b: 81, r: 87 }, high: { b: 94, r: 101 } }
  ];
  var tuner = {
    drum: 'snare14', ten: 'mid', lugs: 10, sel: 1, store: {},
    micOn: false, micHz: 0, micStream: null, micCtx: null, micSrc: null, micAnalyser: null, micBuf: null,
    micRaf: 0, micHist: [], micLastT: 0
  };
  var tunerAudioCtx = null;

  function tunerDrum() {
    for (var i = 0; i < TUNER_DRUMS.length; i++) if (TUNER_DRUMS[i].key === tuner.drum) return TUNER_DRUMS[i];
    return TUNER_DRUMS[0];
  }
  function tunerTargetHz() { return tunerDrum()[tuner.ten].b; }
  function tunerVals() {
    if (!tuner.store[tuner.drum]) tuner.store[tuner.drum] = {};
    return tuner.store[tuner.drum];
  }
  var NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
  function hzToNote(hz) {
    if (!hz || !isFinite(hz)) return '';
    var n = Math.round(69 + 12 * Math.log(hz / 440) / Math.LN2);
    return NOTE_NAMES[((n % 12) + 12) % 12] + (Math.floor(n / 12) - 1);
  }
  function fmtHz(hz) {
    if (hz == null || !isFinite(hz)) return '';
    return (Math.abs(hz - Math.round(hz)) < 0.05 ? String(Math.round(hz)) : hz.toFixed(1)) + ' Hz';
  }
  function fmtDev(dev) {
    var s = dev > 0 ? '+' : (dev < 0 ? '−' : '');
    return s + Math.abs(dev).toFixed(1) + ' Hz';
  }
  function lugState(v, target) {
    if (v == null || !isFinite(v)) return 'none';
    var dev = v - target;
    if (Math.abs(dev) <= TUNER_TOL) return 'ok';
    return dev < 0 ? 'low' : 'high';
  }
  function lugStateLabel(st) { return st === 'ok' ? '일치' : (st === 'low' ? '낮음' : (st === 'high' ? '높음' : '측정 전')); }

  function renderTunerRing() {
    var svg = $('tunerRing');
    if (!svg) return;
    var N = tuner.lugs, target = tunerTargetHz(), vals = tunerVals();
    var cx = 120, cy = 120, R = 80, out = '';
    out += '<circle class="tr-ring" cx="120" cy="120" r="58"/>';
    out += '<text class="tr-target" x="120" y="114" text-anchor="middle">' + esc(fmtHz(target)) + '</text>';
    out += '<text class="tr-note" x="120" y="134" text-anchor="middle">' + esc(hzToNote(target)) + ' · 목표</text>';
    for (var i = 0; i < N; i++) {
      var ang = -Math.PI / 2 + i * (2 * Math.PI / N);
      var x = cx + R * Math.cos(ang), y = cy + R * Math.sin(ang);
      var n = i + 1, v = vals[n];
      var st = lugState(v, target);
      var cls = 'lug tr-lug tr-' + st + (n === tuner.sel ? ' sel' : '');
      var aria = '러그 ' + n + (v != null ? ' ' + fmtHz(v) + ' ' + lugStateLabel(st) : ' (측정 전)');
      out += '<g class="' + cls + '" data-lug="' + n + '" data-state="' + st + '" role="button" tabindex="0" aria-pressed="' + (n === tuner.sel ? 'true' : 'false') + '" aria-label="' + esc(aria) + '">';
      out += '<circle class="tr-lug-c" cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="17"/>';
      out += '<text class="tr-lug-n" x="' + x.toFixed(1) + '" y="' + (y + (v != null ? -1.5 : 4.5)).toFixed(1) + '" text-anchor="middle">' + n + '</text>';
      if (v != null) out += '<text class="tr-lug-hz" x="' + x.toFixed(1) + '" y="' + (y + 9.5).toFixed(1) + '" text-anchor="middle">' + esc(fmtHz(v).replace(' Hz', '')) + '</text>';
      out += '</g>';
    }
    svg.innerHTML = out;
  }

  function tunerSummaryText() {
    var N = tuner.lugs, target = tunerTargetHz(), vals = tunerVals();
    var measured = 0, low = 0, ok = 0, high = 0, sumHz = 0, minDev = null, maxDev = null;
    for (var n = 1; n <= N; n++) {
      var v = vals[n];
      if (v == null) continue;
      measured++; sumHz += v;
      var dev = v - target;
      if (minDev === null || dev < minDev) minDev = dev;
      if (maxDev === null || dev > maxDev) maxDev = dev;
      var st = lugState(v, target);
      if (st === 'ok') ok++; else if (st === 'low') low++; else high++;
    }
    if (!measured) return '측정한 러그가 없어요. 러그를 누르고 Hz를 넣어 보세요.';
    return '측정 ' + measured + '/' + N + '개 · 평균 ' + fmtHz(sumHz / measured) + ' · 편차 ' + fmtDev(minDev) + ' ~ ' + fmtDev(maxDev) +
      ' · 일치 ' + ok + ' · 낮음 ' + low + ' · 높음 ' + high;
  }

  function renderTuner() {
    var d = tunerDrum(), tz = tunerTargetHz();
    var pbtn = document.querySelectorAll('#tunerPresets .chip');
    for (var i = 0; i < pbtn.length; i++) pbtn[i].setAttribute('aria-pressed', pbtn[i].getAttribute('data-drum') === tuner.drum ? 'true' : 'false');
    var tbtn = document.querySelectorAll('#tunerTensions .chip');
    for (var j = 0; j < tbtn.length; j++) tbtn[j].setAttribute('aria-pressed', tbtn[j].getAttribute('data-ten') === tuner.ten ? 'true' : 'false');
    var lbtn = document.querySelectorAll('#tunerLugs .chip');
    for (var k = 0; k < lbtn.length; k++) lbtn[k].setAttribute('aria-pressed', parseInt(lbtn[k].getAttribute('data-lugs'), 10) === tuner.lugs ? 'true' : 'false');
    $('tunerTargetHz').textContent = fmtHz(tz);
    $('tunerTargetNote').textContent = hzToNote(tz);
    var r = d[tuner.ten].r;
    $('tunerTargetMeta').textContent = '레조넌트 ' + r + ' Hz (' + hzToNote(r) + ') · 배터의 ' + (r / tz).toFixed(2) + '배 · ' + d.name;
    $('tunerTargetTip').textContent = 'Tune-Bot 참고치 · ' + d.ratio + ' · 목표 ±' + TUNER_TOL + ' Hz 안이면 일치예요.';
    $('tunerToneBtn').textContent = '기준음 듣기 · ' + fmtHz(tz) + ' (' + hzToNote(tz) + ')';
    $('tunerSelLab').textContent = '러그 ' + tuner.sel + ' 선택 · 목표 ' + fmtHz(tz) + ' (' + hzToNote(tz) + ')';
    renderTunerRing();
    $('tunerSummary').textContent = tunerSummaryText();
  }

  function tunerSelectLug(n) {
    if (n < 1 || n > tuner.lugs) return;
    tuner.sel = n;
    var v = tunerVals()[n];
    var inp = $('tunerHz');
    if (inp) inp.value = (v != null) ? String(v) : '';
    var err = $('tunerErr'); if (err) err.hidden = true;
    renderTuner();
  }

  function tunerApplyHz() {
    var inp = $('tunerHz'), err = $('tunerErr');
    var raw = inp ? String(inp.value).replace(',', '.') : '';
    var hz = parseFloat(raw);
    if (!isFinite(hz) || hz < 30 || hz > 600) {
      if (err) { err.textContent = '30~600 사이의 Hz를 넣어 주세요. 예: 291.5'; err.hidden = false; }
      return;
    }
    if (err) err.hidden = true;
    tunerVals()[tuner.sel] = Math.round(hz * 10) / 10;
    renderTuner();
  }

  function tunerResetVals() {
    tuner.store[tuner.drum] = {};
    var inp = $('tunerHz'); if (inp) inp.value = '';
    renderTuner();
  }

  /* 기준음 재생기 (100% 작동하는 백업): 부드러운 사인 + 감쇠 톤 */
  function tunerGetCtx() {
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    if (!tunerAudioCtx) tunerAudioCtx = new AC();
    if (tunerAudioCtx.state === 'suspended') { try { tunerAudioCtx.resume(); } catch (e) {} }
    return tunerAudioCtx;
  }
  function playTunerTone(hz) {
    var st = $('tunerToneState');
    var c = tunerGetCtx();
    if (!c) { if (st) st.textContent = '이 기기에서는 소리를 낼 수 없어요.'; return; }
    var t = c.currentTime + 0.03;
    var g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.5, t + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0008, t + 1.5);
    g.connect(c.destination);
    var o1 = c.createOscillator(); o1.type = 'sine'; o1.frequency.setValueAtTime(hz, t);
    o1.connect(g); o1.start(t); o1.stop(t + 1.6);
    var o2 = c.createOscillator(); o2.type = 'sine'; o2.frequency.setValueAtTime(hz * 2, t);
    var g2 = c.createGain(); g2.gain.value = 0.12; o2.connect(g2); g2.connect(g); o2.start(t); o2.stop(t + 0.9);
    var btn = $('tunerToneBtn');
    if (btn) btn.setAttribute('data-playing', 'true');
    if (st) st.textContent = '기준음 ' + fmtHz(hz) + ' (' + hzToNote(hz) + ') 재생 중…';
    setTimeout(function () {
      if (btn) btn.removeAttribute('data-playing');
      if (st) st.textContent = '기준음 ' + fmtHz(hz) + ' (' + hzToNote(hz) + ')을 들려줬어요.';
    }, 1500);
  }

  /* 마이크 실시간 Hz 감지 (getUserMedia + 50~450Hz 대역 필터 + 자기상관 기본 주파수) */
  function tunerShowMicMsg(msg) {
    var el = $('tunerMicMsg');
    if (!el) return;
    el.textContent = msg || '';
    el.hidden = !msg;
  }
  function stopTunerMic() {
    tuner.micOn = false;
    if (tuner.micRaf) { cancelAnimationFrame(tuner.micRaf); tuner.micRaf = 0; }
    if (tuner.micStream) { try { tuner.micStream.getTracks().forEach(function (tr) { tr.stop(); }); } catch (e) {} tuner.micStream = null; }
    if (tuner.micCtx) { try { tuner.micCtx.close(); } catch (e2) {} tuner.micCtx = null; }
    tuner.micSrc = null; tuner.micAnalyser = null; tuner.micBuf = null; tuner.micHz = 0; tuner.micHist = [];
    var btn = $('tunerMicBtn');
    if (btn) { btn.setAttribute('aria-pressed', 'false'); btn.textContent = '마이크로 측정 시작'; }
    var ap = $('tunerMicApply');
    if (ap) ap.hidden = true;
  }
  function tunerDetectHz(buf, sr) {
    var n = buf.length, i, rms = 0;
    for (i = 0; i < n; i++) rms += buf[i] * buf[i];
    rms = Math.sqrt(rms / n);
    if (rms < 0.01) return 0;
    // 2배 다운샘플 → 계산 가볍게
    var step = 2, m = Math.floor(n / step), b = new Float32Array(m);
    for (i = 0; i < m; i++) b[i] = (buf[i * step] + buf[i * step + 1]) * 0.5;
    var sr2 = sr / step;
    var minLag = Math.max(2, Math.floor(sr2 / 450));
    var maxLag = Math.min(m - 2, Math.ceil(sr2 / 50));
    var w = Math.min(m - maxLag, Math.floor(m * 0.6));
    if (w < 20) return 0;
    var c = new Float32Array(maxLag + 2), maxC = 0, lag;
    for (lag = minLag; lag <= maxLag; lag++) {
      var sum = 0, e1 = 0, e2 = 0;
      for (i = 0; i < w; i++) { var a = b[i], d = b[i + lag]; sum += a * d; e1 += a * a; e2 += d * d; }
      var den = Math.sqrt(e1 * e2) || 1;
      c[lag] = sum / den;
      if (c[lag] > maxC) maxC = c[lag];
    }
    if (maxC < 0.35) return 0;
    var bestLag = -1;
    for (lag = minLag + 1; lag <= maxLag - 1; lag++) {
      if (c[lag] >= maxC * 0.85 && c[lag] >= c[lag - 1] && c[lag] >= c[lag + 1]) { bestLag = lag; break; }
    }
    if (bestLag < 0) return 0;
    var y1 = c[bestLag - 1], y2 = c[bestLag], y3 = c[bestLag + 1];
    var aa = (y1 - 2 * y2 + y3) / 2, bb = (y3 - y1) / 2;
    var shift = aa ? -bb / (2 * aa) : 0;
    var lagRef = bestLag + Math.max(-1, Math.min(1, shift));
    var hz = sr2 / lagRef;
    return (hz >= 50 && hz <= 450) ? hz : 0;
  }
  function tunerMedian(arr) {
    var a = arr.slice().sort(function (x, y) { return x - y; });
    return a[Math.floor(a.length / 2)];
  }
  function tunerMicTick(ts) {
    if (!tuner.micOn || !tuner.micAnalyser) return;
    if (!ts || ts - tuner.micLastT >= 90) {
      tuner.micLastT = ts || 0;
      var an = tuner.micAnalyser, buf = tuner.micBuf;
      an.getFloatTimeDomainData(buf);
      var hz = tunerDetectHz(buf, tuner.micCtx.sampleRate);
      var live = $('tunerMicLive');
      if (hz) {
        tuner.micHist.push(hz);
        if (tuner.micHist.length > 7) tuner.micHist.shift();
        var med = tunerMedian(tuner.micHist);
        tuner.micHz = med;
        var tgt = tunerTargetHz(), st = lugState(med, tgt);
        if (live) live.textContent = '감지 ' + fmtHz(med) + ' (' + hzToNote(med) + ') · 목표 ' + fmtHz(tgt) + ' 대비 ' + fmtDev(med - tgt) + ' · ' + lugStateLabel(st);
        var ap = $('tunerMicApply'); if (ap) ap.hidden = false;
      } else if (live) {
        live.textContent = '소리를 기다리는 중… 러그 옆을 가볍게 두드려 보세요.';
      }
    }
    tuner.micRaf = requestAnimationFrame(tunerMicTick);
  }
  function startTunerMic() {
    tunerShowMicMsg('');
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function' || !AC) {
      tunerShowMicMsg(TUNER_MIC_FALLBACK);
      return;
    }
    var pr;
    try { pr = navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } }); }
    catch (e) { tunerShowMicMsg(TUNER_MIC_FALLBACK); stopTunerMic(); return; }
    if (!pr || typeof pr.then !== 'function') { tunerShowMicMsg(TUNER_MIC_FALLBACK); return; }
    pr.then(function (stream) {
      try {
        var c = new AC();
        var src = c.createMediaStreamSource(stream);
        var hp = c.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 50; hp.Q.value = 0.7;
        var lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 450; lp.Q.value = 0.7;
        var an = c.createAnalyser(); an.fftSize = 2048; an.smoothingTimeConstant = 0;
        src.connect(hp); hp.connect(lp); lp.connect(an);
        tuner.micStream = stream; tuner.micCtx = c; tuner.micSrc = src; tuner.micAnalyser = an;
        tuner.micBuf = new Float32Array(an.fftSize);
        tuner.micOn = true; tuner.micHist = []; tuner.micLastT = 0;
        var btn = $('tunerMicBtn');
        if (btn) { btn.setAttribute('aria-pressed', 'true'); btn.textContent = '마이크 측정 멈추기'; }
        liveReset();
        tuner.micRaf = requestAnimationFrame(tunerMicTick);
      } catch (err) {
        try { stream.getTracks().forEach(function (tr) { tr.stop(); }); } catch (e2) {}
        tunerShowMicMsg(TUNER_MIC_FALLBACK);
        stopTunerMic();
      }
    }, function () {
      tunerShowMicMsg(TUNER_MIC_FALLBACK);
      stopTunerMic();
    });
  }
  function liveReset() { var lv = $('tunerMicLive'); if (lv) lv.textContent = ''; return false; }

  function bindTunerEvents() {
    $('tunerPresets').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.chip') : null; if (!b) return;
      var key = b.getAttribute('data-drum');
      var d = null;
      for (var i = 0; i < TUNER_DRUMS.length; i++) if (TUNER_DRUMS[i].key === key) d = TUNER_DRUMS[i];
      if (!d) return;
      tuner.drum = d.key;
      tuner.lugs = d.lugs;
      tuner.sel = 1;
      var inp = $('tunerHz'); if (inp) inp.value = '';
      renderTuner();
    });
    $('tunerTensions').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.chip') : null; if (!b) return;
      var t = b.getAttribute('data-ten');
      if (t !== 'low' && t !== 'mid' && t !== 'high') return;
      tuner.ten = t;
      renderTuner();
    });
    $('tunerLugs').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.chip') : null; if (!b) return;
      var n = parseInt(b.getAttribute('data-lugs'), 10);
      if (n !== 6 && n !== 8 && n !== 10) return;
      tuner.lugs = n;
      if (tuner.sel > n) tuner.sel = 1;
      renderTuner();
    });
    $('tunerRing').addEventListener('click', function (e) {
      var g = e.target.closest ? e.target.closest('[data-lug]') : null; if (!g) return;
      tunerSelectLug(parseInt(g.getAttribute('data-lug'), 10));
    });
    $('tunerRing').addEventListener('keydown', function (e) {
      if (e.key !== 'Enter' && e.key !== ' ') return;
      var g = e.target.closest ? e.target.closest('[data-lug]') : null; if (!g) return;
      e.preventDefault();
      tunerSelectLug(parseInt(g.getAttribute('data-lug'), 10));
    });
    $('tunerApply').addEventListener('click', tunerApplyHz);
    $('tunerHz').addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); tunerApplyHz(); } });
    $('tunerReset').addEventListener('click', tunerResetVals);
    $('tunerToneBtn').addEventListener('click', function () { playTunerTone(tunerTargetHz()); });
    $('tunerMicBtn').addEventListener('click', function () { if (tuner.micOn) stopTunerMic(); else startTunerMic(); });
    $('tunerMicApply').addEventListener('click', function () {
      if (!tuner.micHz) return;
      tunerVals()[tuner.sel] = Math.round(tuner.micHz * 10) / 10;
      var inp = $('tunerHz'); if (inp) inp.value = String(tunerVals()[tuner.sel]);
      renderTuner();
    });
  }
  function initTuner() { renderTuner(); }

  /* ─────────── 초기 적용 ─────────── */
  function applySavedToCards() {
    var cards = document.querySelectorAll('#arcList .song');
    for (var i = 0; i < cards.length; i++) {
      var c = cards[i], id = c.getAttribute('data-id');
      var g = c.querySelector('.goal'), mm = c.querySelector('.memo');
      var gv = lsGet('pbpm_' + id); if (g && gv) g.value = gv;
      var mv = lsGet('pmemo_' + id); if (mm && mm) mm.value = mv;
    }
  }

  /* ─────────── 이벤트 연결 ─────────── */
  function bindEvents() {
    // 2개 메인 영역 전환
    var areaBtns = document.querySelectorAll('.area');
    for (var ai = 0; ai < areaBtns.length; ai++) {
      areaBtns[ai].addEventListener('click', function () {
        showArea(this.getAttribute('data-area'));
        window.scrollTo(0, 0);
      });
    }

    // 연습실 탭
    var tabBtns = document.querySelectorAll('.tab[data-tab]');
    for (var i = 0; i < tabBtns.length; i++) {
      tabBtns[i].addEventListener('click', function () {
        showTab(this.getAttribute('data-tab'));
        window.scrollTo(0, 0);
      });
    }

    // 플레이어
    $('playBtn').addEventListener('click', function () { if (pb.on) stopPlay(); else startPlay(); });
    $('bpmRange').addEventListener('input', function () { setBpm(this.value); });
    $('bpmDown').addEventListener('click', function () { setBpm(pb.bpm - 5); });
    $('bpmUp').addEventListener('click', function () { setBpm(pb.bpm + 5); });
    $('tgMetro').addEventListener('click', function () {
      pb.metro = !pb.metro; this.setAttribute('aria-pressed', pb.metro ? 'true' : 'false');
    });
    $('tgCount').addEventListener('click', function () {
      pb.count = !pb.count; this.setAttribute('aria-pressed', pb.count ? 'true' : 'false');
    });

    // 패턴 카드 선택 (리듬 연습 · 필인 연습)
    $('pats').addEventListener('click', function (e) {
      var card = e.target.closest ? e.target.closest('.pat') : null;
      if (card) selectPattern(card.getAttribute('data-key'));
    });
    $('patsFill').addEventListener('click', function (e) {
      var card = e.target.closest ? e.target.closest('.pat') : null;
      if (card) selectPattern(card.getAttribute('data-key'));
    });
    // 패드 연습: 카드 선택 · 분류 칩 · 참고 영상 열기/주소 복사
    $('patsPad').addEventListener('click', function (e) {
      var card = e.target.closest ? e.target.closest('.pat') : null;
      if (card) selectPattern(card.getAttribute('data-key'));
    });
    $('padChips').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.chip') : null; if (!b) return;
      fPad.cat = b.getAttribute('data-padcat') || 'all';
      var allChips = this.querySelectorAll('.chip');
      for (var k = 0; k < allChips.length; k++) setChip(allChips[k], allChips[k] === b);
      applyPadFilter();
    });
    $('padRefCopy').addEventListener('click', copyPadRef);
    // 패드 연습 유튜브 영상 196편: 바로가기 · 일치도/언어/카테고리 칩 · 검색 · 30편 더 보기 · 행 열기
    var pvJump = $('pvJump');
    if (pvJump) pvJump.addEventListener('click', function () {
      var sec = $('padVideos'); if (!sec) return;
      var top = sec.getBoundingClientRect().top + window.pageYOffset - stickyOffset() - 10;
      window.scrollTo({ top: top < 0 ? 0 : top, behavior: 'smooth' });
    });
    function bindPvChips(hostId, attr, key) {
      var host = $(hostId); if (!host) return;
      host.addEventListener('click', function (e) {
        var b = e.target.closest ? e.target.closest('.chip') : null; if (!b) return;
        fPv[key] = b.getAttribute(attr) || 'all';
        var allChips = host.querySelectorAll('.chip');
        for (var k = 0; k < allChips.length; k++) setChip(allChips[k], allChips[k] === b);
        fPv.limit = PV_PAGE;
        renderPadVideos();
      });
    }
    bindPvChips('pvGradeChips', 'data-pvgrade', 'grade');
    bindPvChips('pvLangChips', 'data-pvlang', 'lang');
    bindPvChips('pvCatChips', 'data-pvcat', 'cat');
    var pvQ = $('pvQ');
    if (pvQ) pvQ.addEventListener('input', function () {
      fPv.q = this.value; $('pvQClear').hidden = !this.value; fPv.limit = PV_PAGE; renderPadVideos();
    });
    if (pvQ) pvQ.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter' || e.isComposing) return;
      e.preventDefault(); fPv.q = this.value; fPv.limit = PV_PAGE; renderPadVideos();
    });
    var pvQC = $('pvQClear');
    if (pvQC) pvQC.addEventListener('click', function () {
      pvQ.value = ''; fPv.q = ''; this.hidden = true; fPv.limit = PV_PAGE; renderPadVideos(); pvQ.focus();
    });
    var pvMore = $('pvMore');
    if (pvMore) pvMore.addEventListener('click', function () { fPv.limit += PV_PAGE; renderPadVideos(); });
    // 필인 난이도 칩 (전체 / 기초 / 중급 / 고급)
    $('fillChips').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.chip') : null; if (!b) return;
      fFill.lv = b.getAttribute('data-lv') || 'all';
      var allChips = this.querySelectorAll('.chip');
      for (var k = 0; k < allChips.length; k++) setChip(allChips[k], allChips[k] === b);
      applyFillFilter();
    });

    // 1단계 큰 분류 세그먼트 (전체 채널 / 가요 / 팝·록 / 쉬운드럼·트로트 / CCM·찬양 / 내 유튜브) — 한 줄 가로 스크롤
    var segBtns = document.querySelectorAll('.segarc .segbtn');
    for (var s = 0; s < segBtns.length; s++) {
      segBtns[s].addEventListener('click', function () { setCategory(this.getAttribute('data-cat')); });
    }
    var segWrap = $('segArcTabs') || document.querySelector('.segarc');
    if (segWrap) segWrap.addEventListener('keydown', function (e) {
      var k = e.key;
      if (k !== 'ArrowRight' && k !== 'ArrowLeft' && k !== 'Home' && k !== 'End') return;
      var list = Array.prototype.slice.call(this.querySelectorAll('.segbtn'));
      var cur = list.indexOf(document.activeElement);
      if (cur === -1 || !list.length) return;
      e.preventDefault();
      var next = k === 'Home' ? 0 : (k === 'End' ? list.length - 1 : (cur + (k === 'ArrowRight' ? 1 : list.length - 1)) % list.length);
      list[next].focus();
      setCategory(list[next].getAttribute('data-cat'));
    });

    // 검색: 오늘의 아카이브
    var qArc = $('qArc');
    qArc.addEventListener('input', function () {
      fArc.q = this.value; $('qArcClear').hidden = !this.value; applyArc();
    });
    qArc.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter' || e.isComposing) return;
      e.preventDefault(); fArc.q = this.value; applyArc();
    });
    $('qArcClear').addEventListener('click', function () { qArc.value = ''; fArc.q = ''; this.hidden = true; applyArc(); qArc.focus(); });

    // 통합 검색: 현재 범위(전체 6,291곡 / 채널 / 카테고리)에서 즉시 AND 필터
    var qAll = $('qAll');
    qAll.addEventListener('input', function () {
      fAll.q = this.value; $('qAllClear').hidden = !this.value; applyAll();
    });
    qAll.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter' || e.isComposing) return;
      e.preventDefault(); fAll.q = this.value; applyAll();
    });
    $('qAllClear').addEventListener('click', function () { qAll.value = ''; fAll.q = ''; this.hidden = true; applyAll(); qAll.focus(); });

    // 오늘의 아카이브 필터 칩
    $('dateChips').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.chip') : null; if (!b) return;
      fArc.date = b.getAttribute('data-date');
      var all = this.querySelectorAll('.chip');
      for (var k = 0; k < all.length; k++) setChip(all[k], all[k] === b);
      applyArc();
    });
    $('genreChipsA').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.chip') : null; if (!b) return;
      fArc.g = b.getAttribute('data-g');
      var all = this.querySelectorAll('.chip');
      for (var k = 0; k < all.length; k++) setChip(all[k], all[k] === b);
      applyArc();
    });
    $('statChips').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.chip') : null; if (!b) return;
      fArc.st = b.getAttribute('data-st');
      var all = this.querySelectorAll('.chip');
      for (var k = 0; k < all.length; k++) setChip(all[k], all[k] === b);
      applyArc();
    });

    // 2단계 · 채널 선택 칩
    $('chChips').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.chip') : null; if (!b || b.hidden) return;
      setChannel(b.getAttribute('data-ch') || 'all');
    });
    // 전체 상태 상단 · 채널별 곡 수 요약 (누르면 그 채널로 바로 이동)
    $('chSummary').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.chsumitem') : null; if (!b || b.hidden) return;
      setChannel(b.getAttribute('data-chsum') || 'all');
    });
    // 50곡 더 보기
    $('moreBtn').addEventListener('click', function () {
      fAll.page += 1;
      renderPage(false);
      refreshStatusUI();
    });
    $('volChips').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.chip') : null; if (!b) return;
      fAll.vol = b.getAttribute('data-vol');
      var all = this.querySelectorAll('.chip');
      for (var k = 0; k < all.length; k++) setChip(all[k], all[k] === b);
      applyAll();
    });
    $('genreChipsB').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.chip') : null; if (!b) return;
      fAll.g = b.getAttribute('data-g');
      var all = this.querySelectorAll('.chip');
      for (var k = 0; k < all.length; k++) setChip(all[k], all[k] === b);
      applyAll();
    });
    $('archStatChips').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.chip') : null; if (!b) return;
      fAll.st = b.getAttribute('data-st');
      var all = this.querySelectorAll('.chip');
      for (var k = 0; k < all.length; k++) setChip(all[k], all[k] === b);
      applyAll();
    });

    // 오늘의 아카이브 카드: 목표 BPM · 메모 입력
    $('arcList').addEventListener('input', function (e) {
      var t = e.target;
      var card = t.closest ? t.closest('.song') : null; if (!card) return;
      var id = card.getAttribute('data-id');
      if (t.classList.contains('goal')) {
        var v = t.value.replace(/[^0-9]/g, '').slice(0, 3);
        if (v !== t.value) t.value = v;
        if (v) lsSet('pbpm_' + id, v); else lsDel('pbpm_' + id);
        refreshSummary();
      } else if (t.classList.contains('memo')) {
        if (t.value) lsSet('pmemo_' + id, t.value); else lsDel('pmemo_' + id);
        refreshSummary();
      }
    });

    // 요약 카드 필터
    $('sumDoing').addEventListener('click', function () { myFilter = 'doing'; refreshSummary(); });
    $('sumDone').addEventListener('click', function () { myFilter = 'done'; refreshSummary(); });

    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape') return;
      if ($('pdfSheet') && !$('pdfSheet').hidden) { closePdfReqSheet(); return; }
      if ($('memberGate') && !$('memberGate').hidden) { closeMemberGate(); return; }
      if (!$('scoreViewer').hidden) closeScoreViewer();
    });

    // PDF 요청(원클릭 자동 접수 + 복사) 하단 시트
    $('pdfClose').addEventListener('click', closePdfReqSheet);
    $('pdfScrim').addEventListener('click', closePdfReqSheet);
    if ($('pdfSubmit')) $('pdfSubmit').addEventListener('click', pdfSubmitRequest);
    $('pdfCopy').addEventListener('click', pdfReqCopy);
    $('pdfSheetMsg').addEventListener('click', pdfReqCopy);
    // GitHub Actions 자동 채보 (토큰을 저장한 기기 전용)
    if ($('pdfAutoGo')) $('pdfAutoGo').addEventListener('click', autoDispatch);
    if ($('pdfAutoClear')) $('pdfAutoClear').addEventListener('click', clearGhPat);
    if ($('pdfAutoReload')) $('pdfAutoReload').addEventListener('click', function () { location.reload(); });
    if ($('pdfPatOpen')) $('pdfPatOpen').addEventListener('click', function () { $('pdfPatBox').hidden = false; try { $('pdfPatInput').focus(); } catch (e) {} });
    if ($('pdfPatCancel')) $('pdfPatCancel').addEventListener('click', function () { $('pdfPatBox').hidden = true; });
    if ($('pdfPatSave')) $('pdfPatSave').addEventListener('click', saveGhPat);

    // 풀스크린 악보 뷰어 모달
    $('svClose').addEventListener('click', closeScoreViewer);
    $('svZoom100').addEventListener('click', function () { svSetZoom(100); });
    $('svZoom150').addEventListener('click', function () { svSetZoom(150); });
    $('svScroll').addEventListener('scroll', svUpdatePage);
    // 🔒 레슨·회원 전용 안내 모달
    if ($('mgClose')) $('mgClose').addEventListener('click', closeMemberGate);

    // 내 유튜브 아카이브: 미리보기 · 저장 · 검색 · 분류 · 시트
    $('ytUrl').addEventListener('input', ytUpdatePreview);
    $('ytForm').addEventListener('submit', ytSave);
    var ytQ = $('ytQ');
    ytQ.addEventListener('input', function () {
      ytFilter.q = this.value;
      $('ytQClear').hidden = !this.value;
      renderYt();
    });
    $('ytQClear').addEventListener('click', function () {
      ytQ.value = ''; ytFilter.q = ''; this.hidden = true; renderYt(); ytQ.focus();
    });
    $('ytCats').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.chip') : null; if (!b) return;
      ytFilter.cat = b.getAttribute('data-cat');
      var all = this.querySelectorAll('.chip');
      for (var k = 0; k < all.length; k++) setChip(all[k], all[k] === b);
      renderYt();
    });
    $('ytList').addEventListener('click', function (e) {
      var t = e.target;
      if (!t || !t.closest) return;
      var del = t.closest('[data-ytdel]');
      if (del) { ytDelete(del.getAttribute('data-ytdel')); return; }
      var cp = t.closest('[data-ytcopy]');
      if (cp) {
        var btn = cp, oldTxt = btn.textContent;
        copyTextToClipboard(cp.getAttribute('data-ytcopy'), function () {
          btn.textContent = '복사했어요';
          setTimeout(function () { btn.textContent = oldTxt; }, 1400);
        }, function () {
          btn.textContent = '주소 보기: ' + cp.getAttribute('data-ytcopy');
          setTimeout(function () { btn.textContent = oldTxt; }, 2600);
        });
        return;
      }
    });

    // 연습 일지: 추가
    $('jform').addEventListener('submit', function (ev) {
      ev.preventDefault();
      var d = $('jDate').value || todayStr();
      var sid = $('jSong').value, memo = ($('jMemo').value || '').trim();
      if ((!sid || sid === 'none') && !memo) { $('jMemo').focus(); return; }
      var info = (sid && sid !== 'none') ? SONGINFO[sid] : null;
      var ts = Date.now();
      var entry = { ts: ts, d: d, song: info ? info.id : '', sname: info ? (info.title + ' — ' + info.artist) : '', m: memo, done: false };
      lsSet('plog_' + ts, JSON.stringify(entry));
      $('jMemo').value = '';
      $('jSong').value = 'none';
      renderJournal();
    });
    // 연습 일지: 체크/삭제 (위임)
    $('jArea').addEventListener('click', function (e) {
      var item = e.target.closest ? e.target.closest('.jitem') : null; if (!item) return;
      var ts = item.getAttribute('data-ts');
      var key = 'plog_' + ts;
      if (e.target.closest('.jchk')) {
        try {
          var ent = JSON.parse(lsGet(key)); if (!ent) return;
          ent.done = !ent.done;
          lsSet(key, JSON.stringify(ent));
          renderJournal();
        } catch (err) {}
      } else if (e.target.closest('.jdel')) {
        lsDel(key);
        renderJournal();
      }
    });

    // 전역 위임: 🔒 레슨·회원 전용 안내 · 맛보기 악보 보기 · 연습 상태 칩(.st) · 리듬 배지(.rb)
    document.addEventListener('click', function (e) {
      var t = e.target;
      if (!t || !t.closest) return;
      var mg = t.closest('[data-member-gate]');
      if (mg) { openMemberGate(mg.getAttribute('data-member-gate')); return; }
      var ogb = t.closest('[data-orig-open]');
      if (ogb) { openScoreViewer(ogb.getAttribute('data-orig-open')); return; }
      var so = t.closest('[data-score-open]');
      if (so) { openScoreViewer(so.getAttribute('data-score-open')); return; }
      var pdfBtn = t.closest('.pdf');
      if (pdfBtn) {
        if (pdfBtn.classList.contains('req')) { openPdfReqSheet(pdfBtn); return; }
        if (pdfBtn.classList.contains('lock')) {
          var lockVid = pdfBtn.getAttribute('data-member-gate') || (pdfBtn.closest('[data-id]') ? pdfBtn.closest('[data-id]').getAttribute('data-id') : '');
          if (lockVid) openMemberGate(lockVid);
          return;
        }
        var host = pdfBtn.closest('[data-id]');
        if (host) openScoreViewer(host.getAttribute('data-id'));
        return;
      }
      var stBtn = t.closest('.st');
      if (stBtn) {
        // 패드 연습 영상(행): pad_<videoId> 키로 저장
        var pvHost = stBtn.closest('[data-pv-vid]');
        if (pvHost) { setPadStatus(pvHost.getAttribute('data-pv-vid'), stBtn.getAttribute('data-st')); return; }
        var host2 = stBtn.closest('[data-id]');
        if (host2) setStatus(host2.getAttribute('data-id'), stBtn.getAttribute('data-st'));
        return;
      }
      var rb = t.closest('.rb');
      if (rb) { var rk = rb.getAttribute('data-rk'); if (rk) selectPattern(rk, { reveal: true, bpm: rb.getAttribute('data-bpm') }); return; }
    });
  }

  /* ─────────── 시작 ─────────── */
  function init() {
    buildPatternCards();
    buildFillCards();
    buildPadCards();
    loadPadVideos();
    renderPadVideos();
    applyFillFilter();
    buildSongInfo();
    initChannelItems();
    migrateOldChannelKeys();
    ARC_LATEST = latestAddedDate();
    applySavedToCards();
    refreshStatusUI();
    refreshSummary();
    buildSongSelect();
    $('jDate').value = todayStr();
    renderJournal();
    buildYtRkOptions();
    renderYt();
    bindEvents();
    bindTunerEvents();
    initTuner();
    applyArc();
    var c0 = ssGet('jdrum_cat');
    setCategory((c0 === 'gayo' || c0 === 'pop' || c0 === 'easy' || c0 === 'ccm' || c0 === 'yt') ? c0 : 'all');

    // 이전 화면(세션) 복원: 영역 → 연습실 탭
    var a0 = ssGet('jdrum_area');
    showArea(a0 === 'archive' ? 'archive' : 'practice');
    var tab0 = ssGet('abcdrum_tab');
    if (tab0 && TABS.indexOf(tab0) !== -1) showTab(tab0); else showTab('tabPad');
    setNowPat(patternNameNow(), false);
    setPlayUI();
    updateAreaHeight();
    window.addEventListener('resize', updateAreaHeight);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
