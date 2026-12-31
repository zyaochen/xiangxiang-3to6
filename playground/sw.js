// Dual-cache Service Worker for 想想的 3–6 岁成长手账游乐场
// SHELL_CACHE refreshes on deploy; MEDIA_CACHE & STORY_AUDIO_CACHE persist illustrations, neural audio & story chunks.
const SHELL_CACHE = "xiangxiang-3to6-shell-v22";
const MEDIA_CACHE = "xiangxiang-3to6-media-v3";
const STORY_AUDIO_CACHE = "xiangxiang-3to6-audio-v1";

const SHELL_URLS = [
  "./",
  "./index.html",
  "./style.css",
  "./xx_core.css",
  "./xx_core.js",
  "./curriculum.js",
  "./stories-index.js",
  "./vocab.js",
  "./hanzi.js",
  "./audio-manifest.js",
  "./app.js",
  "./manifest.json",
  "./icons/icon-192.png",
  "./icons/apple-touch-icon.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE).then((cache) => cache.addAll(SHELL_URLS)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter(
              (k) =>
                (k.startsWith("xiangxiang-pg-") || k.startsWith("xiangxiang-3to6-")) &&
                k !== SHELL_CACHE &&
                k !== MEDIA_CACHE &&
                k !== STORY_AUDIO_CACHE
            )
            .map((k) => caches.delete(k))
        )
      )
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);

  // Serve cached cross-origin story Release MP3s offline with 0ms latency
  if (
    url.hostname === "github.com" &&
    url.pathname.startsWith("/zyaochen/xiangxiang-3to6/releases/download/") &&
    url.pathname.endsWith(".mp3")
  ) {
    event.respondWith(
      caches.open(STORY_AUDIO_CACHE).then((cache) =>
        cache.match(req.url, { ignoreVary: true }).then((cached) => {
          if (cached) return cached;
          return fetch(req);
        })
      )
    );
    return;
  }

  if (url.origin !== self.location.origin) return;

  const isMedia =
    url.pathname.includes("/assets/") ||
    url.pathname.includes("/playground/icons/") ||
    url.pathname.includes("/playground/audio/") ||
    url.pathname.includes("/audio/") ||
    url.pathname.includes("/chunks/") ||
    url.pathname.includes("/playground/chunks/");

  if (isMedia) {
    event.respondWith(
      caches.open(MEDIA_CACHE).then((cache) =>
        cache.match(req).then((cached) => {
          if (cached) return cached;
          return fetch(req).then((res) => {
            if (res.ok) cache.put(req, res.clone());
            return res;
          });
        })
      )
    );
    return;
  }

  event.respondWith(
    fetch(req)
      .then((res) => {
        if (res.ok) {
          const clone = res.clone();
          caches.open(SHELL_CACHE).then((c) => c.put(req, clone));
        }
        return res;
      })
      .catch(() => caches.match(req).then((hit) => hit || caches.match("./index.html")))
  );
});
