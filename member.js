/*!
 * JDrum 회원 포털 — 완납 회원 전용 (화면 전용 악보 뷰어 + 4층 연습실 예약)
 *
 * · 모드 ① 체험(데모)  ?demo=1 — Supabase 호출 0회.
 *       완납 회원 최영미(데모) / 미납 회원 강혜영(데모) / 관리자 재오 님(데모) 3단계 전환
 * · 모드 ② 실전(live)  JDrum Supabase 프로젝트 연결 — 이메일·비밀번호 로그인
 *       · jd_my_member_status() · jd_room_calendar() · jd_room_book() · jd_room_cancel()
 *       · 악보는 비공개 버킷 jdrum-score-views 의 쪽 이미지를 5분 서명 URL 로 받아
 *         <canvas> 화면에만 그립니다(저장·다운로드·인쇄 버튼 없음 · 워터마크 · 인쇄 차단).
 *       · 원본 PDF(jdrum-scores) 다운로드 버튼은 관리자(role=owner · can_download=true)에게만
 *         DOM 자체를 만들지 않습니다(일반 회원 화면에는 버튼이 존재하지 않음).
 * · 표기: JDrum · JDrum 연습실 만 사용. 개인 전화번호·계좌번호·비밀 키 없음.
 * · 공개 publishable 키만 사용합니다(권한은 Supabase RLS·RPC가 강제).
 * · 뒤로가기: history.pushState/popstate + 헤더 ← 버튼 + Escape · Ctrl+B(입력창 밖)
 */
