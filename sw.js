/* JDrum PWA 서비스 워커 — 앱 셸 캐시 + 오프라인 안전
   · 페이지(index.html)는 네트워크 우선 → 최신 버전을 받고, 오프라인이면 캐시로 연다.
   · 개인정보처리방침(privacy.html)처럼 앱 셸 밖의 페이지는 따로 캐시한다(index.html 캐시를 덮지 않는다).
   · 악보 이미지(scores/*.webp)는 캐시 우선 → 처음 본 곡은 받아 두고, 오프라인에서도 연다.
   · 나머지 같은 출처 파일(데이터 JS·아이콘·매니페스트)은 캐시 우선 + 뒤에서 조용히 새로 받기.
   · 유튜브 등 외부 출처 요청은 건드리지 않는다(앱 밖 탭으로 나감). */
const VERSION = "jdrum-v1-2027-01-02-j";
const SCOPE_PATH = new URL(self.registration.scope).pathname;   /* 예: /JDrum/ */
const ASSETS = [
  "./",
  "./index.html",
  "./privacy.html",
  "./member.html",
  "./member.css",
  "./member.js",
  "./scores-data.js",
  "./manifest.json",
  "./songs-data.js",
  "./channels-data.js",
  "./pad-data.js",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./icons/icon-maskable-512.png"
];

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(VERSION)
      .then((c) => c.addAll(ASSETS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  let url;
  try { url = new URL(req.url); } catch (err) { return; }
  if (url.origin !== self.location.origin) return;

  if (req.mode === "navigate") {
    /* 앱 화면(scope 루트·index.html)만 index.html 캐시에 넣는다.
       privacy.html 같은 다른 페이지로 이동했을 때 index.html 캐시를 덮어쓰지 않도록. */
    const isAppPage = url.pathname === SCOPE_PATH || url.pathname === SCOPE_PATH + "index.html";
    if (isAppPage) {
      e.respondWith(
        fetch(req)
          .then((res) => {
            if (res && res.ok) {
              const copy = res.clone();
              caches.open(VERSION).then((c) => c.put("./index.html", copy));
            }
            return res;
          })
          .catch(() => caches.match("./index.html").then((hit) => hit || caches.match("./")))
      );
      return;
    }
    e.respondWith(
      fetch(req)
        .then((res) => {
          if (res && res.ok) {
            const copy = res.clone();
            caches.open(VERSION).then((c) => c.put(req, copy));
          }
          return res;
        })
        .catch(() => caches.match(req, { ignoreSearch: true }).then((hit) => hit || caches.match("./index.html")))
    );
    return;
  }

  if (url.pathname.indexOf("/scores/") !== -1) {
    e.respondWith(
      caches.match(req).then((hit) => hit || fetch(req).then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(VERSION).then((c) => c.put(req, copy));
        }
        return res;
      }))
    );
    return;
  }

  e.respondWith(
    caches.match(req).then((hit) => {
      const net = fetch(req).then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(VERSION).then((c) => c.put(req, copy));
        }
        return res;
      }).catch(() => hit);
      return hit || net;
    })
  );
});
