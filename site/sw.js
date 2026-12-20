var CACHE = "daily-texts-401cc6484224";
var SHELL = [
  "index.html",
  "today.html",
  "about.html",
  "advent-star.html",
  "more.html",
  "sources.html",
  "archive.html",
  "notes.html",
  "install.html",
  "styles.css",
  "version.js",
  "local-date.js",
  "install.js",
  "practice.js",
  "share.js",
  "share-card.js",
  "site.webmanifest",
  "icon-32.png",
  "icon-192.png",
  "icon-512.png",
  "apple-touch-icon.png",
  "fonts/noto-serif-tc-400.woff2",
  "fonts/noto-serif-tc-500.woff2",
  "dates.json",
  "en/index.html",
  "en/today.html",
  "en/about.html",
  "en/advent-star.html",
  "en/more.html",
  "en/sources.html",
  "en/archive.html",
  "en/notes.html",
  "en/install.html",
  "2026-12-21.html",
  "en/2026-12-21.html",
  "2026-12-22.html",
  "en/2026-12-22.html",
  "2026-12-23.html",
  "en/2026-12-23.html",
  "2026-12-24.html",
  "en/2026-12-24.html",
  "2026-12-25.html",
  "en/2026-12-25.html",
  "2026-12-26.html",
  "en/2026-12-26.html",
  "2026-12-27.html",
  "en/2026-12-27.html"
];

function cacheKey(request) {
  var url = new URL(request.url);
  url.search = "";
  url.hash = "";
  return url.toString();
}

function isPage(request, url) {
  if (request.mode === "navigate") return true;
  return url.pathname.endsWith(".html") || url.pathname.endsWith("/");
}

function isAsset(url) {
  return /\.(?:css|js|png|webmanifest|svg|ico|jpg|jpeg|webp|woff2)$/.test(url.pathname);
}

function isFreshAsset(url) {
  return /\.(?:css|js)$/.test(url.pathname);
}

function offlinePage() {
  var html = [
    "<!DOCTYPE html>",
    '<html lang="zh-Hant"><meta charset="utf-8">',
    '<meta name="viewport" content="width=device-width, initial-scale=1">',
    "<title>離線 · 每日箴言</title>",
    '<body style="margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#f7f6f2;color:#2a2a27;font-family:Georgia,serif">',
    '<main style="max-width:28rem;padding:2rem;line-height:1.7">',
    '<h1 style="font-weight:500;font-size:1.35rem">這一天還沒有下載</h1>',
    "<p>連線時開過的日子會留在這台裝置上，之後可以離線閱讀。</p>",
    '<p><a href="today.html">打開今日經文</a></p>',
    "</main></body></html>"
  ].join("");
  return new Response(html, {
    headers: { "Content-Type": "text/html; charset=utf-8" }
  });
}

self.addEventListener("install", function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) {
      return Promise.all(SHELL.map(function (url) {
        return cache.add(new Request(url, { cache: "reload" })).catch(function () {});
      }));
    }).then(function () {
      return self.skipWaiting();
    })
  );
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (key) {
        return key !== CACHE;
      }).map(function (key) {
        return caches.delete(key);
      }));
    }).then(function () {
      return self.clients.claim();
    })
  );
});

self.addEventListener("fetch", function (event) {
  var request = event.request;
  if (request.method !== "GET") return;
  var url;
  try {
    url = new URL(request.url);
  } catch (err) {
    return;
  }
  if (url.origin !== self.location.origin) return;
  var page = isPage(request, url);
  if (!page && !isAsset(url)) return;

  event.respondWith(
    caches.open(CACHE).then(function (cache) {
      var key = cacheKey(request);
      if (!page && !isFreshAsset(url)) {
        return cache.match(key).then(function (cached) {
          var refreshed = fetch(request).then(function (response) {
            if (response && response.ok) cache.put(key, response.clone());
            return response;
          }).catch(function () {
            return cached;
          });
          return cached || refreshed;
        });
      }
      return fetch(request).then(function (response) {
        if (response && response.ok) cache.put(key, response.clone());
        return response;
      }).catch(function () {
        return cache.match(key).then(function (cached) {
          if (cached) return cached;
          if (url.pathname.endsWith("/")) {
            return cache.match(new URL("index.html", url).toString()).then(function (index) {
              return index || offlinePage();
            });
          }
          return offlinePage();
        });
      });
    })
  );
});