(function () {
  'use strict';

  /* ═════════════════════════ 설정 ═════════════════════════ */
  var CFG = window.JDRUM_MEMBER_CONFIG || window.JDRUM_ADMIN_SUPABASE || {
    url: 'https://nsmyphrgrxmpgsedvwvm.supabase.co',
    anonKey: 'sb_publishable_nQ0_4riY6ubIsRP_dW-IUA_yYajSK0M'
  };
  var PDF_BUCKET = 'jdrum-scores';            /* 원본 PDF — 관리자(owner) 전용 다운로드 */
  var VIEW_BUCKET = 'jdrum-score-views';      /* 화면 전용 쪽 이미지(WebP/PNG) — 완납 회원도 조회 가능 */
  var SIGNED_TTL_SEC = 300;                   /* 단기 서명 링크 5분 */
  var TAB_IDS = ['status', 'scores', 'room'];
  var INQUIRY_URL = 'https://www.spacecloud.kr/space/83678';
  var LS = {
    DEMO_FORCE: 'jdrum_member_demo_force',
    DEMO_ROLE: 'jdrum_member_demo_role',
    SESSION: 'jdrum_member_session_v1'
  };
  var ROOMS = [
    { id: 'r1', label: '1번 방 (드럼)', short: '1번 방' },
    { id: 'r2', label: '2번 방 (드럼)', short: '2번 방' },
    { id: 'r3', label: '3번 방 (드럼)', short: '3번 방' },
    { id: 'pad', label: '패드 연습실', short: '패드' },
    { id: 'vocal', label: '보컬·색소폰 연습실', short: '보컬·색소폰' }
  ];
  var ROOM_BY_ID = {};
  ROOMS.forEach(function (r) { ROOM_BY_ID[r.id] = r; });
  var WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토'];
  var SCORES = Array.isArray(window.JDRUM_MEMBER_SCORES) ? window.JDRUM_MEMBER_SCORES : [];

  /* ═════════════════════════ 상태 ═════════════════════════ */
  var S = {
    mode: 'live',                 /* 'demo' | 'live' */
    demoRole: 'paid',             /* 'paid' | 'unpaid' | 'owner' */
    tab: 'status',                /* 'status' | 'scores' | 'room' */
    histTop: 'tab',               /* 현재 히스토리 자리가 'tab' | 'sheet' | 'viewer' 인지 */
    depth: 1,                     /* 앱 안에서 쌓은 히스토리 깊이 (1 = 첫 탭 화면) */
    session: null,
    me: null,
    meError: '',
    loginBusy: false,
    loginEmail: '',
    scoresQuery: '',
    roomMonth: '',
    roomDay: '',
    calendar: null,
    calLoading: false,
    calError: '',
    bookingForm: null,
    sheet: null,
    viewer: null
  };

  /* ═════════════════════════ 날짜·시간 도우미 (KST 기준) ═════════════════════════ */
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function kstDate() { return new Date(Date.now() + 9 * 3600 * 1000); }
  function todayStr() {
    var d = kstDate();
    return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate());
  }
  function nowMinKst() {
    var d = kstDate();
    return d.getUTCHours() * 60 + d.getUTCMinutes();
  }
  function parseDs(ds) {
    var p = String(ds).split('-');
    return { y: +p[0], m: +p[1], d: +p[2] };
  }
  function addDays(ds, n) {
    var p = parseDs(ds);
    var d = new Date(Date.UTC(p.y, p.m - 1, p.d + n));
    return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate());
  }
  function monthOf(ds) { return String(ds).slice(0, 7); }
  function addMonths(ym, n) {
    var p = parseDs(ym + '-01');
    var d = new Date(Date.UTC(p.y, p.m - 1 + n, 1));
    return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1);
  }
  function daysInMonth(ym) {
    var p = parseDs(ym + '-01');
    return new Date(Date.UTC(p.y, p.m, 0)).getUTCDate();
  }
  function weekdayOf(ds) {
    var p = parseDs(ds);
    return new Date(Date.UTC(p.y, p.m - 1, p.d)).getUTCDay();
  }
  function fmtTime(min) {
    var h = Math.floor(min / 60), m = min % 60;
    return pad2(h) + ':' + pad2(m);
  }
  function fmtMonthKo(ym) {
    if (!ym) return '';
    var p = ym.split('-');
    return p[0] + '년 ' + (+p[1]) + '월';
  }
  function fmtDateKo(ds) {
    var p = parseDs(ds);
    return (+p.m) + '월 ' + p.d + '일 (' + WEEKDAYS[weekdayOf(ds)] + ')';
  }
  function fmtDayFromIso(iso) {
    var ds = String(iso || '').slice(0, 10);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(ds)) return '';
    var p = parseDs(ds);
    return p.y + '년 ' + (+p.m) + '월 ' + p.d + '일';
  }
  function fmtDur(dur) {
    if (dur >= 60) {
      var h = Math.floor(dur / 60), m = dur % 60;
      return h + '시간' + (m ? ' ' + m + '분' : '');
    }
    return dur + '분';
  }

  /* ═════════════════════════ 공통 도우미 ═════════════════════════ */
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }
  function $(sel, root) { return (root || document).querySelector(sel); }
  function won(n) {
    var v = Number(n);
    return isFinite(v) ? v.toLocaleString('ko-KR') : '';
  }
  var toastTimer = null;
  function toast(msg) {
    var el = document.getElementById('toast');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove('on'); }, 2400);
  }

  /* ═════════════════════════ 데모 데이터 (Supabase 호출 0) ═════════════════════════ */
  var DEMO_SEQ = 0;
  var demoStore = { bookings: [] };

  function demoMe(role) {
    var t = todayStr();
    if (role === 'owner') {
      /* 관리자(owner) — 모든 회원 악보 열람 + 원본 PDF 다운로드 버튼 표시 */
      return {
        authenticated: true,
        linked: true,
        name: '재오',
        role: 'owner',
        can_download: true,
        member_type: 'owner',
        member_type_label: '관리자(메인)',
        member_status: 'active',
        month: monthOf(t),
        payment_status: 'owner',
        paid_at: null,
        room_fee: null,
        is_score_active: true,
        can_book_room: true
      };
    }
    var paid = role !== 'unpaid';
    return {
      authenticated: true,
      linked: true,
      name: paid ? '최영미' : '강혜영',
      role: 'member',
      can_download: false,
      member_type: 'room_member',
      member_type_label: '4층 연습실 월회원',
      member_status: 'active',
      month: monthOf(t),
      payment_status: paid ? 'paid' : 'unpaid',
      paid_at: paid ? (t + 'T09:30:00+09:00') : null,
      room_fee: 100000,
      is_score_active: paid,
      can_book_room: paid
    };
  }

  /* 역할 구분 — 일반 회원 화면에는 다운로드 버튼을 만들지 않는다 */
  function isOwner(me) { return !!(me && me.role === 'owner' && me.can_download === true); }
  function isPaid(me) { return !!(me && me.can_book_room); }

  function demoSeedBookings() {
    var t = todayStr();
    var tm = monthOf(t);
    var defs = [
      { mine: true,  date: t,             room: 'r3',    start: 1080, end: 1170, memo: '퇴근 후 드럼 연습' },
      { mine: false, date: t,             room: 'r1',    start: 1140, end: 1230, memo: '' },
      { mine: false, date: t,             room: 'pad',   start: 840,  end: 900,  memo: '' },
      { mine: true,  date: addDays(t, 1), room: 'r1',    start: 660,  end: 750,  memo: '' },
      { mine: false, date: addDays(t, 1), room: 'r2',    start: 900,  end: 990,  memo: '' },
      { mine: false, date: addDays(t, 2), room: 'vocal', start: 1140, end: 1260, memo: '' },
      { mine: true,  date: addDays(t, 4), room: 'pad',   start: 600,  end: 660,  memo: '' },
      { mine: false, date: addDays(t, 6), room: 'r1',    start: 840,  end: 960,  memo: '' }
    ];
    var out = [];
    defs.forEach(function (d) {
      if (monthOf(d.date) !== tm) return;   /* 달을 넘어가면 이번 달 데모에서는 생략 */
      out.push({
        id: d.mine ? ('demo-own-' + (++DEMO_SEQ)) : null,
        booking_date: d.date,
        start_min: d.start,
        end_min: d.end,
        room: d.room,
        is_mine: !!d.mine,
        memo: d.memo || '',
        status: 'reserved',
        pay_status: d.mine ? 'member' : null,
        label: d.mine ? '내 예약' : '예약됨'
      });
    });
    return out;
  }

  /* 데모에서 보이는 예약 목록 — 미납(강혜영)에게는 모든 예약이 '다른 회원 예약'으로만 보임 */
  function demoVisibleBookings(role) {
    var paid = role !== 'unpaid';
    return demoStore.bookings.map(function (b) {
      var mine = paid && b.is_mine;
      return {
        id: mine ? b.id : null,
        booking_date: b.booking_date,
        start_min: b.start_min,
        end_min: b.end_min,
        room: b.room,
        is_mine: mine,
        memo: mine ? b.memo : '',
        status: 'reserved',
        pay_status: mine ? 'member' : null,
        label: mine ? '내 예약' : '예약됨'
      };
    });
  }

  function cmpBooking(a, b) {
    if (a.booking_date !== b.booking_date) return a.booking_date < b.booking_date ? -1 : 1;
    if (a.start_min !== b.start_min) return a.start_min - b.start_min;
    return String(a.room) < String(b.room) ? -1 : 1;
  }

  function demoCalendar(month) {
    var list = demoVisibleBookings(S.demoRole).filter(function (b) { return monthOf(b.booking_date) === month; });
    list.sort(cmpBooking);
    return {
      month: month,
      today: todayStr(),
      linked: true,
      can_book_room: S.demoRole !== 'unpaid',
      bookings: list
    };
  }

  function demoBook(f) {
    var err = validateBookingForm(f);
    if (err) throw new Error(err);
    var id = 'demo-own-' + (++DEMO_SEQ);
    demoStore.bookings.push({
      id: id, booking_date: f.date, start_min: f.start, end_min: f.end, room: f.room,
      is_mine: true, memo: String(f.memo || '').trim().slice(0, 80), status: 'reserved',
      pay_status: 'member', label: '내 예약'
    });
    return { ok: true, id: id };
  }

  function demoCancel(id) {
    var idx = -1;
    for (var i = 0; i < demoStore.bookings.length; i++) {
      if (demoStore.bookings[i].id === id && demoStore.bookings[i].is_mine) { idx = i; break; }
    }
    if (idx < 0) throw new Error('본인 예약만 취소할 수 있어요.');
    if (demoStore.bookings[idx].booking_date < todayStr()) throw new Error('이미 이용한 예약은 취소할 수 없어요.');
    demoStore.bookings.splice(idx, 1);
    return { ok: true, id: id };
  }

  /* ═════════════════════════ 실전(live) Supabase REST ═════════════════════════ */
  function apiUrl(path) { return String(CFG.url || '').replace(/\/+$/, '') + path; }
  function authHeaders(token) {
    return {
      'apikey': CFG.anonKey,
      'Authorization': 'Bearer ' + (token || CFG.anonKey),
      'Content-Type': 'application/json'
    };
  }
  function saveSession() {
    try {
      if (S.session) localStorage.setItem(LS.SESSION, JSON.stringify(S.session));
      else localStorage.removeItem(LS.SESSION);
    } catch (e) {}
  }
  function loadSession() {
    try {
      var raw = localStorage.getItem(LS.SESSION);
      if (!raw) return null;
      var s = JSON.parse(raw);
      if (s && s.access_token) return s;
    } catch (e) {}
    return null;
  }
  function clearSession() {
    try { localStorage.removeItem(LS.SESSION); } catch (e) {}
  }

  function friendlyError(e) {
    var m = (e && e.message) || '';
    if (/Failed to fetch|NetworkError|Load failed/i.test(m)) return '인터넷 연결을 확인한 뒤 다시 시도해 주세요.';
    if (/Could not find the function|schema cache/i.test(m)) return '회원 포털 준비(DB)가 아직 안 됐어요. 관리자에게 문의해 주세요.';
    return m || '요청을 처리하지 못했어요.';
  }

  async function liveRefresh() {
    if (!S.session || !S.session.refresh_token) {
      var e1 = new Error('세션이 만료됐어요. 다시 로그인해 주세요.'); e1.status = 401; throw e1;
    }
    var r = await fetch(apiUrl('/auth/v1/token?grant_type=refresh_token'), {
      method: 'POST', headers: authHeaders(null),
      body: JSON.stringify({ refresh_token: S.session.refresh_token })
    });
    var j = null; try { j = await r.json(); } catch (e) {}
    if (!r.ok || !j || !j.access_token) {
      var e2 = new Error('세션이 만료됐어요. 다시 로그인해 주세요.'); e2.status = 401; throw e2;
    }
    S.session.access_token = j.access_token;
    if (j.refresh_token) S.session.refresh_token = j.refresh_token;
    S.session.expires_at = Date.now() + (j.expires_in || 3600) * 1000;
    saveSession();
  }

  async function ensureToken() {
    if (!S.session) { var e = new Error('로그인이 필요해요.'); e.status = 401; throw e; }
    if (S.session.expires_at && S.session.expires_at - 60000 < Date.now()) {
      try { await liveRefresh(); } catch (e) { /* 아래 호출에서 401 이면 다시 처리 */ }
    }
  }

  async function rpc(name, body) {
    await ensureToken();
    var call = function () {
      return fetch(apiUrl('/rest/v1/rpc/' + name), {
        method: 'POST', headers: authHeaders(S.session.access_token), body: JSON.stringify(body || {})
      });
    };
    var r = await call();
    if (r.status === 401) { await liveRefresh(); r = await call(); }
    var text = await r.text();
    var j = null; try { j = text ? JSON.parse(text) : null; } catch (e) {}
    if (!r.ok) {
      var msg = (j && (j.message || j.error_description || j.error || j.hint)) || ('요청에 실패했어요 (' + r.status + ')');
      var err = new Error(msg); err.status = r.status; throw err;
    }
    return j;
  }

  /* 비공개 버킷의 단기 서명 URL(5분) 발급 — 성공 시 { url, exp } 반환 */
  async function signObject(bucket, path) {
    await ensureToken();
    var url = apiUrl('/storage/v1/object/sign/' + bucket + '/' + String(path).split('/').map(encodeURIComponent).join('/'));
    var call = function () {
      return fetch(url, {
        method: 'POST', headers: authHeaders(S.session.access_token),
        body: JSON.stringify({ expiresIn: SIGNED_TTL_SEC })
      });
    };
    var r = await call();
    if (r.status === 401) { await liveRefresh(); r = await call(); }
    var text = await r.text();
    var j = null; try { j = text ? JSON.parse(text) : null; } catch (e) {}
    if (!r.ok || !j || !j.signedURL) {
      var m = (j && (j.message || j.error || j.error_description)) || '';
      var err;
      if (r.status === 404 || /not found/i.test(m)) {
        err = new Error(bucket === VIEW_BUCKET
          ? '아직 이 곡의 화면 이미지가 저장소에 준비되지 않았어요. JDrum 연습실로 문의해 주세요.'
          : '아직 이 곡의 악보 파일이 저장소에 없어요. JDrum 연습실로 문의해 주세요.');
      } else if (/not authorized|permission|policy|row-level/i.test(m) || r.status === 403) {
        err = new Error('악보 열람 권한이 없어요. 이번 달 입금 확인 후 다시 시도해 주세요.');
      } else {
        err = new Error('악보 링크를 만들지 못했어요. 잠시 후 다시 시도해 주세요.');
      }
      err.status = r.status;
      throw err;
    }
    return {
      url: String(CFG.url).replace(/\/+$/, '') + '/storage/v1' + j.signedURL,
      exp: Date.now() + SIGNED_TTL_SEC * 1000
    };
  }

  async function loadMe() {
    var res = await rpc('jd_my_member_status', {});
    S.me = (res && typeof res === 'object') ? res : null;
    if (!S.roomMonth) S.roomMonth = monthOf((S.me && S.me.month) || todayStr());
    if (!S.roomDay) S.roomDay = todayStr();
    return S.me;
  }

  function loginErrorText(j, status) {
    var d = (j && (j.error_description || j.msg || j.message || j.error)) || '';
    var s = String(d).toLowerCase();
    if (s.indexOf('invalid login') >= 0 || s.indexOf('invalid_grant') >= 0) return '이메일 또는 비밀번호가 맞지 않아요.';
    if (s.indexOf('email not confirmed') >= 0) return '이메일 확인이 아직 안 됐어요. JDrum 연습실로 문의해 주세요.';
    if (status === 429 || s.indexOf('rate') >= 0) return '잠시 후 다시 시도해 주세요. (요청이 너무 많아요)';
    return d ? ('로그인하지 못했어요: ' + d) : '로그인하지 못했어요. 잠시 후 다시 시도해 주세요.';
  }

  async function doLogin() {
    if (S.loginBusy) return;
    var emailEl = $('#loginEmail'), pwEl = $('#loginPw'), errEl = $('#loginErr'), btn = $('#loginBtn');
    var email = ((emailEl && emailEl.value) || '').trim();
    var pw = (pwEl && pwEl.value) || '';
    if (!email || !pw) {
      if (errEl) errEl.textContent = '이메일과 비밀번호를 모두 입력해 주세요.';
      return;
    }
    S.loginBusy = true;
    if (btn) { btn.disabled = true; btn.textContent = '로그인 중…'; }
    if (errEl) errEl.textContent = '';
    var j = null, r = null;
    try {
      r = await fetch(apiUrl('/auth/v1/token?grant_type=password'), {
        method: 'POST', headers: authHeaders(null),
        body: JSON.stringify({ email: email, password: pw })
      });
      try { j = await r.json(); } catch (e) {}
    } catch (e) {
      S.loginBusy = false;
      if (errEl) errEl.textContent = '인터넷 연결을 확인한 뒤 다시 시도해 주세요.';
      if (btn) { btn.disabled = false; btn.textContent = '로그인'; }
      return;
    }
    if (!r.ok || !j || !j.access_token) {
      S.loginBusy = false;
      if (errEl) errEl.textContent = loginErrorText(j, r.status);
      if (btn) { btn.disabled = false; btn.textContent = '로그인'; }
      return;
    }
    S.session = {
      access_token: j.access_token,
      refresh_token: j.refresh_token || '',
      expires_at: Date.now() + (j.expires_in || 3600) * 1000,
      email: (j.user && j.user.email) || email,
      user_id: (j.user && j.user.id) || ''
    };
    saveSession();
    S.loginEmail = email;
    S.loginBusy = false;
    S.me = null; S.meError = ''; S.calendar = null; S.tab = 'status';
    document.body.classList.remove('no-tabs');
    await afterLogin();
  }

  async function afterLogin() {
    try {
      await loadMe();
      S.meError = '';
    } catch (e) {
      if (e && e.status === 401) {
        clearSession(); S.session = null; S.me = null;
      } else {
        S.meError = friendlyError(e);
      }
    }
    render();
  }

  function doLogout() {
    var tok = S.session && S.session.access_token;
    clearSession();
    closeViewer(true);
    closeSheet(true);
    S.session = null; S.me = null; S.meError = ''; S.calendar = null; S.tab = 'status';
    S.histTop = 'tab';
    try { history.replaceState(histState('status', null, S.depth || 1), ''); } catch (e) {}
    if (tok) {
      try {
        fetch(apiUrl('/auth/v1/logout'), { method: 'POST', headers: authHeaders(tok) }).catch(function () {});
      } catch (e) {}
    }
    render();
    syncBackButton();
  }

  /* ═════════════════════════ 예약 검증 ═════════════════════════ */
  function findConflict(f) {
    var list;
    if (S.mode === 'demo') {
      list = demoVisibleBookings(S.demoRole);
    } else {
      if (!S.calendar || monthOf(f.date) !== S.calendar.month) return null;   /* 다른 달은 서버가 최종 확인 */
      list = S.calendar.bookings || [];
    }
    for (var i = 0; i < list.length; i++) {
      var b = list[i];
      if (b.booking_date === f.date && b.room === f.room && b.start_min < f.end && b.end_min > f.start) return b;
    }
    return null;
  }

  function validateBookingForm(f) {
    var t = todayStr();
    if (!f || !f.date) return '날짜를 선택해 주세요.';
    if (f.date < t) return '지난 날짜는 예약할 수 없어요. 오늘 이후 날짜를 선택해 주세요.';
    if (f.date > addDays(t, 90)) return '예약은 오늘부터 90일 안의 날짜만 가능해요.';
    if (!ROOM_BY_ID[f.room]) return '연습실 방을 선택해 주세요.';
    if (f.start == null || f.end == null) return '이용 시간을 선택해 주세요.';
    if (f.end - f.start < 30) return '30분 이상 선택해 주세요.';
    if (f.end - f.start > 720) return '한 번에 최대 12시간까지 예약할 수 있어요.';
    if (f.date === t && f.start < nowMinKst()) return '이미 지난 시간대예요. 다음 시간대를 선택해 주세요.';
    if (findConflict(f)) return '이미 예약된 시간이에요. 다른 시간을 선택해 주세요.';
    return '';
  }

  function startOptionsFor(day) {
    var minS = 480;   /* 08:00 */
    if (day === todayStr()) minS = Math.max(480, Math.ceil((nowMinKst() + 1) / 30) * 30);
    var arr = [];
    for (var m = minS; m <= 1380; m += 30) arr.push(m);
    return arr;
  }
  function endOptionsFor(start) {
    var arr = [];
    var maxE = Math.min(1440, start + 720);
    for (var m = start + 30; m <= maxE; m += 30) arr.push(m);
    return arr;
  }
  function defaultStart(day) {
    if (day === todayStr()) {
      var m = Math.ceil((nowMinKst() + 1) / 30) * 30;
      return Math.max(480, m);
    }
    return 600;   /* 10:00 */
  }

  /* ═════════════════════════ 화면 — 공통 조각 ═════════════════════════ */
  function lockCard(me, where) {
    if (me && me.linked === false) {
      return '<div class="lockcard" id="lockCard"><span class="lic">🔒</span><div>' +
        '<b>아직 회원 연결 전이에요</b>' +
        '<small>로그인은 됐지만 연결된 회원 정보가 아직 없어요. JDrum 연습실로 문의해 주시면 바로 연결해 드려요.</small>' +
        '<button type="button" class="lkbtn" data-inquiry="1">JDrum 연습실에 문의 ›</button></div></div>';
    }
    var msg = where === 'room'
      ? '이번 달 회비 입금이 확인되면 4층 연습실 예약을 바로 할 수 있어요.'
      : '이번 달 회비 입금이 확인되면 회원 악보 ' + SCORES.length + '곡이 자동으로 열려요.';
    return '<div class="lockcard" id="lockCard"><span class="lic">🔒</span><div>' +
      '<b>지금은 미납 상태예요 · 입금 확인 후 자동 오픈</b>' +
      '<small>' + msg + '</small>' +
      '<button type="button" class="lkbtn" data-inquiry="1">JDrum 연습실에 문의 ›</button></div></div>';
  }

  function inquiryCard() {
    return '<div class="card listcard"><button type="button" class="rowbtn" id="btnInquiry"><span class="rib">💬</span>' +
      '<span class="rt"><b>JDrum 연습실에 문의</b><small>입금 확인 · 계정 발급 · 비밀번호 재설정</small></span>' +
      '<span class="chev">›</span></button></div>';
  }

  /* ═════════════════════════ 화면 — 헤더·탭바 ═════════════════════════ */
  function headerView(me) {
    var pill;
    if (!me) pill = '<span class="pill mute">불러오는 중</span>';
    else if (isOwner(me)) pill = '<span class="pill owner" id="rolePill">👑 관리자</span>';
    else if (!me.linked) pill = '<span class="pill warn">연결 대기</span>';
    else if (me.can_book_room) pill = '<span class="pill ok">완납</span>';
    else pill = '<span class="pill warn">미납</span>';

    var demo = '';
    if (S.mode === 'demo') {
      var roles = [
        { id: 'paid', b: '완납 회원', s: '최영미(데모)', aria: '완납 · 최영미(데모)' },
        { id: 'unpaid', b: '미납 회원', s: '강혜영(데모)', aria: '미납 · 강혜영(데모)' },
        { id: 'owner', b: '관리자', s: '재오 님(데모)', aria: '관리자 · 재오 님(데모)' }
      ];
      demo = '<div class="demobar" id="demoBar">' +
        '<div class="demotext"><span class="tag">체험(데모) 모드</span> 실제 계정·데이터와 상관없어요</div>' +
        '<div class="seg seg3" role="group" aria-label="데모 회원 전환">' +
        roles.map(function (r) {
          var on = S.demoRole === r.id;
          return '<button type="button" class="segbtn' + (on ? ' on' : '') + '" data-demo-role="' + r.id + '" aria-pressed="' + on + '" aria-label="' + r.aria + '"><b>' + r.b + '</b><small>' + r.s + '</small></button>';
        }).join('') +
        '</div>' +
        '<div class="demohint">완납·미납 회원은 다운로드 버튼 숨김 · 관리자만 원본 PDF 다운로드 표시</div>' +
        '</div>';
    }
    var backShown = backAvailable();
    return '<header class="top"><div class="brandrow">' +
      '<button type="button" class="backbtn" id="btnBack" aria-label="이전 화면으로" title="뒤로 (Esc · Ctrl+B)"' + (backShown ? '' : ' hidden') + '>←</button>' +
      '<div class="brand"><span class="bmark">JDrum</span><span class="bsub">회원 포털</span></div>' +
      pill + '</div>' + demo + '</header>';
  }

  function tabbarView() {
    var tabs = [
      { id: 'status', ic: '👤', label: '내 상태' },
      { id: 'scores', ic: '🔒', label: '회원 악보' },
      { id: 'room', ic: '🥁', label: '4층 연습실' }
    ];
    var btns = tabs.map(function (t) {
      var on = S.tab === t.id;
      return '<button type="button" class="tabbtn" role="tab" id="tab-' + t.id + '" data-tab="' + t.id + '" aria-selected="' + on + '" aria-label="' + t.ic + ' ' + t.label + '">' +
        '<span class="tic" aria-hidden="true">' + t.ic + '</span><span>' + t.label + '</span></button>';
    }).join('');
    return '<nav class="tabbar" aria-label="회원 포털 메뉴"><div class="inner" role="tablist">' + btns + '</div></nav>';
  }

  /* ═════════════════════════ 탭 1 — 내 상태 ═════════════════════════ */
  function statusPane(me) {
    if (!me) return '<section class="tabpane" id="pane-status"><div class="loadingline">회원 정보를 불러오는 중…</div></section>';

    if (me.linked === false) {
      return '<section class="tabpane" id="pane-status">' +
        '<div class="card hero"><p class="eyebrow">로그인됨</p><h1 class="hero-name">회원 연결 대기</h1>' +
        '<div class="badge warn big">! 아직 회원 정보와 연결되지 않았어요</div>' +
        '<p class="hero-desc">로그인은 됐지만 이 계정에 연결된 회원 정보가 아직 없어요. JDrum 연습실로 문의해 주시면 바로 연결해 드려요.</p></div>' +
        inquiryCard() +
        (S.mode === 'live' ? '<div class="logoutwrap"><button type="button" class="btn subtle" id="btnLogout">로그아웃</button></div>' : '') +
        '</section>';
    }

    var paid = !!me.can_book_room;
    if (isOwner(me)) {
      return '<section class="tabpane" id="pane-status">' +
        '<div class="card hero" id="ownerHero">' +
        '<p class="eyebrow">' + esc(fmtMonthKo(me.month)) + ' · ' + esc(me.member_type_label || '관리자(메인)') + '</p>' +
        '<h1 class="hero-name">' + esc(me.name) + ' 님</h1>' +
        '<div class="badge big ok" id="statusBadge">👑 관리자 · 전체 권한</div>' +
        '<p class="hero-desc">모든 회원 악보를 화면 전용 뷰어로 열 수 있어요. 뷰어에서 <b>원본 PDF 다운로드(관리자 전용)</b> 버튼이 보이고, 일반 회원 화면에는 그 버튼이 만들어지지 않아요.</p>' +
        '<dl class="kv">' +
        '<div><dt>회원 유형</dt><dd>관리자(메인)</dd></div>' +
        '<div><dt>악보 열람</dt><dd>' + SCORES.length + '곡 · 화면 전용 뷰어</dd></div>' +
        '<div><dt>원본 PDF 다운로드</dt><dd>관리자 전용</dd></div>' +
        '</dl></div>' +
        '<div class="quickgrid">' +
        '<button type="button" class="quick" data-goto="scores"><span class="qic">🔒</span><b>회원 악보</b><small>' + SCORES.length + '곡 · 다운로드 버튼 표시</small></button>' +
        '<button type="button" class="quick" data-goto="room"><span class="qic">🥁</span><b>4층 연습실</b><small>예약 추가 · 취소</small></button>' +
        '</div>' +
        inquiryCard() +
        (S.mode === 'live' ? '<div class="logoutwrap"><button type="button" class="btn subtle" id="btnLogout">로그아웃</button></div>' : '') +
        '</section>';
    }
    var badge = paid ? '✓ 완납 · 전체 이용 가능' : '! 미납 · 입금 확인 후 자동 오픈';
    var desc = paid
      ? '이번 달 악보 ' + SCORES.length + '곡 열람과 4층 연습실 예약이 모두 열려 있어요.'
      : '이번 달 회비 입금이 확인되면 악보 열람과 4층 연습실 예약이 자동으로 열려요.';
    var feeTxt = (me.room_fee != null) ? (won(me.room_fee) + '원') : '-';
    var paidDay = me.paid_at ? fmtDayFromIso(me.paid_at) : '';

    var h = '<section class="tabpane" id="pane-status">' +
      '<div class="card hero">' +
      '<p class="eyebrow">' + esc(fmtMonthKo(me.month)) + ' · ' + esc(me.member_type_label || '회원') + '</p>' +
      '<h1 class="hero-name">' + esc(me.name) + ' 님</h1>' +
      '<div class="badge big ' + (paid ? 'ok' : 'warn') + '" id="statusBadge">' + badge + '</div>' +
      '<p class="hero-desc">' + desc + '</p>' +
      '<dl class="kv">' +
      '<div><dt>이번 달 회비</dt><dd>' + esc(feeTxt) + '</dd></div>' +
      '<div><dt>납부 상태</dt><dd>' + (paid ? '입금 확인 완료' : '입금 확인 대기') + '</dd></div>' +
      (paid && paidDay ? '<div><dt>입금 확인일</dt><dd>' + esc(paidDay) + '</dd></div>' : '') +
      '</dl></div>' +
      '<div class="quickgrid">' +
      '<button type="button" class="quick" data-goto="scores"><span class="qic">🔒</span><b>회원 악보</b><small>' + (paid ? SCORES.length + '곡 열람 가능' : '미납 — 잠금 상태') + '</small></button>' +
      '<button type="button" class="quick" data-goto="room"><span class="qic">🥁</span><b>4층 연습실</b><small>' + (paid ? '예약 추가 · 취소' : '미납 — 잠금 상태') + '</small></button>' +
      '</div>' +
      inquiryCard() +
      (S.mode === 'live' ? '<div class="logoutwrap"><button type="button" class="btn subtle" id="btnLogout">로그아웃</button></div>' : '') +
      '</section>';
    return h;
  }

  /* ═════════════════════════ 탭 2 — 회원 악보 ═════════════════════════ */
  function filterScores(q) {
    var t = String(q || '').trim().toLowerCase();
    if (!t) return SCORES;
    var parts = t.split(/\s+/);
    return SCORES.filter(function (s) {
      var hay = (s.title + ' ' + s.artist + ' ' + s.no).toLowerCase();
      return parts.every(function (p) { return hay.indexOf(p) >= 0; });
    });
  }

  function scoreCountText(n, q) {
    return String(q || '').trim() ? ('검색 결과 ' + n + '곡') : ('전체 ' + n + '곡');
  }

  function scoreRowsHtml(list, paid) {
    if (!list.length) return '<li class="score-empty">검색 결과가 없어요. 다른 곡명으로 검색해 보세요.</li>';
    return list.map(function (s) {
      var meta = esc(s.artist || '아티스트 미상');
      if (s.pages) meta += ' · ' + s.pages + '쪽';
      if (s.version) meta += ' · ' + esc(s.version);
      return '<li class="score-row' + (paid ? '' : ' locked') + '" role="button" tabindex="0" data-score="' + esc(s.id) + '" aria-label="' + esc(s.title) + (paid ? ' 악보 열기' : ' 잠김') + '">' +
        '<span class="sno">' + s.no + '</span>' +
        '<span class="sinfo"><b class="stitle">' + esc(s.title) + '</b><small class="smeta">' + meta + '</small></span>' +
        '<span class="sact">' + (paid ? '열기 ›' : '🔒') + '</span></li>';
    }).join('');
  }

  function scoresPane(me) {
    var paid = !!(me && me.can_book_room);
    var q = S.scoresQuery;
    var list = filterScores(q);
    var h = '<section class="tabpane" id="pane-scores">' +
      '<div class="panehead"><h2>🔒 회원 악보</h2>' +
      '<p class="sub">채보 완료 ' + SCORES.length + '곡 · 완납 회원 전용 · 화면에서만 보기(저장·인쇄 불가) · 링크는 5분마다 갱신</p></div>';
    if (!paid) h += lockCard(me, 'scores');
    h += '<div class="searchwrap">' +
      '<input id="scoreSearch" type="search" inputmode="search" autocomplete="off" enterkeyhint="search" placeholder="곡명 또는 아티스트 검색" aria-label="악보 검색" value="' + esc(q) + '">' +
      '<button type="button" class="searchclear" id="scoreClear" aria-label="검색어 지우기"' + (q ? '' : ' hidden') + '>✕</button>' +
      '</div>' +
      '<p class="scorecount" id="scoreCount">' + scoreCountText(list.length, q) + '</p>' +
      '<ul class="scorelist" id="scoreList">' + scoreRowsHtml(list, paid) + '</ul>' +
      '<p class="footnote">악보는 화면 전용 뷰어로만 열려요. 저장·인쇄·외부 공유는 할 수 없어요.</p>' +
      '</section>';
    return h;
  }

  function updateScoreList() {
    var list = filterScores(S.scoresQuery);
    var paid = !!(S.me && S.me.can_book_room);
    var cnt = document.getElementById('scoreCount');
    if (cnt) cnt.textContent = scoreCountText(list.length, S.scoresQuery);
    var ul = document.getElementById('scoreList');
    if (ul) ul.innerHTML = scoreRowsHtml(list, paid);
    var clr = document.getElementById('scoreClear');
    if (clr) clr.hidden = !S.scoresQuery;
  }

  /* ═════════════════════════ 탭 3 — 4층 연습실 ═════════════════════════ */
  function bookingRowHtml(b, paid) {
    var mine = !!b.is_mine;
    var room = ROOM_BY_ID[b.room] || { label: String(b.room || '') };
    var dur = b.end_min - b.start_min;
    return '<li class="bk' + (mine ? ' mine' : '') + '" data-room="' + esc(b.room) + '" data-mine="' + (mine ? '1' : '0') + '">' +
      '<span class="bktime"><b>' + fmtTime(b.start_min) + '–' + fmtTime(b.end_min) + '</b><small>' + fmtDur(dur) + '</small></span>' +
      '<span class="bkinfo"><span class="bkroom">' + esc(room.label) + '</span>' +
      '<span class="bkbadge ' + (mine ? 'mine' : 'other') + '">' + (mine ? '내 예약' : '예약됨') + '</span>' +
      (mine && b.memo ? '<small class="bkmemo">' + esc(b.memo) + '</small>' : '') +
      '</span>' +
      (mine && b.id && paid ? '<button type="button" class="cancel" data-cancel="' + esc(b.id) + '">취소</button>' : '') +
      '</li>';
  }

  function roomBodyHtml(me) {
    if (S.calLoading) return '<div class="loadingline">예약 현황을 불러오는 중…</div>';
    if (S.calError) {
      return '<div class="dayempty">예약 현황을 불러오지 못했어요.<br><small>' + esc(S.calError) + '</small><br>' +
        '<button type="button" class="btn ghost" id="btnCalRetry" style="margin-top:10px">다시 불러오기</button></div>';
    }
    var cal = S.calendar;
    if (!cal) return '<div class="loadingline">예약 현황을 불러오는 중…</div>';

    var month = cal.month || S.roomMonth;
    var today = cal.today || todayStr();
    var day = S.roomDay || today;
    if (monthOf(day) !== month) day = (month === monthOf(today)) ? today : (month + '-01');
    S.roomDay = day;
    var paid = !!(me && me.can_book_room);
    var bookings = cal.bookings || [];

    var byDay = {};
    bookings.forEach(function (b) { (byDay[b.booking_date] = byDay[b.booking_date] || []).push(b); });

    var first = weekdayOf(month + '-01');
    var nDays = daysInMonth(month);
    var cells = '';
    for (var i = 0; i < first; i++) cells += '<span class="daycell empty" aria-hidden="true"></span>';
    for (var d = 1; d <= nDays; d++) {
      var ds = month + '-' + pad2(d);
      var bs = byDay[ds] || [];
      var own = 0;
      bs.forEach(function (x) { if (x.is_mine) own++; });
      var oth = bs.length - own;
      var dots = '';
      for (var k = 0; k < Math.min(own, 3); k++) dots += '<i class="dot own"></i>';
      for (var k2 = 0; k2 < Math.min(oth, 3); k2++) dots += '<i class="dot"></i>';
      var cls = 'daycell' + (ds === day ? ' sel' : '') + (ds === today ? ' today' : '') + (weekdayOf(ds) === 0 ? ' sun' : '');
      cells += '<button type="button" class="' + cls + '" data-day="' + ds + '" aria-label="' + d + '일' + (bs.length ? ', 예약 ' + bs.length + '건' : '') + '"' + (ds === day ? ' aria-current="date"' : '') + '>' +
        '<span class="dn">' + d + '</span><span class="dots">' + dots + '</span></button>';
    }

    var dayList = (byDay[day] || []).slice().sort(cmpBooking);
    var ownCount = 0;
    dayList.forEach(function (x) { if (x.is_mine) ownCount++; });
    var rows = dayList.length
      ? dayList.map(function (b) { return bookingRowHtml(b, paid); }).join('')
      : '<li class="dayempty">이 날은 아직 예약이 없어요.' + (paid ? '<br>아래 버튼으로 새 예약을 추가해 보세요.' : '') + '</li>';
    var dayCountTxt = ownCount ? ('내 예약 ' + ownCount + '건') : (dayList.length ? ('예약 ' + dayList.length + '건') : '');

    return '<div class="card cal">' +
      '<div class="calhead">' +
      '<button type="button" id="prevMonth" aria-label="이전 달">‹</button>' +
      '<b id="calMonth">' + esc(fmtMonthKo(month)) + '</b>' +
      '<button type="button" id="nextMonth" aria-label="다음 달">›</button>' +
      '</div>' +
      '<div class="calgrid weekday" aria-hidden="true"><span>일</span><span>월</span><span>화</span><span>수</span><span>목</span><span>금</span><span>토</span></div>' +
      '<div class="calgrid days" id="calDays">' + cells + '</div>' +
      '<div class="legend"><span class="lg own"></span>내 예약<span class="lg other"></span>예약됨</div>' +
      '</div>' +
      '<div class="dayhead"><b id="dayTitle">' + esc(fmtDateKo(day)) + '</b><span class="daycount" id="dayCount">' + esc(dayCountTxt) + '</span></div>' +
      '<ul class="daylist" id="dayList">' + rows + '</ul>' +
      (paid ? '<div class="fabwrap"><button type="button" class="btn primary big" id="btnAddBooking">＋ 새 예약 추가</button></div>' : '') +
      '<p class="calnote">' + (paid ? '취소는 이용 전 예약의 [취소] 버튼으로 할 수 있어요.' : '입금이 확인되면 예약 추가 버튼이 열려요.') + '</p>';
  }

  function roomPane(me) {
    var paid = !!(me && me.can_book_room);
    var h = '<section class="tabpane" id="pane-room">' +
      '<div class="panehead"><h2>🥁 4층 연습실</h2>' +
      '<p class="sub">내 예약은 진하게 · 다른 회원 예약은 ‘예약됨’으로 표시돼요</p></div>';
    if (!paid) h += lockCard(me, 'room');
    h += '<div id="roomBody">' + roomBodyHtml(me) + '</div></section>';
    return h;
  }

  function refreshRoomBody() {
    if (S.tab !== 'room') return;
    var el = document.getElementById('roomBody');
    if (!el) { render(); return; }
    el.innerHTML = roomBodyHtml(S.me);
  }

  async function ensureCalendar(force) {
    if (S.mode === 'demo') {
      S.calendar = demoCalendar(S.roomMonth);
      S.calLoading = false;
      S.calError = '';
      refreshRoomBody();
      return;
    }
    if (!force && S.calendar && S.calendar.month === S.roomMonth) { refreshRoomBody(); return; }
    S.calLoading = true; S.calError = ''; refreshRoomBody();
    try {
      var res = await rpc('jd_room_calendar', { p_month: S.roomMonth });
      S.calendar = res;
    } catch (e) {
      if (e && e.status === 401) { clearSession(); S.session = null; S.me = null; render(); return; }
      S.calError = friendlyError(e);
    }
    S.calLoading = false;
    refreshRoomBody();
  }

  function changeMonth(delta) {
    S.roomMonth = addMonths(S.roomMonth, delta);
    var t = todayStr();
    S.roomDay = (S.roomMonth === monthOf(t)) ? t : (S.roomMonth + '-01');
    ensureCalendar(true);
  }

  /* ═════════════════════════ 히스토리(뒤로가기) ═════════════════════════
     탭 전환 · 시트 · 뷰어를 열 때마다 history.pushState 로 한 칸씩 쌓고,
     popstate(브라우저 뒤로가기) · 헤더 ← 버튼 · Escape · Ctrl+B 로 되돌아갑니다. */
  function histState(tab, layer, depth) { return { jdrum: true, tab: tab, layer: layer || null, depth: depth || 1 }; }
  function currentLayer() { return S.viewer ? 'viewer' : (S.sheet ? 'sheet' : null); }
  function backAvailable() { return !!S.viewer || !!S.sheet || S.tab !== 'status' || S.histTop !== 'tab'; }

  function syncBackButton() {
    var b = document.getElementById('btnBack');
    if (!b) return;
    var show = backAvailable();
    b.hidden = !show;
    b.disabled = !show;
    b.setAttribute('aria-hidden', show ? 'false' : 'true');
  }

  function initHistory() {
    try {
      /* 진입점은 가드 자리로 바꿔 두고, 그 위에 현재 화면을 하나 쌓는다
         → 맨 앞 화면에서 뒤로가기를 눌러도 앱 밖으로 나가지 않고 머무름 */
      history.replaceState({ jdrum: true, guard: true }, '');
      history.pushState(histState(S.tab, null, 1), '');
    } catch (e) {}
    S.histTop = 'tab';
    S.depth = 1;
  }

  function histPush(layer) {
    S.histTop = layer || 'tab';
    S.depth = (S.depth || 1) + 1;
    try { history.pushState(histState(S.tab, layer || null, S.depth), ''); } catch (e) {}
  }

  /* 사용자의 뒤로가기 요청 — 앱 안 히스토리가 있으면 한 칸 되돌리고(모달이면 모달만),
     첫 화면이면 그대로 머무릅니다. */
  function histBack() {
    var d = (history.state && history.state.depth) || S.depth || 1;
    if (d > 1) { try { history.back(); return; } catch (e) {} }
    if (S.viewer) { closeViewer(true); return; }
    if (S.sheet) { closeSheet(true); return; }
    if (S.tab !== 'status') { switchTab('status', true); return; }
  }

  function onPopState(ev) {
    var st = ev.state || {};
    if (st.guard) {
      /* 맨 앞 가드 자리 — 앱을 닫지 않고 현재 화면 자리를 다시 채운다 */
      S.histTop = currentLayer() || 'tab';
      try { history.pushState(histState(S.tab, currentLayer(), S.depth || 1), ''); } catch (e) {}
      syncBackButton();
      return;
    }
    var layer = st.layer || null;
    if (S.viewer && layer !== 'viewer') closeViewer(true);
    else if (S.sheet && layer !== 'sheet') closeSheet(true);
    S.histTop = (layer === 'sheet' || layer === 'viewer') ? layer : 'tab';
    S.depth = st.depth || 1;
    if (st.tab && TAB_IDS.indexOf(st.tab) >= 0 && st.tab !== S.tab) switchTab(st.tab, true);
    syncBackButton();
  }

  /* ═════════════════════════ 시트(모달) ═════════════════════════ */
  function openSheet(kind, opts) {
    var replacing = !!S.sheet;
    S.sheet = { kind: kind, opts: opts || {} };
    renderSheet();
    document.documentElement.classList.add('sheet-open');
    if (!replacing) histPush('sheet');
    syncBackButton();
  }

  /* 시트 닫기 — 사용자가 닫으면(✕ · 닫기 · 배경 · Esc) 히스토리도 한 칸 되돌린다 */
  function closeSheet(fromHistory) {
    var had = !!S.sheet;
    S.sheet = null;
    var root = document.getElementById('sheetRoot');
    if (root) root.innerHTML = '';
    document.documentElement.classList.remove('sheet-open');
    if (had && !fromHistory && S.histTop === 'sheet') {
      S.histTop = 'tab';
      try { history.back(); } catch (e) {}
    }
    syncBackButton();
  }

  function renderSheet() {
    var root = document.getElementById('sheetRoot');
    if (!root) return;
    if (!S.sheet) { root.innerHTML = ''; document.documentElement.classList.remove('sheet-open'); return; }
    var inner = '';
    switch (S.sheet.kind) {
      case 'booking': inner = bookingSheetHtml(); break;
      case 'cancel': inner = cancelSheetHtml(); break;
      case 'inquiry': inner = inquirySheetHtml(); break;
      case 'forgot': inner = forgotSheetHtml(); break;
      case 'locked': inner = lockedSheetHtml(); break;
      default: inner = '';
    }
    root.innerHTML = '<div class="sheet-backdrop" id="sheetBackdrop"><div class="sheet" role="dialog" aria-modal="true">' + inner + '</div></div>';
    bindSheet();
  }

  function sheetHead(title, desc) {
    return '<div class="sheet-grab"></div>' +
      '<div class="sheetrel"><h3>' + title + '</h3>' + (desc ? '<p class="sdesc">' + desc + '</p>' : '') +
      '<button type="button" class="sheet-x" data-sheet-close aria-label="닫기">✕</button></div>';
  }

  function inquirySheetHtml() {
    return sheetHead('JDrum 연습실에 문의', '입금 확인 · 계정 발급 · 비밀번호 재설정은 JDrum 연습실로 문의해 주세요.') +
      '<div class="sheet-actions">' +
      '<a class="btn primary big" href="' + INQUIRY_URL + '" target="_blank" rel="noopener">JDrum 연습실 문의 열기</a>' +
      '<button type="button" class="btn ghost" data-sheet-close>닫기</button></div>';
  }

  function forgotSheetHtml() {
    return sheetHead('비밀번호를 잊으셨나요?', '가입하신 이메일 주소를 확인해 주세요. 비밀번호 재설정은 JDrum 연습실로 문의해 주시면 새 비밀번호를 보내드려요.') +
      '<div class="sheet-actions">' +
      '<a class="btn primary big" href="' + INQUIRY_URL + '" target="_blank" rel="noopener">JDrum 연습실 문의 열기</a>' +
      '<button type="button" class="btn ghost" data-sheet-close>닫기</button></div>';
  }

  function lockedSheetHtml() {
    var o = S.sheet.opts || {};
    var me = S.me;
    var unlinked = me && me.linked === false;
    var title = unlinked ? '아직 회원 연결 전이에요' : '지금은 미납 상태예요';
    var body = unlinked
      ? '로그인은 됐지만 연결된 회원 정보가 아직 없어요. JDrum 연습실로 문의해 주시면 바로 연결해 드려요.'
      : '이번 달 회비 입금이 확인되면 ' + (o.score ? ('이 곡을 포함한 악보 ' + SCORES.length + '곡') : ('회원 악보 ' + SCORES.length + '곡')) + '과 4층 연습실 예약이 자동으로 열려요.';
    return sheetHead('🔒 ' + esc(title), esc(body)) +
      (o.score ? '<p class="sdesc"><b>' + esc(o.score.title) + '</b> · ' + esc(o.score.artist || '아티스트 미상') + '</p>' : '') +
      '<div class="sheet-actions">' +
      '<a class="btn primary big" href="' + INQUIRY_URL + '" target="_blank" rel="noopener">JDrum 연습실 문의 열기</a>' +
      '<button type="button" class="btn ghost" data-sheet-close>닫기</button></div>';
  }

  /* ═════════════════════════ 화면 전용 악보 뷰어 ═════════════════════════
     · 새 탭 PDF 대신 풀스크린 모달에서 쪽 이미지를 <canvas> 로 그려 화면에만 보여 줍니다.
     · 저장·다운로드·인쇄 버튼은 관리자(owner)일 때만 DOM 에 만듭니다(회원 화면에는 0개).
     · 흐릿한 대각선 워터마크 오버레이(이름 · 날짜 · JDrum 회원 전용) · 우클릭/드래그/인쇄 차단. */
  function findScore(id) {
    for (var i = 0; i < SCORES.length; i++) { if (SCORES[i].id === id) return SCORES[i]; }
    return null;
  }

  function viewPagePath(score, n) { return 'views/' + score.id + '/p' + n + '.webp'; }

  function viewerWatermarkText() {
    var name = (S.me && S.me.name) ? S.me.name : '회원';
    return name + ' · ' + todayStr() + ' · JDrum 회원 전용';
  }

  function buildViewerWatermark() {
    var el = document.getElementById('viewerWatermark');
    if (!el) return;
    var txt = esc(viewerWatermarkText());
    var rows = 14, cols = 3, h = '';
    for (var r = 0; r < rows; r++) {
      h += '<div class="wm-row">';
      for (var c = 0; c < cols; c++) h += '<span class="wm-t">' + txt + '</span>';
      h += '</div>';
    }
    el.innerHTML = '<div class="wm-inner">' + h + '</div>';
  }

  function openViewer(score) {
    if (S.viewer) return;
    var pages = Math.max(1, parseInt(score.pages, 10) || 1);
    S.viewer = {
      score: score, pages: pages, page: 1, zoom: 100,
      cache: {}, urls: {}, expAt: Date.now() + SIGNED_TTL_SEC * 1000,
      error: '', loadToken: 0, dlBusy: false, timer: null
    };
    renderViewer();
    document.documentElement.classList.add('viewer-open');
    histPush('viewer');
    S.viewer.timer = setInterval(tickViewer, 1000);
    tickViewer();
    syncBackButton();
    loadViewerPage(1);
  }

  function closeViewer(fromHistory) {
    var v = S.viewer;
    if (v) {
      if (v.timer) { try { clearInterval(v.timer); } catch (e) {} }
      var keys = Object.keys(v.cache || {});
      for (var i = 0; i < keys.length; i++) {
        var src = v.cache[keys[i]];
        if (src && typeof src.close === 'function') { try { src.close(); } catch (e) {} }
      }
    }
    var root = document.getElementById('viewerRoot');
    if (root) root.innerHTML = '';
    document.documentElement.classList.remove('viewer-open');
    S.viewer = null;
    if (v && !fromHistory && S.histTop === 'viewer') {
      S.histTop = 'tab';
      try { history.back(); } catch (e) {}
    }
    syncBackButton();
  }

  function renderViewer() {
    var v = S.viewer;
    var root = document.getElementById('viewerRoot');
    if (!root) return;
    if (!v) { root.innerHTML = ''; return; }
    var s = v.score;
    var owner = isOwner(S.me);
    var meta = esc(s.artist || '아티스트 미상') + ' · ' + v.pages + '쪽' + (s.version ? ' · ' + esc(s.version) : '');
    var dlTxt = '⬇️ 원본 PDF 다운로드 (관리자 전용)';
    /* ↓ 관리자에게만 만들어지는 버튼 — 일반 회원 DOM 에는 존재하지 않는다 */
    var dlTop = owner ? '<button type="button" class="viewer-dl" data-viewer-download>' + dlTxt + '</button>' : '';
    var dlBottom = owner ? '<button type="button" class="viewer-dlbig" data-viewer-download>' + dlTxt + '</button>' : '';
    root.innerHTML =
      '<div class="viewer" id="viewerModal" role="dialog" aria-modal="true" aria-label="회원 악보 화면 전용 뷰어">' +
        '<div class="viewer-top">' +
          '<div class="viewer-headrow">' +
            '<button type="button" class="viewer-ic" data-viewer-back aria-label="뒤로 가기">←</button>' +
            '<div class="viewer-title"><b>' + esc(s.title) + '</b><small>' + meta + '</small></div>' +
            '<button type="button" class="viewer-ic" data-viewer-close aria-label="뷰어 닫기">✕</button>' +
          '</div>' +
          '<div class="viewer-subrow">' +
            '<span class="viewer-ind" id="viewerPageInd">1 / ' + v.pages + '</span>' +
            '<span class="viewer-secure">🔒 화면 전용 · 저장·인쇄 불가</span>' +
            (owner ? '<span class="viewer-ownertag">👑 관리자 모드</span>' : '') +
          '</div>' +
          dlTop +
        '</div>' +
        '<div class="viewer-scroll" id="viewerScroll">' +
          '<div class="viewer-paper" id="viewerPaper">' +
            '<canvas id="viewerCanvas" class="viewer-canvas" width="10" height="10" draggable="false" aria-label="' + esc(s.title) + ' 악보 화면"></canvas>' +
            '<div class="viewer-watermark" id="viewerWatermark" aria-hidden="true"></div>' +
            '<div class="viewer-overlay" id="viewerOverlay"><div class="viewer-spin">쪽을 불러오는 중…</div></div>' +
          '</div>' +
        '</div>' +
        '<div class="viewer-bottom">' +
          '<div class="viewer-tools">' +
            '<div class="viewer-zoom" role="group" aria-label="확대 비율">' +
              '<button type="button" data-viewer-zoom="100" aria-pressed="true" class="on">100%</button>' +
              '<button type="button" data-viewer-zoom="150" aria-pressed="false">150%</button>' +
            '</div>' +
            '<div class="viewer-nav">' +
              '<button type="button" id="viewerPrev" data-viewer-prev>‹ 이전</button>' +
              '<button type="button" id="viewerNext" data-viewer-next>다음 ›</button>' +
            '</div>' +
          '</div>' +
          dlBottom +
          '<div class="viewer-noterow">' +
            '<p class="viewer-note" id="viewerNote">🔒 화면 전용 · 저장·인쇄 불가</p>' +
            '<button type="button" class="viewer-reload" id="viewerReload" hidden>🔄 다시 열기</button>' +
          '</div>' +
        '</div>' +
      '</div>';
    buildViewerWatermark();
    updateViewerChrome();
  }

  function updateViewerChrome() {
    var v = S.viewer; if (!v) return;
    var ind = document.getElementById('viewerPageInd');
    if (ind) ind.textContent = v.page + ' / ' + v.pages;
    var prev = document.getElementById('viewerPrev');
    var next = document.getElementById('viewerNext');
    if (prev) prev.disabled = (v.page <= 1);
    if (next) next.disabled = (v.page >= v.pages);
    var zs = document.querySelectorAll('#viewerRoot [data-viewer-zoom]');
    for (var i = 0; i < zs.length; i++) {
      var on = parseInt(zs[i].getAttribute('data-viewer-zoom'), 10) === v.zoom;
      zs[i].setAttribute('aria-pressed', on ? 'true' : 'false');
      if (on) zs[i].classList.add('on'); else zs[i].classList.remove('on');
    }
  }

  /* 5분(300초) 서명 링크 만료 카운트다운 */
  function tickViewer() {
    var v = S.viewer; if (!v) return;
    var left = Math.max(0, Math.round((v.expAt - Date.now()) / 1000));
    var note = document.getElementById('viewerNote');
    var rb = document.getElementById('viewerReload');
    if (note) {
      note.textContent = left > 0
        ? ('🔒 화면 전용 · 저장·인쇄 불가 · ' + Math.floor(left / 60) + ':' + pad2(left % 60) + ' 후 링크 만료')
        : '⏱ 5분 열람 링크가 만료됐어요 — [다시 열기]를 눌러 주세요';
    }
    if (rb) rb.hidden = left > 0;
  }

  function viewerOverlay(kind, msg) {
    var ov = document.getElementById('viewerOverlay');
    if (!ov) return;
    if (kind === 'hide') { ov.hidden = true; return; }
    ov.hidden = false;
    if (kind === 'error') {
      ov.innerHTML = '<div>' + esc(msg || '쪽을 불러오지 못했어요.') + '</div>' +
        '<button type="button" class="retry" data-viewer-retry>다시 시도</button>';
    } else {
      ov.innerHTML = '<div class="viewer-spin">' + esc(msg || '쪽을 불러오는 중…') + '</div>';
    }
  }

  function viewerFitWidth() {
    var sc = document.getElementById('viewerScroll');
    if (!sc) return 340;
    return Math.max(220, sc.clientWidth - 20);
  }

  function drawViewerCanvas() {
    var v = S.viewer; if (!v) return;
    var src = v.cache[v.page]; if (!src) return;
    var cv = document.getElementById('viewerCanvas'); if (!cv) return;
    var sw = src.width || src.naturalWidth, sh = src.height || src.naturalHeight;
    if (!sw || !sh) return;
    var cssW = Math.round(viewerFitWidth() * (v.zoom / 100));
    var cssH = Math.round(cssW * sh / sw);
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    var bw = Math.min(2400, Math.round(cssW * dpr));
    var bh = Math.max(1, Math.round(bw * sh / sw));
    cv.width = bw; cv.height = bh;
    cv.style.width = cssW + 'px'; cv.style.height = cssH + 'px';
    var ctx = cv.getContext('2d');
    ctx.fillStyle = '#FFFFFF'; ctx.fillRect(0, 0, bw, bh);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(src, 0, 0, bw, bh);
  }

  /* 화면 전용 버킷(jdrum-score-views)의 쪽 이미지 — 5분 서명 URL 로만 받음 */
  async function viewerSignedView(n) {
    var v = S.viewer;
    var cur = v.urls[n];
    if (cur && cur.exp - Date.now() > 5000) return cur.url;
    var r = await signObject(VIEW_BUCKET, viewPagePath(v.score, n));
    if (S.viewer !== v) throw new Error('뷰어가 닫혔어요.');
    v.urls[n] = r;
    v.expAt = (v.expAt && v.expAt > Date.now()) ? Math.min(v.expAt, r.exp) : r.exp;
    return r.url;
  }

  async function loadViewerImage(url) {
    var res;
    try {
      res = await fetch(url, { method: 'GET', cache: 'no-store' });
    } catch (e) {
      throw new Error('악보 화면 이미지를 불러오지 못했어요. 인터넷 연결을 확인해 주세요.');
    }
    if (!res.ok) {
      if (res.status === 400 || res.status === 403 || res.status === 404) throw new Error('악보 화면 이미지를 열 권한이 없어요. 이번 달 입금 확인 후 다시 시도해 주세요.');
      throw new Error('악보 화면 이미지를 불러오지 못했어요. 잠시 후 다시 시도해 주세요.');
    }
    var blob = await res.blob();
    if (typeof createImageBitmap === 'function') {
      try { return await createImageBitmap(blob); } catch (e) { /* 아래 img 방식으로 */ }
    }
    return await new Promise(function (resolve, reject) {
      var u = URL.createObjectURL(blob);
      var im = new Image();
      im.onload = function () { URL.revokeObjectURL(u); resolve(im); };
      im.onerror = function () { URL.revokeObjectURL(u); reject(new Error('악보 화면 이미지를 읽지 못했어요.')); };
      im.src = u;
    });
  }

  /* 체험(데모)용 예시 악보 쪽 그림 — 실제 악보 대신 캔버스에 그립니다 */
  function buildDemoPageCanvas(score, n) {
    var W = 820, H = 1160;
    var c = document.createElement('canvas'); c.width = W; c.height = H;
    var g = c.getContext('2d');
    g.fillStyle = '#FFFFFF'; g.fillRect(0, 0, W, H);
    g.strokeStyle = '#D9DCE1'; g.lineWidth = 2; g.strokeRect(12, 12, W - 24, H - 24);
    g.fillStyle = '#111214';
    g.font = '800 34px Pretendard, "Noto Sans KR", sans-serif';
    g.fillText(String(score.title || '').slice(0, 30), 44, 80);
    g.font = '600 22px Pretendard, "Noto Sans KR", sans-serif';
    g.fillStyle = '#5F646C';
    g.fillText((score.artist || '아티스트 미상') + ' · ' + (score.pages || 1) + '쪽' + (score.version ? ' · ' + score.version : ''), 44, 118);
    var y = 180;
    for (var sys = 0; sys < 6; sys++) {
      g.strokeStyle = '#111214'; g.lineWidth = 2;
      for (var i = 0; i < 5; i++) { g.beginPath(); g.moveTo(44, y + i * 11); g.lineTo(W - 44, y + i * 11); g.stroke(); }
      g.lineWidth = 2.4;
      for (var b = 0; b < 5; b++) {
        var x = 44 + b * ((W - 88) / 4);
        g.beginPath(); g.moveTo(x, y); g.lineTo(x, y + 44); g.stroke();
      }
      g.fillStyle = '#111214';
      for (var k = 0; k < 18; k++) {
        var nx = 54 + k * ((W - 118) / 18);
        var ny = y + 4 + ((k * 7 + sys * 3) % 34);
        g.beginPath(); g.ellipse(nx, ny, 5.5, 4, -0.35, 0, Math.PI * 2); g.fill();
        g.lineWidth = 1.6;
        g.beginPath(); g.moveTo(nx + 5, ny); g.lineTo(nx + 5, ny - 22); g.stroke();
      }
      y += 148;
    }
    g.fillStyle = '#8B919B'; g.font = '700 20px Pretendard, "Noto Sans KR", sans-serif';
    g.fillText('체험(데모) 화면 · 실제 회원 악보 대신 예시 그림', 44, H - 70);
    g.fillText(n + ' / ' + (score.pages || 1), W - 110, H - 34);
    return c;
  }

  async function loadViewerPage(n) {
    var v = S.viewer; if (!v) return;
    n = Math.max(1, Math.min(v.pages, n));
    v.page = n;
    v.loadToken = (v.loadToken || 0) + 1;
    var token = v.loadToken;
    updateViewerChrome();
    viewerOverlay('loading', '쪽을 불러오는 중…');
    try {
      var src = v.cache[n];
      if (!src) {
        if (S.mode === 'demo') {
          src = buildDemoPageCanvas(v.score, n);
        } else {
          var u = await viewerSignedView(n);
          src = await loadViewerImage(u);
        }
        v.cache[n] = src;
      }
      if (S.viewer !== v || v.loadToken !== token) return;
      v.error = '';
      drawViewerCanvas();
      var sc = document.getElementById('viewerScroll');
      if (sc) sc.scrollTo(0, 0);
      viewerOverlay('hide');
      tickViewer();
      maybeProbeNextPage(v);
    } catch (e) {
      if (S.viewer !== v || v.loadToken !== token) return;
      if (e && e.status === 401) { closeViewer(true); doLogout(); return; }
      v.error = friendlyError(e);
      viewerOverlay('error', v.error);
    }
  }

  /* 마지막 쪽에 도달하면 다음 쪽(p{n+1}.webp)이 저장소에 있는지 조용히 확인한다.
     · 목록의 쪽수(scores-data)보다 실제 PDF 쪽수가 많을 때 자동으로 쪽수를 늘려 준다.
     · 없으면(404) 그대로 두고 아무 안내도 하지 않는다. */
  function maybeProbeNextPage(v) {
    if (S.mode === 'demo') return;
    if (v.page !== v.pages || v.probeBusy) return;
    v.probeBusy = true;
    (async function () {
      try {
        var next = v.page + 1;
        if (v.cache[next]) { if (S.viewer === v) { v.pages = next; updateViewerChrome(); } return; }
        var u = await viewerSignedView(next);
        if (S.viewer !== v) return;
        var src = await loadViewerImage(u);
        if (S.viewer !== v) return;
        v.cache[next] = src;
        if (next > v.pages) { v.pages = next; updateViewerChrome(); }
      } catch (e) {
        /* 다음 쪽이 없으면 지금 쪽수가 마지막 */
      } finally {
        v.probeBusy = false;
      }
    })();
  }

  function viewerGo(delta) {
    var v = S.viewer; if (!v) return;
    var n = v.page + delta;
    if (n < 1 || n > v.pages) return;
    loadViewerPage(n);
  }

  function setViewerZoom(z) {
    var v = S.viewer; if (!v) return;
    if (z !== 100 && z !== 150) return;
    if (v.zoom === z) return;
    v.zoom = z;
    updateViewerChrome();
    drawViewerCanvas();
  }

  async function viewerReload() {
    var v = S.viewer; if (!v) return;
    v.urls = {};
    v.expAt = Date.now() + SIGNED_TTL_SEC * 1000;
    delete v.cache[v.page];
    await loadViewerPage(v.page);
  }

  function pdfFileName(score) {
    var t = String(score.title || 'score').replace(/[\\/:*?"<>|]+/g, ' ').replace(/\s+/g, ' ').trim();
    return (t || 'score') + (score.version ? ' ' + score.version : '') + '.pdf';
  }

  /* 관리자(owner) 전용 — 원본 PDF(jdrum-scores) 5분 서명 URL 로 다운로드 */
  async function ownerDownloadPdf() {
    var v = S.viewer; if (!v) return;
    if (!isOwner(S.me)) { toast('원본 PDF 다운로드는 관리자만 할 수 있어요.'); return; }
    if (v.dlBusy) return;
    if (S.mode === 'demo') { toast('체험(데모) 모드예요 — 실제 파일은 내려받지 않아요'); return; }
    v.dlBusy = true;
    var btns = document.querySelectorAll('#viewerRoot [data-viewer-download]');
    for (var i = 0; i < btns.length; i++) { btns[i].disabled = true; btns[i].textContent = '원본 PDF 링크를 만드는 중…'; }
    var restore = function () {
      var bs = document.querySelectorAll('#viewerRoot [data-viewer-download]');
      for (var j = 0; j < bs.length; j++) { bs[j].disabled = false; bs[j].textContent = '⬇️ 원본 PDF 다운로드 (관리자 전용)'; }
      if (S.viewer) S.viewer.dlBusy = false;
    };
    try {
      var r = await signObject(PDF_BUCKET, v.score.path);
      try {
        var resp = await fetch(r.url, { method: 'GET', cache: 'no-store' });
        if (!resp.ok) throw new Error('download fetch');
        var blob = await resp.blob();
        var burl = URL.createObjectURL(blob);
        var a = document.createElement('a');
        a.href = burl;
        a.download = pdfFileName(v.score);
        a.rel = 'noopener';
        document.body.appendChild(a);
        a.click();
        if (a.parentNode) a.parentNode.removeChild(a);
        setTimeout(function () { URL.revokeObjectURL(burl); }, 10000);
        toast('원본 PDF 를 내려받았어요 (관리자 전용)');
      } catch (e2) {
        window.open(r.url, '_blank', 'noopener');
      }
    } catch (e) {
      if (e && e.status === 401) { closeViewer(true); doLogout(); return; }
      toast(friendlyError(e));
    } finally {
      restore();
    }
  }

  /* ── 예약 추가 시트 ── */
  function bookingSheetHtml() {
    var f = S.bookingForm;
    var t = todayStr();
    var maxD = addDays(t, 90);

    var starts = startOptionsFor(f.date);
    if (!starts.length) starts = [480];
    if (starts.indexOf(f.start) < 0) f.start = starts[0];
    var ends = endOptionsFor(f.start);
    if (ends.indexOf(f.end) < 0) {
      var want = Math.min(f.start + 90, 1440);
      f.end = ends.indexOf(want) >= 0 ? want : ends[ends.length - 1];
    }
    var msg = validateBookingForm(f);
    var dur = f.end - f.start;

    var roomOpts = ROOMS.map(function (r) {
      return '<option value="' + r.id + '"' + (r.id === f.room ? ' selected' : '') + '>' + esc(r.label) + '</option>';
    }).join('');
    var startOpts = starts.map(function (m) {
      return '<option value="' + m + '"' + (m === f.start ? ' selected' : '') + '>' + fmtTime(m) + '</option>';
    }).join('');
    var endOpts = ends.map(function (m) {
      return '<option value="' + m + '"' + (m === f.end ? ' selected' : '') + '>' + fmtTime(m) + '</option>';
    }).join('');
    var presets = [60, 90, 120].map(function (n) {
      return '<button type="button" data-preset="' + n + '"' + (dur === n ? ' aria-pressed="true"' : '') + '>' + (n === 60 ? '1시간' : n === 90 ? '1시간 30분' : '2시간') + '</button>';
    }).join('');

    return '<div class="sheet-grab"></div>' +
      '<div class="sheetrel"><h3>새 예약 추가</h3><p class="sdesc">4층 연습실 · 완납 회원 예약</p>' +
      '<button type="button" class="sheet-x" data-sheet-close aria-label="닫기">✕</button></div>' +
      '<label class="field"><span>날짜</span><input id="bkDate" type="date" min="' + t + '" max="' + maxD + '" value="' + esc(f.date) + '"></label>' +
      '<label class="field"><span>연습실</span><select id="bkRoom">' + roomOpts + '</select></label>' +
      '<div class="tworow">' +
      '<label class="field"><span>시작</span><select id="bkStart">' + startOpts + '</select></label>' +
      '<label class="field"><span>종료</span><select id="bkEnd">' + endOpts + '</select></label>' +
      '</div>' +
      '<div class="presets" aria-label="빠른 시간 선택">' + presets + '</div>' +
      '<label class="field"><span>메모 (선택)</span><input id="bkMemo" type="text" maxlength="80" placeholder="예: 드럼 레슨 연습" value="' + esc(f.memo || '') + '"></label>' +
      '<p class="formmsg' + (msg ? ' err' : '') + '" id="bkMsg" role="alert">' + (msg ? esc(msg) : '') + '</p>' +
      '<div class="sheet-actions">' +
      '<button type="button" class="btn primary big" id="bkSubmit"' + (msg ? ' disabled' : '') + '>예약하기</button>' +
      '<button type="button" class="btn ghost" data-sheet-close>닫기</button></div>';
  }

  function cancelSheetHtml() {
    var o = S.sheet.opts || {};
    var b = o.b;
    var room = ROOM_BY_ID[b.room] || { label: b.room };
    return sheetHead('예약을 취소할까요?', esc(fmtDateKo(b.booking_date)) + ' ' + fmtTime(b.start_min) + '–' + fmtTime(b.end_min) + ' · ' + esc(room.label)) +
      '<p class="formmsg err" id="cancelMsg" role="alert"></p>' +
      '<div class="sheet-actions">' +
      '<button type="button" class="btn primary big" id="confirmCancel">예약 취소하기</button>' +
      '<button type="button" class="btn ghost" data-sheet-close>닫기</button></div>';
  }

  function bindSheet() {
    var root = document.getElementById('sheetRoot');
    if (!root) return;
    var bd = document.getElementById('sheetBackdrop');
    if (bd) bd.addEventListener('click', function (e) { if (e.target === bd) closeSheet(); });
    var closes = root.querySelectorAll('[data-sheet-close]');
    for (var i = 0; i < closes.length; i++) closes[i].addEventListener('click', function () { closeSheet(); });

    if (S.sheet && S.sheet.kind === 'booking') {
      var f = S.bookingForm;
      var dEl = document.getElementById('bkDate');
      if (dEl) dEl.addEventListener('change', function () { f.date = dEl.value; renderSheet(); });
      var rEl = document.getElementById('bkRoom');
      if (rEl) rEl.addEventListener('change', function () { f.room = rEl.value; renderSheet(); });
      var sEl = document.getElementById('bkStart');
      if (sEl) sEl.addEventListener('change', function () { f.start = parseInt(sEl.value, 10); renderSheet(); });
      var eEl = document.getElementById('bkEnd');
      if (eEl) eEl.addEventListener('change', function () { f.end = parseInt(eEl.value, 10); renderSheet(); });
      var mEl = document.getElementById('bkMemo');
      if (mEl) mEl.addEventListener('input', function () { f.memo = mEl.value; });
      var ps = root.querySelectorAll('[data-preset]');
      for (var k = 0; k < ps.length; k++) {
        ps[k].addEventListener('click', function (ev) {
          var n = parseInt(ev.currentTarget.getAttribute('data-preset'), 10);
          f.end = Math.min(f.start + n, 1440);
          renderSheet();
        });
      }
      var sub = document.getElementById('bkSubmit');
      if (sub) sub.addEventListener('click', submitBooking);
    }
    if (S.sheet && S.sheet.kind === 'cancel') {
      var cc = document.getElementById('confirmCancel');
      if (cc) cc.addEventListener('click', doCancel);
    }
  }

  /* ═════════════════════════ 동작 — 예약·악보 ═════════════════════════ */
  function openBookingSheet() {
    var t = todayStr();
    var day = (S.roomDay && S.roomDay >= t) ? S.roomDay : t;
    if (day === t && defaultStart(t) > 1380) day = addDays(t, 1);   /* 오늘 늦은 밤이면 내일로 */
    var start = Math.min(defaultStart(day), 1380);
    var prevRoom = (S.bookingForm && ROOM_BY_ID[S.bookingForm.room]) ? S.bookingForm.room : 'r1';
    S.bookingForm = { date: day, room: prevRoom, start: start, end: Math.min(start + 90, 1440), memo: '' };
    openSheet('booking');
  }

  async function submitBooking() {
    var f = S.bookingForm;
    if (!f) return;
    var msg = validateBookingForm(f);
    if (msg) {
      var m0 = document.getElementById('bkMsg');
      if (m0) { m0.textContent = msg; m0.classList.add('err'); }
      return;
    }
    var btn = document.getElementById('bkSubmit');
    if (btn) { btn.disabled = true; btn.textContent = '예약하는 중…'; }
    try {
      if (S.mode === 'demo') demoBook(f);
      else await rpc('jd_room_book', { p_date: f.date, p_start: f.start, p_end: f.end, p_room: f.room, p_memo: f.memo || '' });
      closeSheet();
      S.roomMonth = monthOf(f.date);
      S.roomDay = f.date;
      toast('예약이 추가되었어요');
      await ensureCalendar(true);
    } catch (e) {
      if (e && e.status === 401) { closeSheet(); doLogout(); return; }
      var m = document.getElementById('bkMsg');
      if (m) { m.textContent = friendlyError(e); m.classList.add('err'); }
      if (btn) { btn.disabled = false; btn.textContent = '예약하기'; }
    }
  }

  function findMyBooking(id) {
    var list = (S.calendar && S.calendar.bookings) || [];
    for (var i = 0; i < list.length; i++) {
      if (list[i].id === id && list[i].is_mine) return list[i];
    }
    return null;
  }

  function openCancelSheet(id) {
    var b = findMyBooking(id);
    if (!b) { toast('예약을 찾지 못했어요.'); return; }
    openSheet('cancel', { id: id, b: b });
  }

  async function doCancel() {
    var o = S.sheet && S.sheet.opts;
    if (!o) return;
    var btn = document.getElementById('confirmCancel');
    if (btn) { btn.disabled = true; btn.textContent = '취소하는 중…'; }
    try {
      if (S.mode === 'demo') demoCancel(o.id);
      else await rpc('jd_room_cancel', { p_id: o.id });
      closeSheet();
      toast('예약을 취소했어요');
      await ensureCalendar(true);
    } catch (e) {
      if (e && e.status === 401) { closeSheet(); doLogout(); return; }
      var m = document.getElementById('cancelMsg');
      if (m) m.textContent = friendlyError(e);
      if (btn) { btn.disabled = false; btn.textContent = '예약 취소하기'; }
    }
  }

  function openScore(id) {
    var score = findScore(id);
    if (!score) return;
    if (!isPaid(S.me) && !isOwner(S.me)) { openSheet('locked', { score: score }); return; }
    /* 새 탭 PDF 대신 화면 전용 풀스크린 뷰어 — 회원에게는 다운로드 버튼이 만들어지지 않는다 */
    openViewer(score);
  }

  /* ═════════════════════════ 화면 — 로그인·오류 ═════════════════════════ */
  function loginView() {
    return '<div class="loginwrap">' +
      '<div class="loginhero"><div class="blogo">🥁</div><h1>JDrum 회원 포털</h1><p>완납 회원 전용 — 악보 열람 · 4층 연습실 예약</p></div>' +
      '<form class="card loginform" id="loginForm" novalidate>' +
      '<label class="field"><span>이메일</span><input id="loginEmail" type="email" inputmode="email" autocomplete="username" placeholder="가입하신 이메일" value="' + esc(S.loginEmail || '') + '"></label>' +
      '<label class="field"><span>비밀번호</span><input id="loginPw" type="password" autocomplete="current-password" placeholder="비밀번호"></label>' +
      '<p class="formerr" id="loginErr" role="alert"></p>' +
      '<button type="submit" class="btn primary big" id="loginBtn">로그인</button>' +
      '</form>' +
      '<div class="loginlinks"><button type="button" class="linkbtn" id="btnForgot">비밀번호를 잊으셨나요?</button></div>' +
      '<div class="demolink"><a href="?demo=1" id="lnkDemo">체험(데모) 모드로 둘러보기</a></div>' +
      '<p class="footnote">계정 발급·비밀번호 재설정은 JDrum 연습실로 문의해 주세요.<br>JDrum · JDrum 연습실</p>' +
      '</div>';
  }

  function meErrorView() {
    return '<div class="loginwrap">' +
      '<div class="card hero"><p class="eyebrow">로그인됨</p><h1 class="hero-name">정보를 불러오지 못했어요</h1>' +
      '<p class="hero-desc">' + esc(S.meError || '') + '</p></div>' +
      '<div class="logoutwrap"><button type="button" class="btn primary big" id="btnMeRetry">다시 불러오기</button></div>' +
      '<div class="logoutwrap"><button type="button" class="btn subtle" id="btnLogout">로그아웃</button></div>' +
      '</div>';
  }

  /* ═════════════════════════ 렌더 ═════════════════════════ */
  function portalView() {
    return headerView(S.me) + '<main id="main">' + paneView() + '</main>' + tabbarView();
  }

  function paneView() {
    if (S.tab === 'scores') return scoresPane(S.me);
    if (S.tab === 'room') return roomPane(S.me);
    return statusPane(S.me);
  }

  function render() {
    var root = document.getElementById('app');
    if (!root) return;
    if (S.mode === 'live') {
      if (!S.session) {
        document.body.classList.add('no-tabs');
        root.innerHTML = loginView();
        return;
      }
      document.body.classList.remove('no-tabs');
      if (!S.me && !S.meError) {
        root.innerHTML = '<div class="boot">회원 정보를 불러오는 중…</div>';
        return;
      }
      if (!S.me && S.meError) {
        root.innerHTML = meErrorView();
        return;
      }
    }
    root.innerHTML = portalView();
  }

  function switchTab(tab, fromHistory) {
    if (TAB_IDS.indexOf(tab) < 0) return;
    if (S.tab === tab) return;
    S.tab = tab;
    if (!fromHistory) histPush(null);       /* 탭 전환도 히스토리에 기록 */
    if (tab === 'room') {
      if (!S.roomMonth) S.roomMonth = monthOf(todayStr());
      if (!S.roomDay) S.roomDay = todayStr();
      render();
      syncBackButton();
      ensureCalendar(false);
      return;
    }
    render();
    syncBackButton();
  }

  function setDemoRole(role) {
    if (role !== 'paid' && role !== 'unpaid' && role !== 'owner') return;
    if (S.demoRole === role) return;
    S.demoRole = role;
    try { localStorage.setItem(LS.DEMO_ROLE, role); } catch (e) {}
    S.me = demoMe(role);
    S.bookingForm = null;
    if (S.viewer) closeViewer(true);
    if (S.sheet) closeSheet(true);
    if (S.tab === 'room') S.calendar = demoCalendar(S.roomMonth);
    render();
    syncBackButton();
  }

  /* ═════════════════════════ 모드·부팅 ═════════════════════════ */
  function readMode() {
    var forced = false;
    try {
      var q = new URLSearchParams(window.location.search || '');
      var v = String(q.get('demo') || '').toLowerCase();
      if (v === '1' || v === 'true' || v === 'on' || v === 'yes') {
        localStorage.setItem(LS.DEMO_FORCE, '1');
        stripDemoQuery();
      } else if (v === '0' || v === 'false' || v === 'off' || v === 'no') {
        localStorage.removeItem(LS.DEMO_FORCE);
        stripDemoQuery();
      }
      forced = localStorage.getItem(LS.DEMO_FORCE) === '1';
    } catch (e) {}
    return forced ? 'demo' : 'live';
  }

  function stripDemoQuery() {
    try {
      var q = new URLSearchParams(window.location.search || '');
      if (!q.has('demo')) return;
      q.delete('demo');
      var s = q.toString();
      if (window.history && typeof window.history.replaceState === 'function') {
        window.history.replaceState(null, '', window.location.pathname + (s ? '?' + s : '') + (window.location.hash || ''));
      }
    } catch (e) {}
  }

  function isTypingTarget(t) {
    if (!t || !t.tagName) return false;
    var tag = String(t.tagName).toLowerCase();
    if (tag === 'input' || tag === 'textarea' || tag === 'select') return true;
    return !!(t.isContentEditable);
  }

  function bindViewer() {
    var root = document.getElementById('viewerRoot');
    if (!root) return;
    root.addEventListener('click', function (e) {
      var el;
      if ((el = e.target.closest('[data-viewer-close]'))) { closeViewer(); return; }
      if ((el = e.target.closest('[data-viewer-back]'))) { histBack(); return; }
      if ((el = e.target.closest('[data-viewer-download]'))) { ownerDownloadPdf(); return; }
      if ((el = e.target.closest('[data-viewer-prev]'))) { viewerGo(-1); return; }
      if ((el = e.target.closest('[data-viewer-next]'))) { viewerGo(1); return; }
      if ((el = e.target.closest('[data-viewer-zoom]'))) { setViewerZoom(parseInt(el.getAttribute('data-viewer-zoom'), 10)); return; }
      if ((el = e.target.closest('#viewerReload'))) { viewerReload(); return; }
      if ((el = e.target.closest('[data-viewer-retry]'))) { if (S.viewer) loadViewerPage(S.viewer.page); return; }
    });
    /* 우클릭(저장 메뉴) · 드래그 차단 */
    root.addEventListener('contextmenu', function (e) { e.preventDefault(); });
    root.addEventListener('dragstart', function (e) { e.preventDefault(); });
  }

  function bindApp() {
    var appEl = document.getElementById('app');
    appEl.addEventListener('click', function (e) {
      var el;
      if ((el = e.target.closest('#btnBack'))) { histBack(); return; }
      if ((el = e.target.closest('[data-tab]'))) { switchTab(el.getAttribute('data-tab')); return; }
      if ((el = e.target.closest('[data-goto]'))) { switchTab(el.getAttribute('data-goto')); return; }
      if ((el = e.target.closest('[data-demo-role]'))) { setDemoRole(el.getAttribute('data-demo-role')); return; }
      if ((el = e.target.closest('#btnInquiry')) || (el = e.target.closest('[data-inquiry]'))) { openSheet('inquiry'); return; }
      if ((el = e.target.closest('#btnLogout'))) { doLogout(); return; }
      if ((el = e.target.closest('#btnForgot'))) { openSheet('forgot'); return; }
      if ((el = e.target.closest('#btnMeRetry'))) { S.meError = ''; S.me = null; render(); afterLogin(); return; }
      if ((el = e.target.closest('#scoreClear'))) {
        S.scoresQuery = '';
        var inp = document.getElementById('scoreSearch');
        if (inp) { inp.value = ''; inp.focus(); }
        updateScoreList();
        return;
      }
      if ((el = e.target.closest('.score-row'))) { openScore(el.getAttribute('data-score')); return; }
      if ((el = e.target.closest('#prevMonth'))) { changeMonth(-1); return; }
      if ((el = e.target.closest('#nextMonth'))) { changeMonth(1); return; }
      if ((el = e.target.closest('[data-day]'))) { S.roomDay = el.getAttribute('data-day'); refreshRoomBody(); return; }
      if ((el = e.target.closest('#btnAddBooking'))) { openBookingSheet(); return; }
      if ((el = e.target.closest('[data-cancel]'))) { openCancelSheet(el.getAttribute('data-cancel')); return; }
      if ((el = e.target.closest('#btnCalRetry'))) { ensureCalendar(true); return; }
    });
    appEl.addEventListener('input', function (e) {
      if (e.target && e.target.id === 'scoreSearch') {
        S.scoresQuery = e.target.value;
        updateScoreList();
      }
    });
    appEl.addEventListener('keydown', function (e) {
      if ((e.key === 'Enter' || e.key === ' ') && e.target && e.target.classList && e.target.classList.contains('score-row')) {
        e.preventDefault();
        openScore(e.target.getAttribute('data-score'));
      }
    });
    appEl.addEventListener('submit', function (e) {
      if (e.target && e.target.id === 'loginForm') {
        e.preventDefault();
        doLogin();
      }
    });
    /* 키보드 : Escape = 뒤로가기 · Ctrl+B(입력창 밖) = 뒤로가기. Backspace 는 뒤로가기용이 아님 */
    document.addEventListener('keydown', function (e) {
      if (S.viewer && (e.ctrlKey || e.metaKey) && /^[sp]$/i.test(e.key || '')) { e.preventDefault(); return; }
      if (e.key === 'Escape') {
        if (S.viewer || S.sheet) { e.preventDefault(); histBack(); }
        return;
      }
      if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && (e.key === 'b' || e.key === 'B')) {
        if (isTypingTarget(e.target)) return;
        e.preventDefault();
        histBack();
        return;
      }
    });
    document.addEventListener('copy', function (e) { if (S.viewer) e.preventDefault(); });
    document.addEventListener('cut', function (e) { if (S.viewer) e.preventDefault(); });
    window.addEventListener('popstate', onPopState);
  }

  function boot() {
    S.mode = readMode();
    bindApp();
    bindViewer();
    if (S.mode === 'demo') {
      var role = 'paid';
      try {
        var saved = localStorage.getItem(LS.DEMO_ROLE);
        if (saved === 'unpaid' || saved === 'owner') role = saved;
      } catch (e) {}
      S.demoRole = role;
      S.me = demoMe(role);
      demoStore.bookings = demoSeedBookings();
      S.roomMonth = monthOf(todayStr());
      S.roomDay = todayStr();
      initHistory();
      render();
      return;
    }
    S.session = loadSession();
    initHistory();
    render();
    if (S.session) afterLogin();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
