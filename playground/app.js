(function () {
  "use strict";

  // Register offline Service Worker cleanly (auto-reload once when a newer SW activates)
  if ("serviceWorker" in navigator && window.location.protocol.indexOf("http") === 0) {
    var swReloaded = false;
    navigator.serviceWorker.addEventListener("controllerchange", function () {
      if (swReloaded) return;
      swReloaded = true;
      window.location.reload();
    });
    navigator.serviceWorker.register("./sw.js").then(function (reg) {
      if (reg && reg.update) reg.update();
    }).catch(function () {
      /* ignore offline registration errors */
    });
  }

  var soundOn = true;
  var audioCtx = null;

  function showToast(msg) {
    var old = document.querySelector(".toast-msg");
    if (old) old.remove();
    var div = document.createElement("div");
    div.className = "toast-msg";
    div.textContent = msg;
    document.body.appendChild(div);
    setTimeout(function () {
      div.remove();
    }, 2600);
  }

  function copyText(text, okMsg) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(
        function () { showToast(okMsg); },
        function () { showToast("已准备好提示词，请手动复制"); }
      );
    } else {
      var ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      try {
        document.execCommand("copy");
        showToast(okMsg);
      } catch (_) {
        showToast("当前浏览器不支持自动复制");
      }
      ta.remove();
    }
  }

  function escapeHtml(s) {
    return String(s || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function playChime(freq, duration) {
    if (!soundOn) return;
    try {
      var Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return;
      if (!audioCtx) audioCtx = new Ctx();
      var osc = audioCtx.createOscillator();
      var gain = audioCtx.createGain();
      osc.type = "triangle";
      osc.frequency.value = freq || 587.33;
      gain.gain.setValueAtTime(0.14, audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + (duration || 0.25));
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start();
      osc.stop(audioCtx.currentTime + (duration || 0.25));
    } catch (_) {
      /* ignore audio unlock restrictions */
    }
  }

  // ---------- Gentle Neural TTS (Xiaoxiao ZH + Jenny EN) with Smart Voice Fallback ----------
  var audioManifest = window.XX_AUDIO_MANIFEST || {};
  function toLookupSet(arr) {
    var map = Object.create(null);
    if (Array.isArray(arr)) {
      arr.forEach(function (k) { map[k] = true; });
    }
    return map;
  }
  var audioBase = audioManifest.base || "./audio/";
  var storyAudioBase = audioManifest.storyBase || "";
  var vocabAudioSet = toLookupSet(audioManifest.vocab);
  var vocabWordAudioSet = toLookupSet(audioManifest.vocabWord);
  var hanziAudioSet = toLookupSet(audioManifest.hanzi);
  var phraseAudioSet = toLookupSet(audioManifest.phrases);
  var storyZhAudioSet = toLookupSet(audioManifest.storyZh);
  var storyEnAudioSet = toLookupSet(audioManifest.storyEn);

  function vocabAudioUrl(id, wordOnly) {
    if (!id) return "";
    if (wordOnly && vocabWordAudioSet[id]) return audioBase + "vocab/" + id + "_w.mp3";
    if (!wordOnly && vocabAudioSet[id]) return audioBase + "vocab/" + id + ".mp3";
    return "";
  }
  function hanziAudioUrl(id) {
    return id && hanziAudioSet[id] ? audioBase + "hanzi/" + id + ".mp3" : "";
  }
  function phraseAudioUrl(key) {
    return key && phraseAudioSet[key] ? audioBase + "phrases/" + key + ".mp3" : "";
  }
  function storyAudioUrl(story, lang) {
    if (!story) return "";
    if (lang === "zh" && story.assets && story.assets.audio_url) return story.assets.audio_url;
    if (!storyAudioBase) return "";
    var base = storyAudioBase.replace(/\/+$/, "") + "/";
    if (lang === "zh" && storyZhAudioSet[story.id]) return base + story.id + "_zh.mp3";
    if (lang === "en" && storyEnAudioSet[story.id]) return base + story.id + "_en.mp3";
    return "";
  }

  var cachedVoices = [];
  function refreshVoices() {
    if (!("speechSynthesis" in window)) return;
    try {
      var list = window.speechSynthesis.getVoices();
      if (list && list.length) cachedVoices = list;
    } catch (_) {
      /* ignore */
    }
  }
  if ("speechSynthesis" in window) {
    refreshVoices();
    try {
      window.speechSynthesis.addEventListener("voiceschanged", refreshVoices);
    } catch (_) {
      window.speechSynthesis.onvoiceschanged = refreshVoices;
    }
  }

  function pickBestVoice(langPrefix) {
    refreshVoices();
    if (!cachedVoices.length) return null;
    var isZh = langPrefix.toLowerCase().indexOf("zh") === 0;
    var preferred = isZh
      ? [
          "xiaoxiao",
          "xiaoyi",
          "tingting (premium)",
          "tingting (enhanced)",
          "meijia (premium)",
          "meijia (enhanced)",
          "google 普通话",
          "ting-ting",
          "tingting",
          "meijia",
          "sinji",
        ]
      : [
          "jenny",
          "aria",
          "ana",
          "ava (premium)",
          "ava (enhanced)",
          "samantha (premium)",
          "samantha (enhanced)",
          "allison",
          "google us english",
          "samantha",
          "karen",
          "moira",
        ];
    var matched = cachedVoices.filter(function (v) {
      var l = String(v.lang || "").toLowerCase();
      return isZh ? l.indexOf("zh") === 0 : l.indexOf("en") === 0;
    });
    if (!matched.length) return null;
    for (var i = 0; i < preferred.length; i++) {
      var needle = preferred[i];
      for (var j = 0; j < matched.length; j++) {
        if (String(matched[j].name || "").toLowerCase().indexOf(needle) !== -1) {
          return matched[j];
        }
      }
    }
    var exact = matched.filter(function (v) {
      return String(v.lang || "").toLowerCase() === langPrefix.toLowerCase();
    });
    return exact[0] || matched[0];
  }

  var neuralPlayer = null;
  function stopNeuralAudio() {
    if (!neuralPlayer) return;
    try {
      neuralPlayer.onended = null;
      neuralPlayer.onerror = null;
      neuralPlayer.pause();
      neuralPlayer.removeAttribute("src");
      neuralPlayer.load();
    } catch (_) {
      /* ignore */
    }
  }

  function playNeuralAudio(url, onFallback, opts) {
    if (!url) {
      if (onFallback) onFallback();
      return;
    }
    stopNeuralAudio();
    if ("speechSynthesis" in window) {
      try { window.speechSynthesis.cancel(); } catch (_) { /* ignore */ }
    }
    try {
      if (!neuralPlayer) neuralPlayer = new Audio();
      var fellBack = false;
      function fallbackOnce() {
        if (fellBack) return;
        fellBack = true;
        if (onFallback) onFallback();
      }
      neuralPlayer.preload = "auto";
      neuralPlayer.src = url;
      neuralPlayer.playbackRate = (opts && opts.rate) ? opts.rate : 1.0;
      neuralPlayer.onended = function () {
        if (opts && opts.onEnd) opts.onEnd();
      };
      neuralPlayer.onerror = fallbackOnce;
      var p = neuralPlayer.play();
      if (p && typeof p.catch === "function") {
        p.catch(fallbackOnce);
      }
    } catch (_) {
      if (onFallback) onFallback();
    }
  }

  function speakEnglishWebSpeech(text) {
    if (!("speechSynthesis" in window)) return;
    try {
      window.speechSynthesis.cancel();
      var utter = new SpeechSynthesisUtterance(text);
      utter.lang = "en-US";
      var voice = pickBestVoice("en-US");
      if (voice) utter.voice = voice;
      var slow = document.getElementById("chk-slow-speech");
      utter.rate = slow && slow.checked ? 0.82 : 0.92;
      utter.pitch = 1.0;
      window.speechSynthesis.speak(utter);
    } catch (_) {
      /* ignore speech error */
    }
  }

  function speakEnglish(text, audioUrl) {
    var slow = document.getElementById("chk-slow-speech");
    var rate = slow && slow.checked ? 0.86 : 1.0;
    if (audioUrl) {
      playNeuralAudio(audioUrl, function () { speakEnglishWebSpeech(text); }, { rate: rate });
      return;
    }
    stopNeuralAudio();
    speakEnglishWebSpeech(text);
  }

  function randInt(min, max) {
    return Math.floor(Math.random() * (max - min + 1)) + min;
  }

  function shuffle(arr) {
    var copy = arr.slice();
    for (var i = copy.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = copy[i];
      copy[i] = copy[j];
      copy[j] = t;
    }
    return copy;
  }

  // ---------- Local Private Profile (data/profile_schema.json) ----------
  var STORE_KEY = "xiangxiang_3to6_profile_v4";
  var LEGACY_KEY = "xiangxiang_3to6_stars_v1";

  function loadProfile() {
    var base = {
      schema_version: "4.0",
      nickname: "想想",
      birth_year_month: "2024-06",
      stars: { en: 3, math: 3, read: 4, pe: 3 },
      played_story_ids: [],
      favorite_story_ids: [],
      mastered_vocab_ids: [],
      mastered_hanzi_ids: [],
      quotes: [
        {
          date: "今天",
          tag: "日常",
          text: "欢迎开启想想的 3–6 岁可演进成长手账！所有记录仅存于家里本机浏览器，可随时导出 JSON 备份。"
        }
      ]
    };
    try {
      var raw = localStorage.getItem(STORE_KEY) || localStorage.getItem(LEGACY_KEY);
      if (!raw) return base;
      var parsed = JSON.parse(raw);
      return {
        schema_version: "4.0",
        nickname: parsed.nickname || "想想",
        birth_year_month: parsed.birth_year_month || "2024-06",
        stars: Object.assign({}, base.stars, parsed.stars || {}),
        played_story_ids: Array.isArray(parsed.played_story_ids) ? parsed.played_story_ids : [],
        favorite_story_ids: Array.isArray(parsed.favorite_story_ids) ? parsed.favorite_story_ids : [],
        mastered_vocab_ids: Array.isArray(parsed.mastered_vocab_ids) ? parsed.mastered_vocab_ids : [],
        mastered_hanzi_ids: Array.isArray(parsed.mastered_hanzi_ids) ? parsed.mastered_hanzi_ids : [],
        quotes: Array.isArray(parsed.quotes) ? parsed.quotes : base.quotes
      };
    } catch (_) {
      return base;
    }
  }

  var profile = loadProfile();
  function saveProfile() {
    try {
      localStorage.setItem(STORE_KEY, JSON.stringify(profile));
    } catch (_) {
      /* ignore quota errors */
    }
  }

  // ---------- Top controls & Tab switching ----------
  var btnSound = document.getElementById("btn-sound");
  btnSound.addEventListener("click", function () {
    soundOn = !soundOn;
    btnSound.textContent = soundOn ? "🔊 音效：开" : "🔇 音效：关";
    btnSound.setAttribute("aria-pressed", String(soundOn));
    if (soundOn) playChime(659, 0.2);
  });

  // ---------- Eye-Care Theme (Day / Sepia / Night) & 3-Level Font Size ----------
  var UI_PREF_KEY = "xiangxiang_3to6_comfort_v1";
  var uiPref = { theme: "day", font: "md" };
  try {
    var savedUi = JSON.parse(localStorage.getItem(UI_PREF_KEY) || "null");
    if (savedUi && typeof savedUi === "object") uiPref = Object.assign(uiPref, savedUi);
  } catch (_) { /* ignore */ }
  if (window.XXCore) {
    var sh0 = window.XXCore.getShared();
    uiPref.theme = sh0.theme;
    uiPref.font = sh0.font;
  }
  function saveUiPref() {
    try { localStorage.setItem(UI_PREF_KEY, JSON.stringify(uiPref)); } catch (_) { /* ignore */ }
    if (window.XXCore) {
      window.XXCore.setShared({ theme: uiPref.theme, font: uiPref.font });
    }
  }

  var THEMES = ["day", "sepia", "night"];
  var THEME_LABELS = { day: "☀️ 暖纸", sepia: "📜 暖杏护眼", night: "🌙 柔和暗夜" };
  var btnTheme = document.getElementById("btn-theme");
  function applyTheme() {
    var m = THEMES.indexOf(uiPref.theme) >= 0 ? uiPref.theme : "day";
    document.body.classList.toggle("sepia", m === "sepia");
    document.body.classList.toggle("night", m === "night");
    if (btnTheme) btnTheme.textContent = THEME_LABELS[m];
  }
  if (btnTheme) {
    btnTheme.addEventListener("click", function () {
      var idx = THEMES.indexOf(uiPref.theme);
      uiPref.theme = THEMES[(idx + 1) % THEMES.length];
      saveUiPref();
      applyTheme();
    });
  }
  applyTheme();

  var FONTS = ["md", "lg", "xl"];
  var FONT_LABELS = { md: "A 标准字", lg: "A+ 大字", xl: "A++ 特大字" };
  var btnFontSize = document.getElementById("btn-font-size");
  function applyFontSize() {
    var sz = FONTS.indexOf(uiPref.font) >= 0 ? uiPref.font : "md";
    document.body.classList.toggle("font-lg", sz === "lg");
    document.body.classList.toggle("font-xl", sz === "xl");
    if (btnFontSize) btnFontSize.textContent = FONT_LABELS[sz];
  }
  if (btnFontSize) {
    btnFontSize.addEventListener("click", function () {
      var idx = FONTS.indexOf(uiPref.font);
      uiPref.font = FONTS[(idx + 1) % FONTS.length];
      saveUiPref();
      applyFontSize();
    });
  }
  applyFontSize();

  // Cross-museum cumulative 15-min eye-rest reminder
  if (window.XXCore) {
    window.XXCore.startEyeTimer({
      pillContainer: document.querySelector(".topbar-actions"),
      tip: "抱想想看看窗外远处 20 秒，或用「🖨️ A4 打印中心」打出来离屏玩吧。",
    });
  }

  // ---------- 1-Click Full Book Offline Pack (Triple-Cache: Shell + Persistent Media + Story Audio) ----------
  const SHELL_CACHE = "xiangxiang-3to6-shell-v26";
  const MEDIA_CACHE = "xiangxiang-3to6-media-v3";
  const STORY_AUDIO_CACHE = "xiangxiang-3to6-audio-v1";
  var btnOfflinePack = document.getElementById("btn-offline-pack");
  var offlinePackBusy = false;
  if (btnOfflinePack) {
    btnOfflinePack.addEventListener("click", function () {
      if (offlinePackBusy) return;
      offlinePackBusy = true;
      var svgList = Array.isArray(window.BOOK_SVG_ASSETS) ? window.BOOK_SVG_ASSETS : [];
      var chunkList = Array.isArray(window.STORY_CHUNK_FILES) ? window.STORY_CHUNK_FILES : [];
      var shellUrls = [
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
        "./icons/apple-touch-icon.png"
      ];
      var mediaUrls = chunkList.concat(svgList);
      if (window.XXCore) {
        window.XXCore.downloadOfflinePack({
          shellCacheName: SHELL_CACHE,
          mediaCacheName: MEDIA_CACHE,
          shellUrls: shellUrls,
          mediaUrls: mediaUrls,
          button: btnOfflinePack,
          onDone: function () {
            playChime(784, 0.22);
            showToast("全书 120 故事与 480 幅水彩插画已离线缓存，飞机/高铁无网也能看！");
          }
        }).finally(function () {
          offlinePackBusy = false;
        });
      } else {
        offlinePackBusy = false;
      }
    });
  }

  function switchTab(target) {
    document.querySelectorAll(".tab-btn").forEach(function (b) {
      var active = b.dataset.tab === target;
      b.classList.toggle("active", active);
      b.setAttribute("aria-selected", String(active));
    });
    document.querySelectorAll(".panel").forEach(function (p) {
      p.classList.toggle("active", p.id === "tab-" + target);
    });
    playChime(523, 0.14);
  }

  document.querySelectorAll(".tab-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      switchTab(btn.dataset.tab);
    });
  });

  // ---------- SSOT Data References ----------
  var curriculum = Array.isArray(window.CURRICULUM_DATA) ? window.CURRICULUM_DATA : [];
  var allStories = Array.isArray(window.STORIES_120)
    ? window.STORIES_120
    : Array.isArray(window.STORIES_82)
      ? window.STORIES_82
      : [];
  var allVocab = Array.isArray(window.VOCAB_600) ? window.VOCAB_600 : [];
  var allHanzi = Array.isArray(window.HANZI_200) ? window.HANZI_200 : [];

  // Tonight 1-tap bedtime story recommendation (zero decision fatigue)
  (function renderTonightStory() {
    var box = document.getElementById("tonight-story-strip");
    if (!box || !allStories.length) return;
    var daySeed = Math.floor(Date.now() / 86400000);
    var pick = allStories[daySeed % allStories.length];
    box.innerHTML =
      '<span>🌙 <strong>今晚睡前故事</strong>：《' + pick.title + "》（" + pick.series + " · 4幕双语绘本）</span>" +
      '<button id="btn-tonight-story" class="primary-btn" type="button" style="padding:0.34rem 0.82rem;font-size:0.82rem;">立刻共读这一篇 →</button>';
    var btn = document.getElementById("btn-tonight-story");
    if (btn) {
      btn.addEventListener("click", function () {
        switchTab("library");
        openStoryReader(pick);
      });
    }
  })();

  function speakChineseWebSpeech(text, rate) {
    if (!("speechSynthesis" in window)) {
      showToast("当前浏览器暂不支持语音朗读");
      return;
    }
    try {
      window.speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance(String(text || ""));
      u.lang = "zh-CN";
      var voice = pickBestVoice("zh-CN");
      if (voice) u.voice = voice;
      u.rate = rate || 0.92;
      u.pitch = 1.0;
      window.speechSynthesis.speak(u);
    } catch (_) {
      /* ignore */
    }
  }

  function speakChinese(text, rate, audioUrl) {
    if (audioUrl) {
      playNeuralAudio(audioUrl, function () { speakChineseWebSpeech(text, rate); }, { rate: 1.0 });
      return;
    }
    stopNeuralAudio();
    speakChineseWebSpeech(text, rate);
  }

  function resolveIllust(story, idx) {
    if (story.assets && Array.isArray(story.assets.ai_illust_urls) && story.assets.ai_illust_urls[idx]) {
      return story.assets.ai_illust_urls[idx];
    }
    var rel = story.illustrations && story.illustrations[idx];
    var base = window.XX_ASSET_BASE || "../"; return rel ? base + rel : base + "assets/00-overview-02.svg";
  }

  // ---------- Dual-Illustrated Bedtime Picture-Book Reader Modal ----------
  var readerModal = document.getElementById("story-reader-modal");
  var readerMeta = document.getElementById("reader-meta");
  var readerTitle = document.getElementById("reader-title");
  var readerBody = document.getElementById("reader-body");
  var btnReaderClose = document.getElementById("btn-reader-close");
  var btnReaderDone = document.getElementById("btn-reader-done");
  var btnReaderAi = document.getElementById("btn-reader-ai");
  var btnReaderTts = document.getElementById("btn-reader-tts");
  var btnReaderEnTts = document.getElementById("btn-reader-en-tts");
  var btnReaderPrint = document.getElementById("btn-reader-print");
  var btnReaderFlip = document.getElementById("btn-reader-flip");
  var btnFontDec = document.getElementById("btn-reader-font-dec");
  var btnFontInc = document.getElementById("btn-reader-font-inc");
  var ttsPlaying = false;
  var ttsLang = "zh-CN";
  var ttsQueue = [];
  var readerLangMode = "bi";
  var readerFlipMode = false;
  var readerActPage = 0;
  var readerActTotal = 4;
  try {
    var savedLang = localStorage.getItem("xiangxiang_reader_lang");
    if (savedLang === "zh" || savedLang === "bi" || savedLang === "en") readerLangMode = savedLang;
    if (localStorage.getItem("xiangxiang_reader_flip") === "1") readerFlipMode = true;
  } catch (_) {
    /* ignore */
  }

  function applyReaderFlipMode() {
    if (!readerBody) return;
    readerBody.classList.toggle("flip-mode", readerFlipMode);
    if (btnReaderFlip) {
      btnReaderFlip.textContent = readerFlipMode ? "📜 全文卷轴" : "📖 翻页绘本";
      btnReaderFlip.classList.toggle("is-active", readerFlipMode);
    }
    var sections = readerBody.querySelectorAll(".reader-act");
    readerActTotal = sections.length || 1;
    if (readerActPage < 0) readerActPage = 0;
    if (readerActPage >= readerActTotal) readerActPage = readerActTotal - 1;
    sections.forEach(function (sec, idx) {
      sec.classList.toggle("is-current-page", !readerFlipMode || idx === readerActPage);
    });
    var pager = readerBody.querySelector(".reader-pager");
    if (pager) {
      pager.hidden = !readerFlipMode || readerActTotal <= 1;
      var ind = pager.querySelector(".reader-pager-ind");
      var prevBtn = pager.querySelector("[data-page-dir='-1']");
      var nextBtn = pager.querySelector("[data-page-dir='1']");
      var labels = ["起 · 故事开场", "承 · 探索互动", "转 · 魔法时刻", "合 · 暖心晚安"];
      if (ind) {
        ind.textContent = "第 " + (readerActPage + 1) + " / " + readerActTotal + " 页 · " + (labels[readerActPage] || "");
      }
      if (prevBtn) prevBtn.disabled = readerActPage <= 0;
      if (nextBtn) nextBtn.disabled = readerActPage >= readerActTotal - 1;
    }
    readerBody.scrollTop = 0;
  }

  if (btnReaderFlip) {
    btnReaderFlip.addEventListener("click", function () {
      readerFlipMode = !readerFlipMode;
      try { localStorage.setItem("xiangxiang_reader_flip", readerFlipMode ? "1" : "0"); } catch (_) { /* ignore */ }
      applyReaderFlipMode();
    });
  }

  function applyReaderLangMode() {
    if (!readerBody) return;
    readerBody.classList.remove("lang-zh", "lang-bi", "lang-en");
    readerBody.classList.add("lang-" + readerLangMode);
    document.querySelectorAll(".bi-btn").forEach(function (b) {
      b.classList.toggle("active", b.dataset.lang === readerLangMode);
    });
    try { localStorage.setItem("xiangxiang_reader_lang", readerLangMode); } catch (_) { /* ignore */ }
  }
  document.querySelectorAll(".bi-btn").forEach(function (b) {
    b.addEventListener("click", function () {
      readerLangMode = b.dataset.lang || "bi";
      applyReaderLangMode();
    });
  });

  var storyAudioState = {
    el: null,
    lang: "zh",
    rate: 0.85,
    autoFlip: true,
    sleepMode: "off", // "off" | "track" | "10m" | "15m"
    sleepDeadline: 0,
    sleepTimerId: null,
    actRatios: [0, 0.25, 0.5, 0.75],
    currentAct: 0,
    cachingUrl: "",
  };
  try {
    var savedRate = parseFloat(localStorage.getItem("xiangxiang_audio_rate") || "");
    if (savedRate === 0.85 || savedRate === 1.0 || savedRate === 1.15) {
      storyAudioState.rate = savedRate;
    } else {
      storyAudioState.rate = 1.0;
    }
    var savedAutoFlip = localStorage.getItem("xiangxiang_audio_autoflip");
    if (savedAutoFlip === "0") storyAudioState.autoFlip = false;
  } catch (_) {
    storyAudioState.rate = 1.0;
  }

  function formatMmSs(sec) {
    if (!isFinite(sec) || sec < 0) return "0:00";
    var s = Math.floor(sec);
    var m = Math.floor(s / 60);
    var r = s % 60;
    return m + ":" + (r < 10 ? "0" : "") + r;
  }

  function computeActBoundaryRatios(story, lang) {
    var acts =
      Array.isArray(story && story.acts) && story.acts.length >= 2
        ? story.acts
        : [(story && story.part1) || [], (story && story.part2) || []];
    var introW = lang === "zh" ? String((story && story.title) || "").length + 10 : 0;
    var weights = acts.map(function (blocks, idx) {
      var w = idx === 0 ? introW : 0;
      (blocks || []).forEach(function (b) {
        if (!b || (b.type !== "text" && b.type !== "quote")) return;
        if (lang === "zh") {
          var t = String(b.text || "").replace(/\s+/g, "");
          var pauses = (t.match(/[。！？…；]/g) || []).length * 3;
          w += t.length + pauses + 4;
        } else {
          var e = String(b.en || "").trim();
          if (e) {
            var words = e.split(/\s+/).length;
            var ep = (e.match(/[.!?]/g) || []).length * 2;
            w += words + ep + 2;
          }
        }
      });
      return Math.max(w, 1);
    });
    if (lang === "en" && story && story.goodnight_spell) {
      weights[weights.length - 1] += String(story.goodnight_spell).split(/\s+/).length + 2;
    }
    var total = weights.reduce(function (a, b) { return a + b; }, 0) || 1;
    var ratios = [];
    var acc = 0;
    for (var i = 0; i < weights.length; i++) {
      ratios.push(acc / total);
      acc += weights[i];
    }
    return ratios;
  }

  function isStoryAudioCached(url) {
    if (!url || !("caches" in window)) return Promise.resolve(false);
    return caches
      .open(STORY_AUDIO_CACHE)
      .then(function (c) { return c.match(url, { ignoreVary: true }); })
      .then(function (hit) { return Boolean(hit); })
      .catch(function () { return false; });
  }

  function cacheStoryAudioUrl(url, silent) {
    if (!url || !("caches" in window)) return Promise.resolve(false);
    if (storyAudioState.cachingUrl === url) return Promise.resolve(false);
    return isStoryAudioCached(url).then(function (exists) {
      if (exists) return true;
      storyAudioState.cachingUrl = url;
      return fetch(new Request(url, { mode: "no-cors" }))
        .then(function (res) {
          if (!res || (res.type !== "opaque" && !res.ok)) return false;
          return caches.open(STORY_AUDIO_CACHE).then(function (c) {
            return c.put(url, res).then(function () {
              if (!silent) showToast("✅ 本篇语音已存进本机离线缓存，下次无网也能秒播！");
              return true;
            });
          });
        })
        .catch(function () { return false; })
        .finally(function () {
          if (storyAudioState.cachingUrl === url) storyAudioState.cachingUrl = "";
        });
    });
  }

  function clearSleepTimer() {
    if (storyAudioState.sleepTimerId) {
      clearInterval(storyAudioState.sleepTimerId);
      storyAudioState.sleepTimerId = null;
    }
    storyAudioState.sleepDeadline = 0;
  }

  function updateAudioDockUi() {
    var dock = document.getElementById("reader-audio-dock");
    if (!dock) return;
    var el = storyAudioState.el;
    var playing = Boolean(el && !el.paused && !el.ended);
    var playBtn = dock.querySelector(".audio-play-btn");
    if (playBtn) playBtn.textContent = playing ? "⏸ 暂停" : "▶ 播放";
    dock.querySelectorAll(".audio-lang-btn").forEach(function (b) {
      b.classList.toggle("active", b.dataset.audioLang === storyAudioState.lang);
    });
    dock.querySelectorAll(".audio-act-pill").forEach(function (b) {
      b.classList.toggle("active", Number(b.dataset.actIdx) === storyAudioState.currentAct);
    });
    var flipBtn = dock.querySelector(".audio-autoflip-btn");
    if (flipBtn) {
      flipBtn.classList.toggle("active", storyAudioState.autoFlip);
      flipBtn.textContent = storyAudioState.autoFlip ? "📖 随声翻页：开" : "📖 随声翻页：关";
    }
    var rateBtn = dock.querySelector(".audio-rate-btn");
    if (rateBtn) {
      var rLabel =
        storyAudioState.rate <= 0.86
          ? "🐢 0.85× 哄睡"
          : storyAudioState.rate >= 1.1
            ? "🐇 1.15× 轻快"
            : "🚶 1.0× 标准";
      rateBtn.textContent = rLabel;
    }
    var sleepBtn = dock.querySelector(".audio-sleep-btn");
    if (sleepBtn) {
      var sMap = {
        off: "🌙 渐弱定时：关",
        track: "🌙 本篇渐弱停",
        "10m": "🌙 10分渐弱停",
        "15m": "🌙 15分渐弱停",
      };
      var sTxt = sMap[storyAudioState.sleepMode] || sMap.off;
      if (storyAudioState.sleepDeadline > Date.now() && playing) {
        var leftSec = Math.max(0, Math.ceil((storyAudioState.sleepDeadline - Date.now()) / 1000));
        sTxt = "🌙 剩余 " + formatMmSs(leftSec);
      }
      sleepBtn.textContent = sTxt;
      sleepBtn.classList.toggle("active", storyAudioState.sleepMode !== "off");
    }
    if (btnReaderTts) {
      btnReaderTts.textContent =
        (playing && storyAudioState.lang === "zh") || (ttsPlaying && ttsLang === "zh-CN")
          ? "⏹️ 停中文"
          : "🔊 中文朗读";
    }
    if (btnReaderEnTts) {
      btnReaderEnTts.textContent =
        (playing && storyAudioState.lang === "en") || (ttsPlaying && ttsLang === "en-US")
          ? "⏹️ 停英文"
          : "🔤 英文朗读";
    }
  }

  function refreshCacheBadge(url) {
    var dock = document.getElementById("reader-audio-dock");
    if (!dock) return;
    var btn = dock.querySelector(".audio-cache-btn");
    if (!btn) return;
    if (!url || !("caches" in window)) {
      btn.hidden = true;
      return;
    }
    btn.hidden = false;
    isStoryAudioCached(url).then(function (cached) {
      btn.textContent = cached ? "✅ 已离线秒播" : "⬇️ 缓存离线听";
      btn.classList.toggle("is-cached", cached);
    });
  }

  function armSleepTimer() {
    clearSleepTimer();
    var el = storyAudioState.el;
    if (el) el.volume = 1.0;
    if (storyAudioState.sleepMode === "10m") {
      storyAudioState.sleepDeadline = Date.now() + 10 * 60 * 1000;
    } else if (storyAudioState.sleepMode === "15m") {
      storyAudioState.sleepDeadline = Date.now() + 15 * 60 * 1000;
    } else {
      storyAudioState.sleepDeadline = 0;
    }
    if (storyAudioState.sleepDeadline > 0) {
      storyAudioState.sleepTimerId = setInterval(function () {
        var audioEl = storyAudioState.el;
        if (!audioEl || audioEl.paused) {
          updateAudioDockUi();
          return;
        }
        var remMs = storyAudioState.sleepDeadline - Date.now();
        if (remMs <= 0) {
          audioEl.pause();
          audioEl.volume = 1.0;
          clearSleepTimer();
          storyAudioState.sleepMode = "off";
          updateAudioDockUi();
          showToast("🌙 睡前定时已温柔渐弱暂停，晚安想想！");
          return;
        }
        // Smooth 20-second lullaby fade-out before stopping
        if (remMs < 20000) {
          audioEl.volume = Math.max(0.03, remMs / 20000);
        } else {
          audioEl.volume = 1.0;
        }
        updateAudioDockUi();
      }, 500);
    }
  }

  function stopStoryDockAudio() {
    clearSleepTimer();
    if (storyAudioState.el) {
      try {
        storyAudioState.el.pause();
        storyAudioState.el.volume = 1.0;
      } catch (_) {
        /* ignore */
      }
    }
    updateAudioDockUi();
  }

  function playStoryAudioAtAct(lang, actIdx) {
    if (!activeStory) return;
    var el = storyAudioState.el;
    var url = storyAudioUrl(activeStory, lang);
    if (!url || !el) {
      stopStoryTts();
      startWebSpeechStory(lang === "en" ? "en-US" : "zh-CN", actIdx);
      return;
    }
    stopNeuralAudio();
    if ("speechSynthesis" in window) {
      try { window.speechSynthesis.cancel(); } catch (_) { /* ignore */ }
    }
    ttsPlaying = false;
    var switching = storyAudioState.lang !== lang || el.dataset.loadedUrl !== url;
    storyAudioState.lang = lang;
    storyAudioState.actRatios = computeActBoundaryRatios(activeStory, lang);
    var targetAct = typeof actIdx === "number" ? Math.max(0, Math.min(actIdx, storyAudioState.actRatios.length - 1)) : null;

    function seekAndPlay() {
      el.playbackRate = storyAudioState.rate;
      el.volume = 1.0;
      if (targetAct !== null && isFinite(el.duration) && el.duration > 0) {
        var ratio = storyAudioState.actRatios[targetAct] || 0;
        el.currentTime = Math.min(el.duration - 0.5, el.duration * ratio);
        storyAudioState.currentAct = targetAct;
        if (readerFlipMode) {
          readerActPage = targetAct;
          applyReaderFlipMode();
        }
      }
      armSleepTimer();
      var p = el.play();
      if (p && typeof p.catch === "function") {
        p.catch(function () {
          startWebSpeechStory(lang === "en" ? "en-US" : "zh-CN", targetAct || 0);
        });
      }
      // Auto-cache this story MP3 in background for 0ms offline playback next time
      cacheStoryAudioUrl(url, true).then(function (ok) {
        if (ok) refreshCacheBadge(url);
      });
      updateAudioDockUi();
    }

    if (switching) {
      el.dataset.loadedUrl = url;
      el.src = url;
      refreshCacheBadge(url);
      if (targetAct !== null && targetAct > 0) {
        el.onloadedmetadata = function () {
          el.onloadedmetadata = null;
          seekAndPlay();
        };
        el.load();
      } else {
        seekAndPlay();
      }
    } else {
      seekAndPlay();
    }
  }

  function clearTtsHighlight() {
    if (!readerBody) return;
    readerBody.querySelectorAll(".tts-active").forEach(function (el) {
      el.classList.remove("tts-active");
    });
  }

  function stopStoryTts() {
    ttsPlaying = false;
    ttsQueue = [];
    clearTtsHighlight();
    stopNeuralAudio();
    stopStoryDockAudio();
    if ("speechSynthesis" in window) {
      try { window.speechSynthesis.cancel(); } catch (_) { /* ignore */ }
    }
    if (btnReaderTts) btnReaderTts.textContent = "🔊 中文朗读";
    if (btnReaderEnTts) btnReaderEnTts.textContent = "🔤 英文朗读";
  }

  function speakNextStoryChunk() {
    if (!ttsPlaying || !ttsQueue.length) {
      stopStoryTts();
      return;
    }
    var item = ttsQueue.shift();
    var text = typeof item === "string" ? item : item.text;
    clearTtsHighlight();
    if (item && item.el) {
      if (typeof item.actIdx === "number" && storyAudioState.autoFlip && readerFlipMode && readerActPage !== item.actIdx) {
        readerActPage = item.actIdx;
        applyReaderFlipMode();
      }
      item.el.classList.add("tts-active");
      try { item.el.scrollIntoView({ behavior: "smooth", block: "center" }); } catch (_) { /* ignore */ }
    }
    try {
      var u = new SpeechSynthesisUtterance(text);
      u.lang = ttsLang;
      var voice = pickBestVoice(ttsLang);
      if (voice) u.voice = voice;
      var baseRate = ttsLang === "en-US" ? 0.90 : 0.92;
      u.rate = Math.max(0.7, Math.min(1.3, baseRate * storyAudioState.rate));
      u.pitch = 1.0;
      u.onend = function () {
        if (ttsPlaying) speakNextStoryChunk();
      };
      u.onerror = function () {
        stopStoryTts();
      };
      window.speechSynthesis.speak(u);
    } catch (_) {
      stopStoryTts();
    }
  }

  function startWebSpeechStory(lang, startActIdx) {
    if (!("speechSynthesis" in window)) {
      showToast(lang === "zh-CN" ? "当前浏览器暂不支持中文朗读，请妈妈亲自温柔演读哦" : "当前浏览器暂不支持英文朗读");
      stopStoryTts();
      return;
    }
    ttsLang = lang;
    ttsQueue = [];
    var fromAct = typeof startActIdx === "number" ? startActIdx : 0;
    var actSections = readerBody ? readerBody.querySelectorAll(".reader-act") : [];
    if (lang === "zh-CN") {
      if (fromAct === 0) {
        ttsQueue.push({ text: "今晚的故事叫，" + activeStory.title + "。", el: null, actIdx: 0 });
      }
      Array.prototype.forEach.call(actSections, function (sec, sIdx) {
        if (sIdx < fromAct) return;
        var paraNodes = sec.querySelectorAll(".reader-para-wrap, .reader-pause");
        Array.prototype.forEach.call(paraNodes, function (node) {
          var zhNode = node.classList.contains("reader-pause") ? node : node.querySelector(".reader-zh");
          var clean = zhNode ? String(zhNode.textContent || "").replace(/^💬\s*/, "").trim() : "";
          if (clean) ttsQueue.push({ text: clean, el: node, actIdx: sIdx });
        });
      });
    } else {
      Array.prototype.forEach.call(actSections, function (sec, sIdx) {
        if (sIdx < fromAct) return;
        var enNodes = sec.querySelectorAll(".reader-para-wrap");
        Array.prototype.forEach.call(enNodes, function (node) {
          var btn = node.querySelector(".reader-en-speak");
          var enText = btn ? String(btn.dataset.en || "").trim() : "";
          if (enText) ttsQueue.push({ text: enText, el: node, actIdx: sIdx });
        });
      });
      if (!ttsQueue.length && activeStory.goodnight_spell) {
        ttsQueue.push({ text: activeStory.goodnight_spell.split("（")[0].split("(")[0].trim(), el: null, actIdx: actSections.length - 1 });
      }
      if (!ttsQueue.length) {
        showToast("本篇暂无英文句子可朗读");
        stopStoryTts();
        return;
      }
    }
    ttsPlaying = true;
    if (lang === "zh-CN" && btnReaderTts) btnReaderTts.textContent = "⏹️ 停中文";
    if (lang === "en-US" && btnReaderEnTts) btnReaderEnTts.textContent = "⏹️ 停英文";
    speakNextStoryChunk();
  }

  if (btnReaderTts) {
    btnReaderTts.addEventListener("click", function () {
      if (!activeStory) return;
      var el = storyAudioState.el;
      var dockPlayingZh = Boolean(el && !el.paused && !el.ended && storyAudioState.lang === "zh");
      if (dockPlayingZh || (ttsPlaying && ttsLang === "zh-CN")) {
        stopStoryTts();
        return;
      }
      playStoryAudioAtAct("zh", readerFlipMode ? readerActPage : null);
    });
  }

  if (btnReaderEnTts) {
    btnReaderEnTts.addEventListener("click", function () {
      if (!activeStory) return;
      var el = storyAudioState.el;
      var dockPlayingEn = Boolean(el && !el.paused && !el.ended && storyAudioState.lang === "en");
      if (dockPlayingEn || (ttsPlaying && ttsLang === "en-US")) {
        stopStoryTts();
        return;
      }
      playStoryAudioAtAct("en", readerFlipMode ? readerActPage : null);
    });
  }

  if (btnReaderPrint) {
    btnReaderPrint.addEventListener("click", function () {
      if (!activeStory) return;
      document.body.classList.add("printing-story");
      window.print();
      setTimeout(function () {
        document.body.classList.remove("printing-story");
      }, 800);
    });
    window.addEventListener("afterprint", function () {
      document.body.classList.remove("printing-story");
    });
  }
  var readerFontRem = 1.08;
  try {
    var savedFs = parseFloat(localStorage.getItem("xiangxiang_reader_fs") || "1.08");
    if (!isNaN(savedFs) && savedFs >= 0.9 && savedFs <= 1.45) readerFontRem = savedFs;
  } catch (_) {
    /* ignore */
  }
  function applyReaderFont() {
    if (readerBody) readerBody.style.setProperty("--reader-font-size", readerFontRem.toFixed(2) + "rem");
    try { localStorage.setItem("xiangxiang_reader_fs", readerFontRem.toFixed(2)); } catch (_) { /* ignore */ }
  }
  applyReaderFont();
  if (btnFontDec) {
    btnFontDec.addEventListener("click", function () {
      readerFontRem = Math.max(0.92, readerFontRem - 0.08);
      applyReaderFont();
    });
  }
  if (btnFontInc) {
    btnFontInc.addEventListener("click", function () {
      readerFontRem = Math.min(1.42, readerFontRem + 0.08);
      applyReaderFont();
    });
  }
  var activeStory = null;

  function renderStoryBlock(entry) {
    if (entry.type === "pause") {
      return '<div class="reader-pause">💬 ' + escapeHtml(entry.text) + "</div>";
    }
    var zhHtml = '<p class="reader-zh">' + escapeHtml(entry.text).replace(/\*([^*]+)\*/g, "<em>$1</em>") + "</p>";
    if (entry.en) {
      return (
        '<div class="reader-para-wrap">' +
        zhHtml +
        '<div class="reader-en-line">' +
        "<span>🔤 " + escapeHtml(entry.en) + "</span>" +
        '<button type="button" class="reader-en-speak" data-en="' + escapeHtml(entry.en) + '">🔊 听</button>' +
        "</div></div>"
      );
    }
    return '<div class="reader-para-wrap">' + zhHtml + "</div>";
  }

  var loadedStoryChunks = Object.create(null);
  function ensureStoryBody(story) {
    if (!story || Array.isArray(story.part1) || !story.chunk) {
      return Promise.resolve(story);
    }
    var fname = story.chunk;
    if (loadedStoryChunks[fname]) {
      return loadedStoryChunks[fname].then(function () { return story; });
    }
    loadedStoryChunks[fname] = fetch("./chunks/" + fname)
      .then(function (res) { return res.ok ? res.json() : {}; })
      .then(function (map) {
        allStories.forEach(function (st) {
          if (map && map[st.id]) Object.assign(st, map[st.id]);
        });
        return story;
      })
      .catch(function () {
        delete loadedStoryChunks[fname];
        return story;
      });
    return loadedStoryChunks[fname];
  }

  function openStoryReader(story) {
    if (!story || !readerModal) return;
    if (!Array.isArray(story.part1) && story.chunk) {
      readerTitle.textContent = "《" + story.title + "》";
      readerMeta.textContent = story.id + " · 正在翻开绘本…";
      readerBody.innerHTML = '<p style="text-align:center;color:var(--muted);padding:2rem 0;">📖 正在翻开 4 幕水彩双语绘本…</p>';
      readerModal.hidden = false;
      ensureStoryBody(story).then(function () {
        if (!Array.isArray(story.part1)) {
          readerBody.innerHTML = '<p style="text-align:center;color:var(--muted);padding:2rem 0;">⚠️ 离线状态下请先在联网时点击顶部「📥 离线包」缓存全书正文。</p>';
          return;
        }
        openStoryReader(story);
      });
      return;
    }
    stopStoryTts();
    activeStory = story;
    var biLabel = story.bilingual_mode === "full" ? "🌍 逐段中英双语" : "🎭 双语亲子小剧场";
    readerMeta.textContent =
      story.id + " · " + story.series + "（" + story.chapter_code + "）· 适龄 " + story.age + " · " + biLabel;
    readerTitle.textContent = "《" + story.title + "》";

    var storyActs =
      Array.isArray(story.acts) && story.acts.length >= 2
        ? story.acts
        : [story.part1 || [], story.part2 || []];
    var actCaptions =
      storyActs.length === 4
        ? [
            "第一幕 · 故事开场（指着画面和想想一起认识今晚的伙伴）",
            "第二幕 · 探索与互动（跟着画面轻轻停下来聊一聊）",
            "第三幕 · 魔法时刻（故事最亮眼的转折瞬间）",
            "第四幕 · 暖心晚安（轻轻收尾，抱抱准备睡觉）",
          ]
        : [
            "第一幕 · 故事开场插画（指着画面和想想一起认识今晚的伙伴）",
            "第二幕 · 魔法时刻与暖心晚安插画",
          ];

    var html = "";
    var zhAudio = storyAudioUrl(story, "zh");
    var enAudio = storyAudioUrl(story, "en");
    var initLang = zhAudio ? "zh" : "en";
    var initUrl = initLang === "zh" ? zhAudio : enAudio;
    storyAudioState.lang = initLang;
    storyAudioState.currentAct = 0;
    storyAudioState.actRatios = computeActBoundaryRatios(story, initLang);

    if (zhAudio || enAudio) {
      var actShortLabels =
        storyActs.length === 4 ? ["1 起", "2 承", "3 转", "4 合"] : ["1 开场", "2 魔法"];
      html +=
        '<div id="reader-audio-dock" class="reader-audio-dock">' +
        '<audio id="reader-story-audio" preload="metadata"></audio>' +
        '<div class="audio-dock-row">' +
        '<button type="button" class="primary-btn audio-play-btn">▶ 播放</button>' +
        '<div class="audio-lang-switch" role="group" aria-label="音轨切换">' +
        (zhAudio ? '<button type="button" class="audio-lang-btn active" data-audio-lang="zh">🎙️ 中文妈妈</button>' : "") +
        (enAudio ? '<button type="button" class="audio-lang-btn" data-audio-lang="en">🎧 英文 Jenny</button>' : "") +
        "</div>" +
        '<input type="range" class="audio-seek" min="0" max="1000" value="0" aria-label="播放进度" />' +
        '<span class="audio-time">0:00 / 0:00</span>' +
        '<button type="button" class="pill-btn audio-cache-btn" title="存入本机离线缓存，无网也能秒开">⬇️ 缓存离线听</button>' +
        "</div>" +
        '<div class="audio-dock-row audio-dock-sub">' +
        '<div class="audio-act-pills" role="group" aria-label="按幕跳转">' +
        actShortLabels
          .map(function (lbl, i) {
            return (
              '<button type="button" class="audio-act-pill' +
              (i === 0 ? " active" : "") +
              '" data-act-idx="' +
              i +
              '">' +
              lbl +
              "</button>"
            );
          })
          .join("") +
        "</div>" +
        '<div class="audio-bedtime-ctrls">' +
        '<button type="button" class="audio-ctrl-pill audio-autoflip-btn active">📖 随声翻页：开</button>' +
        '<button type="button" class="audio-ctrl-pill audio-rate-btn">🚶 1.0× 标准</button>' +
        '<button type="button" class="audio-ctrl-pill audio-sleep-btn">🌙 渐弱定时：关</button>' +
        "</div>" +
        "</div>" +
        "</div>";
    }

    storyActs.forEach(function (blocks, idx) {
      var actNo = idx + 1;
      var imgUrl = resolveIllust(story, idx);
      var cap = actCaptions[idx] || ("第 " + actNo + " 幕手绘插画");
      html +=
        '<section class="reader-act reader-act-' + actNo + '">' +
        '<figure class="reader-fig-wrap">' +
        '<img class="reader-fig" src="' + escapeHtml(imgUrl) + '" alt="第' + actNo + '幕手绘插画：' + escapeHtml(story.title) + '" />' +
        '<figcaption class="reader-fig-cap">' +
        "<span>" + escapeHtml(cap) + "</span>" +
        ' <button type="button" class="act-play-here-btn" data-play-act="' + idx + '">🔊 从本幕起播</button>' +
        "</figcaption>" +
        "</figure>" +
        (blocks || []).map(renderStoryBlock).join("");

      if (idx === storyActs.length - 1) {
        if (story.bilingual_mode !== "full" && Array.isArray(story.bilingual_lines) && story.bilingual_lines.length) {
          html +=
            '<div class="reader-theater-box">' +
            "<h3>🎭 本篇双语亲子小剧场（点 🔊 听慢速地道英文）</h3>" +
            story.bilingual_lines
              .map(function (ln) {
                return (
                  '<div class="theater-item">' +
                  '<div><div class="theater-en">' + escapeHtml(ln.en) + '</div><div class="theater-zh">' + escapeHtml(ln.zh) + "</div></div>" +
                  '<button type="button" class="reader-en-speak" data-en="' + escapeHtml(ln.en) + '">🔊 听英文</button>' +
                  "</div>"
                );
              })
              .join("") +
            "</div>";
        }
        if (story.mom_tip || story.goodnight_spell) {
          html += '<div class="reader-tip">';
          if (story.mom_tip) {
            html += "<p style='margin:0 0 0.5rem;'>" + escapeHtml(story.mom_tip).replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>") + "</p>";
          }
          if (story.goodnight_spell) {
            html +=
              '<div style="display:flex;flex-wrap:wrap;gap:0.6rem;align-items:center;">' +
              "<span>✨ 晚安双语咒语：<strong>" + escapeHtml(story.goodnight_spell) + "</strong></span>" +
              '<button id="btn-speak-spell" class="radar-link-btn" type="button">🔊 慢速朗读咒语</button>' +
              "</div>";
          }
          html += "</div>";
        }
      }
      html += "</section>";
    });

    html +=
      '<nav class="reader-pager" aria-label="绘本翻页导航" hidden>' +
      '<button type="button" class="secondary-btn" data-page-dir="-1">⬅ 上一页</button>' +
      '<span class="reader-pager-ind"></span>' +
      '<button type="button" class="primary-btn" data-page-dir="1">下一页 ➡</button>' +
      "</nav>";

    html +=
      '<p class="reader-web-link" style="margin-top:1.1rem;text-align:center;">' +
      '<a class="radar-link-btn" href="../' + escapeHtml(story.chapter_slug) + '/">📖 在电子书正文页面阅读本卷 →</a>' +
      "</p>";

    readerBody.innerHTML = html;
    readerActPage = 0;
    applyReaderLangMode();
    applyReaderFlipMode();
    readerBody.scrollTop = 0;

    readerBody.querySelectorAll(".reader-pager button").forEach(function (btn) {
      btn.addEventListener("click", function () {
        readerActPage += Number(btn.dataset.pageDir || 0);
        applyReaderFlipMode();
      });
    });

    readerBody.querySelectorAll(".act-play-here-btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var idx = Number(btn.dataset.playAct || 0);
        playStoryAudioAtAct(storyAudioState.lang || "zh", idx);
      });
    });

    var dock = document.getElementById("reader-audio-dock");
    var audioEl = document.getElementById("reader-story-audio");
    storyAudioState.el = audioEl || null;
    if (dock && audioEl && initUrl) {
      audioEl.dataset.loadedUrl = initUrl;
      audioEl.src = initUrl;
      audioEl.playbackRate = storyAudioState.rate;
      refreshCacheBadge(initUrl);
      updateAudioDockUi();

      var seekEl = dock.querySelector(".audio-seek");
      var timeEl = dock.querySelector(".audio-time");
      var seeking = false;

      function syncTimeUi() {
        var cur = audioEl.currentTime || 0;
        var dur = audioEl.duration || 0;
        if (timeEl) timeEl.textContent = formatMmSs(cur) + " / " + formatMmSs(dur);
        if (seekEl && !seeking && dur > 0) {
          seekEl.value = String(Math.round((cur / dur) * 1000));
        }
        if (dur > 0) {
          // Track-end gentle lullaby fade-out over the last 8 seconds when sleepMode === "track"
          if (storyAudioState.sleepMode === "track" && !audioEl.paused) {
            var rem = dur - cur;
            audioEl.volume = rem < 8 ? Math.max(0.05, rem / 8) : 1.0;
          }
          var prog = cur / dur;
          var ratios = storyAudioState.actRatios || [0, 0.25, 0.5, 0.75];
          var actIdx = 0;
          for (var k = ratios.length - 1; k >= 0; k--) {
            if (prog >= ratios[k]) {
              actIdx = k;
              break;
            }
          }
          if (actIdx !== storyAudioState.currentAct) {
            storyAudioState.currentAct = actIdx;
            if (storyAudioState.autoFlip && readerFlipMode && !audioEl.paused && readerActPage !== actIdx) {
              readerActPage = actIdx;
              applyReaderFlipMode();
            }
            updateAudioDockUi();
          }
        }
      }

      audioEl.addEventListener("loadedmetadata", syncTimeUi);
      audioEl.addEventListener("timeupdate", syncTimeUi);
      audioEl.addEventListener("play", updateAudioDockUi);
      audioEl.addEventListener("pause", updateAudioDockUi);
      audioEl.addEventListener("ended", function () {
        audioEl.volume = 1.0;
        clearSleepTimer();
        updateAudioDockUi();
        if (storyAudioState.sleepMode === "track") {
          showToast("🌙 本篇已温柔渐弱播完，晚安想想！");
        }
      });

      var playBtn = dock.querySelector(".audio-play-btn");
      if (playBtn) {
        playBtn.addEventListener("click", function () {
          if (audioEl.paused || audioEl.ended) {
            playStoryAudioAtAct(storyAudioState.lang, null);
          } else {
            audioEl.pause();
            updateAudioDockUi();
          }
        });
      }

      dock.querySelectorAll(".audio-lang-btn").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var lang = btn.dataset.audioLang || "zh";
          if (storyAudioState.lang === lang && !audioEl.paused) return;
          playStoryAudioAtAct(lang, readerFlipMode ? readerActPage : 0);
        });
      });

      dock.querySelectorAll(".audio-act-pill").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var idx = Number(btn.dataset.actIdx || 0);
          playStoryAudioAtAct(storyAudioState.lang, idx);
        });
      });

      if (seekEl) {
        seekEl.addEventListener("input", function () { seeking = true; });
        seekEl.addEventListener("change", function () {
          seeking = false;
          if (isFinite(audioEl.duration) && audioEl.duration > 0) {
            audioEl.currentTime = (Number(seekEl.value) / 1000) * audioEl.duration;
            syncTimeUi();
          }
        });
      }

      var autoFlipBtn = dock.querySelector(".audio-autoflip-btn");
      if (autoFlipBtn) {
        autoFlipBtn.addEventListener("click", function () {
          storyAudioState.autoFlip = !storyAudioState.autoFlip;
          try { localStorage.setItem("xiangxiang_audio_autoflip", storyAudioState.autoFlip ? "1" : "0"); } catch (_) { /* ignore */ }
          updateAudioDockUi();
          if (storyAudioState.autoFlip && !readerFlipMode) {
            readerFlipMode = true;
            try { localStorage.setItem("xiangxiang_reader_flip", "1"); } catch (_) { /* ignore */ }
            applyReaderFlipMode();
          }
        });
      }

      var rateBtn = dock.querySelector(".audio-rate-btn");
      if (rateBtn) {
        rateBtn.addEventListener("click", function () {
          var seq = [1.0, 0.85, 1.15];
          var curIdx = seq.indexOf(storyAudioState.rate);
          storyAudioState.rate = seq[(curIdx + 1) % seq.length];
          audioEl.playbackRate = storyAudioState.rate;
          try { localStorage.setItem("xiangxiang_audio_rate", String(storyAudioState.rate)); } catch (_) { /* ignore */ }
          updateAudioDockUi();
        });
      }

      var sleepBtn = dock.querySelector(".audio-sleep-btn");
      if (sleepBtn) {
        sleepBtn.addEventListener("click", function () {
          var seq = ["off", "track", "10m", "15m"];
          var curIdx = seq.indexOf(storyAudioState.sleepMode);
          storyAudioState.sleepMode = seq[(curIdx + 1) % seq.length];
          armSleepTimer();
          updateAudioDockUi();
        });
      }

      var cacheBtn = dock.querySelector(".audio-cache-btn");
      if (cacheBtn) {
        cacheBtn.addEventListener("click", function () {
          var curUrl = storyAudioUrl(story, storyAudioState.lang);
          if (!curUrl) return;
          cacheBtn.textContent = "⏳ 缓存中…";
          cacheStoryAudioUrl(curUrl, false).then(function () {
            refreshCacheBadge(curUrl);
          });
        });
      }
    }

    readerBody.querySelectorAll(".reader-en-speak").forEach(function (btn) {
      btn.addEventListener("click", function () {
        speakEnglish(btn.dataset.en || "");
      });
    });

    var speakSpellBtn = document.getElementById("btn-speak-spell");
    if (speakSpellBtn && story.goodnight_spell) {
      speakSpellBtn.addEventListener("click", function () {
        var eng = story.goodnight_spell.split("（")[0].split("(")[0].trim();
        speakEnglish(eng);
      });
    }

    readerModal.hidden = false;
    document.body.style.overflow = "hidden";
    playChime(659, 0.16);
  }

  function closeStoryReader() {
    stopStoryTts();
    if (!readerModal) return;
    readerModal.hidden = true;
    document.body.style.overflow = "";
  }

  if (btnReaderClose) btnReaderClose.addEventListener("click", closeStoryReader);
  if (readerModal) {
    readerModal.addEventListener("click", function (e) {
      if (e.target === readerModal) closeStoryReader();
    });
  }
  // Native mobile touch-swipe page flipping in Picture-Book Flip Mode
  if (readerBody) {
    var swipeStartX = null;
    var swipeStartY = 0;
    readerBody.addEventListener("touchstart", function (e) {
      if (!readerFlipMode || !e.touches || e.touches.length !== 1) return;
      if (e.target && e.target.closest("input, button, audio")) return;
      swipeStartX = e.touches[0].clientX;
      swipeStartY = e.touches[0].clientY;
    }, { passive: true });
    readerBody.addEventListener("touchend", function (e) {
      if (swipeStartX === null || !readerFlipMode || !e.changedTouches || !e.changedTouches.length) return;
      var dx = e.changedTouches[0].clientX - swipeStartX;
      var dy = e.changedTouches[0].clientY - swipeStartY;
      swipeStartX = null;
      if (Math.abs(dx) > 55 && Math.abs(dx) > Math.abs(dy) * 1.4) {
        readerActPage += dx < 0 ? 1 : -1;
        applyReaderFlipMode();
      }
    }, { passive: true });
  }
  document.addEventListener("keydown", function (e) {
    if (!readerModal || readerModal.hidden) return;
    if (e.key === "Escape") {
      closeStoryReader();
    } else if (readerFlipMode && e.key === "ArrowLeft") {
      readerActPage -= 1;
      applyReaderFlipMode();
    } else if (readerFlipMode && e.key === "ArrowRight") {
      readerActPage += 1;
      applyReaderFlipMode();
    }
  });

  if (btnReaderDone) {
    btnReaderDone.addEventListener("click", function () {
      if (!activeStory) return;
      if (profile.played_story_ids.indexOf(activeStory.id) === -1) {
        profile.played_story_ids.push(activeStory.id);
      }
      profile.stars.read = (profile.stars.read || 0) + 1;
      saveProfile();
      renderStars();
      renderStoryLibrary();
      playChime(880, 0.25);
      showToast("⭐ 太棒啦！《" + activeStory.title + "》已点亮 1 颗阅读小星星！");
    });
  }

  if (btnReaderAi) {
    btnReaderAi.addEventListener("click", function () {
      if (!activeStory) return;
      var prompt =
        "请沿用《想想的 3–6 岁成长手账》温暖零说教的童话风格，以「" +
        activeStory.series + "」世界观和《" + activeStory.title +
        "》里的伙伴为主角，续写一篇约 1,200 字的睡前新故事。\n" +
        "要求：带 1 首四句小童谣、2 处「停下来问想想」互动气口、2 句手绘插画画面描述和 1 句中英晚安咒语。\n" +
        "今天想想白天发生的真实小事（妈妈改这一行即可）：____";
      copyText(prompt, "✨ 已复制 AI 故事续写提示词！粘贴到任意大模型即可定制今晚故事");
    });
  }

  // ---------- 0. Age-Adaptive Growth Radar ----------
  var birthInput = document.getElementById("birth-month-input");
  var radarQuartersEl = document.getElementById("radar-quarters");
  var radarDashEl = document.getElementById("radar-dashboard");

  function computeMonthsFromBirth(ym) {
    if (!ym || !/^\d{4}-\d{2}$/.test(ym)) return 30;
    var parts = ym.split("-");
    var by = parseInt(parts[0], 10);
    var bm = parseInt(parts[1], 10);
    var now = new Date();
    var diff = (now.getFullYear() - by) * 12 + (now.getMonth() + 1 - bm);
    return Math.max(24, Math.min(72, diff));
  }

  function quarterIndexForMonths(m) {
    if (m < 30) return 0;
    var idx = Math.floor((m - 30) / 3);
    return Math.max(0, Math.min(curriculum.length - 1, idx));
  }

  if (birthInput) {
    birthInput.value = profile.birth_year_month || "2024-06";
  }
  var curQuarterIdx = quarterIndexForMonths(computeMonthsFromBirth(profile.birth_year_month));

  function renderRadar() {
    if (!radarQuartersEl || !radarDashEl || !curriculum.length) return;
    var ageM = computeMonthsFromBirth(profile.birth_year_month);
    var q = curriculum[curQuarterIdx] || curriculum[0];

    radarQuartersEl.innerHTML = "";
    curriculum.forEach(function (item, idx) {
      var b = document.createElement("button");
      b.className = "chip" + (idx === curQuarterIdx ? " active" : "");
      b.textContent = item.id + " · " + item.months[0] + "–" + item.months[1] + "m";
      b.addEventListener("click", function () {
        curQuarterIdx = idx;
        renderRadar();
        playChime(587, 0.14);
      });
      radarQuartersEl.appendChild(b);
    });

    var qStories = allStories.filter(function (s) {
      return q.story_chapters.indexOf(s.chapter_slug) !== -1;
    }).slice(0, 4);

    var mindLinks = q.mind.map(function (m) {
      return '<a class="radar-link-btn" href="../' + m.slug + '/">💚 ' + m.code + " " + m.title + "</a>";
    }).join("");
    var readLinks = q.reading_art_ai.map(function (r) {
      return '<a class="radar-link-btn" href="../' + r.slug + '/">📖 ' + r.code + " " + r.title + "</a>";
    }).join("");
    var milestoneLis = q.milestones.map(function (m) {
      return "<li>" + escapeHtml(m) + "</li>";
    }).join("");

    radarDashEl.innerHTML =
      '<div class="radar-hero">' +
      "<h3>🗓️ 当前聚焦：" + escapeHtml(q.label) + " — " + escapeHtml(q.theme) + "</h3>" +
      '<p style="margin:0 0 0.5rem;font-size:0.9rem;">按本机设定，想想目前约 <strong>' + ageM +
      ' 个月</strong>（仅存于浏览器）。本季三大温柔里程碑：</p>' +
      '<ul style="margin:0 0 0.65rem;padding-left:1.2rem;font-size:0.9rem;">' + milestoneLis + "</ul>" +
      '<a class="radar-link-btn" href="../' + q.calendar_slug + '/">📅 打开本年度跨卷总控日历 →</a>' +
      "</div>" +
      '<div class="radar-grid">' +
      '<div class="radar-card"><h4>💚 心理健康底座</h4><p>先托稳安全感与情绪调节，再开启一切轻松陪伴。</p><div class="radar-links">' + mindLinks + "</div></div>" +
      '<div class="radar-card"><h4>🗣️ 本季英语 50 核心词</h4><p>区间：<strong>' + q.english.vocab_range[0] + "–" + q.english.vocab_range[1] +
      '</strong>（' + q.english.tier + '），每天餐桌顺口听 3 个即可。</p><div class="radar-links">' +
      '<button id="btn-radar-vocab" class="radar-link-btn" type="button">🪄 立刻去玩本季 50 词 →</button>' +
      '<a class="radar-link-btn" href="../' + q.english.slug + '/">📖 方法章</a></div></div>' +
      '<div class="radar-card"><h4>🔢 本季新加坡 CPA 数学</h4><p>' + escapeHtml(q.math.focus) + '</p><div class="radar-links">' +
      '<button id="btn-radar-math" class="radar-link-btn" type="button">🔢 打开对应 CPA 训练台 →</button>' +
      '<a class="radar-link-btn" href="../' + q.math.slug + '/">📖 数学章</a></div></div>' +
      '<div class="radar-card"><h4>🔬 阅读 · 精细动作 · AI 科学</h4><p>本季推荐实验：<strong>' + escapeHtml(q.science_exp) +
      '</strong></p><div class="radar-links">' + readLinks + "</div></div>" +
      '<div class="radar-card"><h4>🏃 本季体育感统与健康</h4><p>' + escapeHtml(q.pe.focus) + '</p><div class="radar-links">' +
      '<button id="btn-radar-pe" class="radar-link-btn" type="button">🎡 转一个今天的小运动 →</button>' +
      '<a class="radar-link-btn" href="../' + q.pe.slug + '/">📖 体育章</a></div></div>' +
      '<div class="radar-card"><h4>🤖 妈妈 AI 演进副驾</h4><p>白天遇到新鲜事？10 秒定制今晚专属故事或拆解卡壳数学题。</p><div class="radar-links">' +
      '<a class="radar-link-btn" href="../97-ai-copilot-and-evolution-guide/">✨ 妈妈 AI 副驾手册 →</a></div></div>' +
      "</div>" +
      '<h3 style="margin:0.4rem 0 0.7rem;">🌙 本季主打双图睡前绘本（点卡片直接看双幅手绘插画）</h3>' +
      '<div id="radar-story-list" class="story-grid"></div>';

    document.getElementById("btn-radar-vocab").addEventListener("click", function () {
      curQuarterVocabFilter = q.id;
      curTier = q.english.tier;
      curWordGroup = "全部";
      renderWords();
      switchTab("words");
    });
    document.getElementById("btn-radar-math").addEventListener("click", function () {
      mathMode = q.math.playground_mode || "count";
      document.querySelectorAll("#math-modes .chip").forEach(function (x) {
        x.classList.toggle("active", x.dataset.mode === mathMode);
      });
      newMathProblem();
      switchTab("math");
    });
    document.getElementById("btn-radar-pe").addEventListener("click", function () {
      switchTab("pe");
    });

    var rStoryBox = document.getElementById("radar-story-list");
    qStories.forEach(function (st) {
      rStoryBox.appendChild(createStoryCard(st));
    });
  }

  if (birthInput) {
    birthInput.addEventListener("change", function () {
      profile.birth_year_month = birthInput.value || "2024-06";
      saveProfile();
      curQuarterIdx = quarterIndexForMonths(computeMonthsFromBirth(profile.birth_year_month));
      renderRadar();
      showToast("🗓️ 已按想想当前月龄自动定位到 " + curriculum[curQuarterIdx].id);
    });
  }

  // ---------- 1. 120 Dual-Illustrated Bilingual Story Library ----------
  var curStoryCat = "全部 120 篇";
  var curStoryMood = "全部心情";
  var storyCatsEl = document.getElementById("story-cats");
  var storyMoodsEl = document.getElementById("story-moods");
  var storyListEl = document.getElementById("story-list");
  var STORY_MOODS = [
    "全部心情",
    "❤️ 想想最爱",
    "✅ 已讲过",
    "🌍 逐段双语绘本",
    "🌙 睡前安抚",
    "💛 情绪与勇气",
    "🌈 英语与童话",
    "🏮 中国神话",
    "🔢 数感思维",
    "🤸 习惯与运动",
  ];
  var storySearchQuery = "";
  var storySearchEl = document.getElementById("story-search-input");
  var storyProgressEl = document.getElementById("story-progress-pill");

  function updateStoryProgressPill() {
    if (!storyProgressEl) return;
    storyProgressEl.textContent =
      "✅ 已讲 " + profile.played_story_ids.length + "/" + allStories.length +
      " · ❤️ " + profile.favorite_story_ids.length;
  }

  function createStoryCard(s) {
    var card = document.createElement("div");
    card.className = "story-card";
    card.tabIndex = 0;
    var played = profile.played_story_ids.indexOf(s.id) !== -1;
    var faved = profile.favorite_story_ids.indexOf(s.id) !== -1;
    var isWatercolor = !!(s.illustrations && s.illustrations[0] && s.illustrations[0].indexOf(".webp") !== -1);
    var actCount = Array.isArray(s.illustrations) ? s.illustrations.length : 4;
    card.innerHTML =
      '<div class="story-cover-wrap">' +
      '<img class="story-thumb" loading="lazy" src="' + escapeHtml(resolveIllust(s, 0)) +
      '" alt="绘本封面：' + escapeHtml(s.title) + '" />' +
      '<div class="story-cover-badges">' +
      '<button type="button" class="cover-badge btn-flag-read' + (played ? " active-read" : "") + '" title="' + (played ? "已讲过" : "标记已讲") + '" aria-label="标记已讲">' + (played ? "✓" : "○") + "</button>" +
      '<button type="button" class="cover-badge btn-flag-fav' + (faved ? " active-fav" : "") + '" title="' + (faved ? "已收藏最爱" : "收藏最爱") + '" aria-label="收藏最爱">' + (faved ? "♥" : "♡") + "</button>" +
      "</div>" +
      "</div>" +
      '<div class="story-card-info">' +
      '<div class="story-title">' + escapeHtml(s.title) + "</div>" +
      '<div class="story-meta">' + escapeHtml(s.series) + " · " + (isWatercolor ? actCount + " 幕水彩双语" : "手绘双语") + "</div>" +
      "</div>";
    card.querySelector(".btn-flag-read").addEventListener("click", function (ev) {
      ev.stopPropagation();
      var idx = profile.played_story_ids.indexOf(s.id);
      if (idx === -1) {
        profile.played_story_ids.push(s.id);
        playChime(784, 0.14);
      } else {
        profile.played_story_ids.splice(idx, 1);
      }
      saveProfile();
      renderStoryLibrary();
    });
    card.querySelector(".btn-flag-fav").addEventListener("click", function (ev) {
      ev.stopPropagation();
      var idx = profile.favorite_story_ids.indexOf(s.id);
      if (idx === -1) {
        profile.favorite_story_ids.push(s.id);
        playChime(880, 0.14);
      } else {
        profile.favorite_story_ids.splice(idx, 1);
      }
      saveProfile();
      renderStoryLibrary();
    });
    card.addEventListener("click", function () {
      openStoryReader(s);
    });
    card.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        openStoryReader(s);
      }
    });
    return card;
  }

  function getStoryCats() {
    var seen = ["全部 120 篇"];
    allStories.forEach(function (s) {
      if (seen.indexOf(s.series) === -1) seen.push(s.series);
    });
    return seen;
  }

  function renderStoryLibrary() {
    if (!storyCatsEl || !storyListEl) return;
    updateStoryProgressPill();
    storyCatsEl.innerHTML = "";
    getStoryCats().forEach(function (cat) {
      var b = document.createElement("button");
      b.className = "chip" + (!storySearchQuery && cat === curStoryCat ? " active" : "");
      b.textContent = cat;
      b.addEventListener("click", function () {
        storySearchQuery = "";
        if (storySearchEl) storySearchEl.value = "";
        curStoryCat = cat;
        renderStoryLibrary();
      });
      storyCatsEl.appendChild(b);
    });
    if (storyMoodsEl) {
      storyMoodsEl.innerHTML = '<span class="mood-label">今晚想听哪种心情 / 打卡筛选：</span>';
      STORY_MOODS.forEach(function (m) {
        var mb = document.createElement("button");
        mb.type = "button";
        mb.className = "mood-chip" + (m === curStoryMood ? " active" : "");
        mb.textContent = m;
        mb.addEventListener("click", function () {
          curStoryMood = m;
          renderStoryLibrary();
        });
        storyMoodsEl.appendChild(mb);
      });
    }
    var q = (storySearchQuery || "").trim().toLowerCase();
    var filtered = allStories.filter(function (s) {
      if (q) {
        return (
          s.title.toLowerCase().indexOf(q) !== -1 ||
          s.series.toLowerCase().indexOf(q) !== -1 ||
          s.seed.toLowerCase().indexOf(q) !== -1 ||
          s.id.toLowerCase().indexOf(q) !== -1
        );
      }
      var catOk = curStoryCat === "全部 120 篇" || s.series === curStoryCat;
      var moodOk =
        curStoryMood === "全部心情" ||
        (curStoryMood === "❤️ 想想最爱" && profile.favorite_story_ids.indexOf(s.id) !== -1) ||
        (curStoryMood === "✅ 已讲过" && profile.played_story_ids.indexOf(s.id) !== -1) ||
        (Array.isArray(s.moods) && s.moods.indexOf(curStoryMood) !== -1);
      return catOk && moodOk;
    });
    storyListEl.innerHTML = "";
    if (!filtered.length) {
      storyListEl.innerHTML =
        '<div class="sketch-card" style="grid-column:1/-1;text-align:center;">这一筛选下暂时没有故事，点「全部 120 篇」或清空搜索框看看别的绘本吧 ✨</div>';
      return;
    }
    filtered.forEach(function (s) {
      storyListEl.appendChild(createStoryCard(s));
    });
  }

  if (storySearchEl) {
    storySearchEl.addEventListener("input", function () {
      storySearchQuery = storySearchEl.value || "";
      renderStoryLibrary();
    });
  }

  var btnPickTonight = document.getElementById("btn-pick-tonight");
  if (btnPickTonight && allStories.length) {
    btnPickTonight.addEventListener("click", function () {
      var s = allStories[randInt(0, allStories.length - 1)];
      openStoryReader(s);
    });
  }

  // ---------- 2. 600 Illustrated Bilingual Flashcards + Picture Audio Quiz ----------
  var vocabTiers = [];
  allVocab.forEach(function (w) {
    if (vocabTiers.indexOf(w.tier) === -1) vocabTiers.push(w.tier);
  });
  var curTier = vocabTiers[0] || "";
  var curWordGroup = "全部";
  var curQuarterVocabFilter = "";
  var wordSearchQuery = "";
  var quizMode = false;
  var quizTarget = null;
  var quizSolved = false;

  var wordTiersEl = document.getElementById("word-tiers");
  var wordCatsEl = document.getElementById("word-cats");
  var wordGridEl = document.getElementById("word-grid");
  var wordSearchEl = document.getElementById("word-search-input");
  var quizBoxEl = document.getElementById("word-quiz-box");
  var btnQuizToggle = document.getElementById("btn-word-quiz-toggle");

  var WORD_THEMES = {
    warm:    { bg: "#FFF7EC", stroke: "#E6C79C", accent: "#C85A32", soft: "#FDE8D7" },
    sky:     { bg: "#F2F8FF", stroke: "#B5D3F5", accent: "#2563EB", soft: "#DCEEFF" },
    meadow:  { bg: "#F2FAF3", stroke: "#B6DFC0", accent: "#2E7D5B", soft: "#DCF3E3" },
    ocean:   { bg: "#EFF9FC", stroke: "#A8DCEE", accent: "#0E7490", soft: "#D4F1FA" },
    magic:   { bg: "#F9F4FF", stroke: "#D4C0F5", accent: "#7C3AED", soft: "#ECE1FF" },
    cozy:    { bg: "#FDF6F0", stroke: "#E2C9B4", accent: "#B45309", soft: "#F6E5D6" },
    kitchen: { bg: "#FFF9EE", stroke: "#EBD09B", accent: "#D97706", soft: "#FDECC8" },
    school:  { bg: "#F7F8FC", stroke: "#C5CDE6", accent: "#3B5BDB", soft: "#E4E9FA" },
  };

  function svgFrame(themeKey, inner) {
    var t = WORD_THEMES[themeKey] || WORD_THEMES.warm;
    return (
      '<svg viewBox="0 0 220 116" xmlns="http://www.w3.org/2000/svg" role="img" aria-hidden="true">' +
      '<rect x="2" y="2" width="216" height="112" rx="14" fill="' + t.bg + '" stroke="' + t.stroke + '" stroke-width="2.2" stroke-dasharray="7 4"/>' +
      inner +
      "</svg>"
    );
  }

  function renderColorSvg(hex, sub) {
    if (hex === "rainbow") {
      var cols = ["#E63946", "#F97316", "#F4C430", "#2F9E44", "#2B7DE9", "#8B5CF6"];
      var dots = cols.map(function (c, idx) {
        var cx = 36 + idx * 30;
        var cy = idx % 2 === 0 ? 52 : 66;
        return '<circle cx="' + cx + '" cy="' + cy + '" r="15" fill="' + c + '" stroke="#2B2D42" stroke-width="1.8"/>';
      }).join("");
      return svgFrame("warm", dots + '<text x="192" y="30" font-size="22" text-anchor="middle">🎨</text>');
    }
    var isLight = hex === "#FFFFFF" || hex === "#F4C430" || hex === "#C0C8D4";
    var faceCol = isLight ? "#2B2D42" : "#FFFFFF";
    var splash =
      '<path d="M58 64 C52 34, 86 18, 114 26 C140 16, 174 34, 166 64 C174 90, 140 102, 112 96 C82 104, 50 88, 58 64 Z" fill="' + hex + '" stroke="#2B2D42" stroke-width="2.4"/>' +
      '<circle cx="96" cy="56" r="4" fill="' + faceCol + '"/>' +
      '<circle cx="126" cy="56" r="4" fill="' + faceCol + '"/>' +
      '<path d="M100 70 Q111 80 122 70" fill="none" stroke="' + faceCol + '" stroke-width="2.6" stroke-linecap="round"/>' +
      '<circle cx="42" cy="36" r="6" fill="' + hex + '" stroke="#2B2D42" stroke-width="1.4"/>' +
      '<circle cx="178" cy="84" r="5" fill="' + hex + '" stroke="#2B2D42" stroke-width="1.4"/>' +
      (sub ? '<text x="188" y="34" font-size="24" text-anchor="middle">' + escapeHtml(sub) + "</text>" : "");
    return svgFrame("warm", splash);
  }

  function renderNumberSvg(arg) {
    if (arg === "more") {
      return svgFrame(
        "warm",
        '<circle cx="44" cy="58" r="9" fill="#94A3B8"/><circle cx="66" cy="58" r="9" fill="#94A3B8"/>' +
        '<text x="98" y="64" font-size="22" font-weight="800" fill="#C85A32" text-anchor="middle">＜</text>' +
        '<circle cx="130" cy="44" r="9" fill="#F59E0B"/><circle cx="152" cy="44" r="9" fill="#F59E0B"/><circle cx="174" cy="44" r="9" fill="#F59E0B"/>' +
        '<circle cx="141" cy="70" r="9" fill="#F59E0B"/><circle cx="163" cy="70" r="9" fill="#F59E0B"/>'
      );
    }
    if (arg === "all") {
      var g = "";
      for (var ai = 0; ai < 6; ai++) {
        g += '<circle cx="' + (52 + ai * 23) + '" cy="58" r="9" fill="#C85A32"/>';
      }
      return svgFrame("warm", '<rect x="34" y="34" width="152" height="48" rx="24" fill="#FDE8D7" stroke="#C85A32" stroke-width="2.2" stroke-dasharray="5 3"/>' + g);
    }
    if (arg === "half" || arg === "quarter") {
      var slice = arg === "half"
        ? '<path d="M110 20 A38 38 0 0 1 110 96 Z" fill="#F59E0B" stroke="#2B2D42" stroke-width="2.2"/>'
        : '<path d="M110 58 L110 20 A38 38 0 0 1 148 58 Z" fill="#F59E0B" stroke="#2B2D42" stroke-width="2.2"/>';
      var lbl = arg === "half" ? "1/2" : "1/4";
      return svgFrame(
        "kitchen",
        '<circle cx="110" cy="58" r="38" fill="#FFFFFF" stroke="#2B2D42" stroke-width="2.2"/>' +
        slice +
        '<text x="176" y="66" font-size="22" font-weight="800" fill="#B45309" text-anchor="middle">' + lbl + "</text>"
      );
    }
    if (arg === "pair") {
      return svgFrame(
        "warm",
        '<text x="74" y="72" font-size="40" text-anchor="middle">🧦</text>' +
        '<text x="146" y="72" font-size="40" text-anchor="middle">🧦</text>' +
        '<path d="M90 36 Q110 20 130 36" fill="none" stroke="#C85A32" stroke-width="2.6" stroke-dasharray="4 3"/>' +
        '<text x="110" y="32" font-size="14" font-weight="800" fill="#C85A32" text-anchor="middle">× 2</text>'
      );
    }
    if (arg === "count") {
      return svgFrame(
        "school",
        '<circle cx="52" cy="58" r="22" fill="#FDE8D7" stroke="#C85A32" stroke-width="2.2"/><text x="52" y="66" font-size="22" font-weight="800" fill="#C85A32" text-anchor="middle">1</text>' +
        '<circle cx="110" cy="58" r="22" fill="#DCEEFF" stroke="#2563EB" stroke-width="2.2"/><text x="110" y="66" font-size="22" font-weight="800" fill="#2563EB" text-anchor="middle">2</text>' +
        '<circle cx="168" cy="58" r="22" fill="#DCF3E3" stroke="#2E7D5B" stroke-width="2.2"/><text x="168" y="66" font-size="22" font-weight="800" fill="#2E7D5B" text-anchor="middle">3</text>'
      );
    }
    var n = parseInt(arg, 10);
    if (isNaN(n)) n = 0;
    if (n === 0) {
      return svgFrame(
        "school",
        '<text x="64" y="76" font-size="54" font-weight="900" fill="#3B5BDB" text-anchor="middle">0</text>' +
        '<rect x="112" y="30" width="84" height="56" rx="10" fill="#FFFFFF" stroke="#94A3B8" stroke-width="2" stroke-dasharray="5 4"/>' +
        '<text x="154" y="64" font-size="14" font-weight="700" fill="#94A3B8" text-anchor="middle">空空的</text>'
      );
    }
    if (n === 100) {
      return svgFrame(
        "warm",
        '<text x="110" y="68" font-size="48" font-weight="900" fill="#C85A32" text-anchor="middle">100</text>' +
        '<text x="110" y="96" font-size="13" font-weight="700" fill="#B45309" text-anchor="middle">10 × 10 = 一百颗星 ⭐</text>'
      );
    }
    // Draw clean numeral on left + hand-drawn 10-frame (or dual 10-frame for 11-20) on right!
    var dotsHtml = "";
    if (n <= 10) {
      for (var i = 0; i < 10; i++) {
        var colIdx = i % 5;
        var rowIdx = Math.floor(i / 5);
        var rx = 92 + colIdx * 23;
        var ry = 34 + rowIdx * 26;
        dotsHtml += '<rect x="' + rx + '" y="' + ry + '" width="20" height="22" rx="5" fill="#FFFFFF" stroke="#D5C7AE" stroke-width="1.5"/>';
        if (i < n) {
          dotsHtml += '<circle cx="' + (rx + 10) + '" cy="' + (ry + 11) + '" r="6.5" fill="#C85A32"/>';
        }
      }
    } else {
      for (var j = 0; j < 20; j++) {
        var frame = Math.floor(j / 10);
        var local = j % 10;
        var c2 = local % 5;
        var r2 = Math.floor(local / 5);
        var x2 = 88 + c2 * 23;
        var y2 = (frame === 0 ? 18 : 64) + r2 * 20;
        dotsHtml += '<rect x="' + x2 + '" y="' + y2 + '" width="19" height="17" rx="4" fill="#FFFFFF" stroke="#D5C7AE" stroke-width="1.3"/>';
        if (j < n) {
          dotsHtml += '<circle cx="' + (x2 + 9.5) + '" cy="' + (y2 + 8.5) + '" r="5.2" fill="' + (frame === 0 ? "#C85A32" : "#2563EB") + '"/>';
        }
      }
    }
    return svgFrame(
      "warm",
      '<text x="46" y="76" font-size="48" font-weight="900" fill="#C85A32" text-anchor="middle">' + n + "</text>" +
      dotsHtml
    );
  }

  function renderShapeSvg(arg) {
    var face = '<circle cx="101" cy="54" r="3" fill="#2B2D42"/><circle cx="119" cy="54" r="3" fill="#2B2D42"/><path d="M103 65 Q110 72 117 65" fill="none" stroke="#2B2D42" stroke-width="2.2" stroke-linecap="round"/>';
    var map = {
      circle: '<circle cx="110" cy="58" r="38" fill="#FDE68A" stroke="#B45309" stroke-width="2.8"/>' + face,
      round: '<circle cx="110" cy="58" r="38" fill="#FBCFE8" stroke="#BE185D" stroke-width="2.8" stroke-dasharray="8 3"/>' + face,
      square: '<rect x="74" y="22" width="72" height="72" rx="6" fill="#BFDBFE" stroke="#1D4ED8" stroke-width="2.8"/>' + face,
      triangle: '<polygon points="110,18 66,94 154,94" fill="#BBF7D0" stroke="#15803D" stroke-width="2.8" stroke-linejoin="round"/>' +
        '<circle cx="102" cy="68" r="3" fill="#2B2D42"/><circle cx="118" cy="68" r="3" fill="#2B2D42"/><path d="M104 77 Q110 83 116 77" fill="none" stroke="#2B2D42" stroke-width="2.2" stroke-linecap="round"/>',
      oval: '<ellipse cx="110" cy="58" rx="54" ry="32" fill="#E9D5FF" stroke="#7E22CE" stroke-width="2.8"/>' + face,
      star: '<polygon points="110,14 123,43 155,46 130,67 138,98 110,81 82,98 90,67 65,46 97,43" fill="#FDE047" stroke="#CA8A04" stroke-width="2.6" stroke-linejoin="round"/>' + face,
      heart: '<path d="M110 96 C66 68, 56 36, 78 24 C94 16, 106 28, 110 38 C114 28, 126 16, 142 24 C164 36, 154 68, 110 96 Z" fill="#FDA4AF" stroke="#E11D48" stroke-width="2.6"/>' + face,
      diamond: '<polygon points="110,16 154,58 110,100 66,58" fill="#A5F3FC" stroke="#0E7490" stroke-width="2.8" stroke-linejoin="round"/>' + face,
      hexagon: '<polygon points="88,20 132,20 154,58 132,96 88,96 66,58" fill="#FDE68A" stroke="#D97706" stroke-width="2.8" stroke-linejoin="round"/>' + face,
      line: '<line x1="32" y1="58" x2="188" y2="58" stroke="#C85A32" stroke-width="6" stroke-linecap="round"/><circle cx="32" cy="58" r="6" fill="#2563EB"/><circle cx="188" cy="58" r="6" fill="#2563EB"/>',
      dot: '<circle cx="110" cy="58" r="14" fill="#C85A32"/><circle cx="110" cy="58" r="24" fill="none" stroke="#C85A32" stroke-width="1.8" stroke-dasharray="4 4"/>',
      cube: '<polygon points="110,18 152,36 110,54 68,36" fill="#DBEAFE" stroke="#1D4ED8" stroke-width="2.2"/><polygon points="68,36 110,54 110,98 68,80" fill="#93C5FD" stroke="#1D4ED8" stroke-width="2.2"/><polygon points="152,36 110,54 110,98 152,80" fill="#60A5FA" stroke="#1D4ED8" stroke-width="2.2"/>',
      sphere: '<circle cx="110" cy="58" r="38" fill="#FCA5A5" stroke="#B91C1C" stroke-width="2.4"/><ellipse cx="110" cy="58" rx="38" ry="13" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-dasharray="5 3"/><circle cx="95" cy="40" r="7" fill="#FFFFFF" opacity="0.65"/>',
      symmetry: '<line x1="110" y1="14" x2="110" y2="102" stroke="#C85A32" stroke-width="2.2" stroke-dasharray="5 4"/><ellipse cx="82" cy="48" rx="22" ry="16" fill="#FBCFE8" stroke="#BE185D" stroke-width="2"/><ellipse cx="138" cy="48" rx="22" ry="16" fill="#FBCFE8" stroke="#BE185D" stroke-width="2"/><ellipse cx="86" cy="74" rx="16" ry="13" fill="#FDE68A" stroke="#D97706" stroke-width="2"/><ellipse cx="134" cy="74" rx="16" ry="13" fill="#FDE68A" stroke="#D97706" stroke-width="2"/><rect x="106" y="34" width="8" height="48" rx="4" fill="#2B2D42"/>',
      pattern: '<circle cx="40" cy="58" r="15" fill="#F97316"/><polygon points="84,42 68,74 100,74" fill="#2563EB"/><circle cx="128" cy="58" r="15" fill="#F97316"/><polygon points="172,42 156,74 188,74" fill="#2563EB"/>',
      order: '<rect x="38" y="68" width="32" height="28" rx="5" fill="#BBF7D0" stroke="#15803D" stroke-width="2"/><rect x="94" y="48" width="32" height="48" rx="5" fill="#BFDBFE" stroke="#1D4ED8" stroke-width="2"/><rect x="150" y="26" width="32" height="70" rx="5" fill="#FDE68A" stroke="#B45309" stroke-width="2"/>',
      shape: '<circle cx="52" cy="58" r="22" fill="#FDE68A" stroke="#B45309" stroke-width="2.2"/><rect x="90" y="36" width="42" height="42" rx="5" fill="#BFDBFE" stroke="#1D4ED8" stroke-width="2.2"/><polygon points="172,34 148,78 196,78" fill="#BBF7D0" stroke="#15803D" stroke-width="2.2"/>',
      midpoint: '<line x1="34" y1="62" x2="186" y2="62" stroke="#2B2D42" stroke-width="3.5" stroke-linecap="round"/><circle cx="34" cy="62" r="5" fill="#64748B"/><circle cx="186" cy="62" r="5" fill="#64748B"/><circle cx="110" cy="62" r="10" fill="#F59E0B" stroke="#B45309" stroke-width="2.2"/><text x="110" y="40" font-size="13" font-weight="800" fill="#C85A32" text-anchor="middle">正中间</text>',
      balance: '<polygon points="110,58 96,94 124,94" fill="#D97706" stroke="#2B2D42" stroke-width="2"/><line x1="46" y1="58" x2="174" y2="58" stroke="#2B2D42" stroke-width="4" stroke-linecap="round"/><circle cx="62" cy="43" r="13" fill="#FCA5A5" stroke="#B91C1C" stroke-width="2"/><circle cx="158" cy="43" r="13" fill="#FCA5A5" stroke="#B91C1C" stroke-width="2"/>',
      add: '<circle cx="50" cy="58" r="11" fill="#C85A32"/><circle cx="76" cy="58" r="11" fill="#C85A32"/><text x="110" y="68" font-size="30" font-weight="900" fill="#2563EB" text-anchor="middle">+</text><circle cx="148" cy="58" r="11" fill="#2E7D5B"/>',
      plus: '<rect x="102" y="24" width="16" height="68" rx="6" fill="#2E7D5B"/><rect x="76" y="50" width="68" height="16" rx="6" fill="#2E7D5B"/>',
      minus: '<rect x="66" y="50" width="88" height="16" rx="6" fill="#C85A32"/>',
      equal: '<rect x="66" y="38" width="88" height="14" rx="6" fill="#2563EB"/><rect x="66" y="64" width="88" height="14" rx="6" fill="#2563EB"/>',
      total: '<rect x="28" y="32" width="164" height="52" rx="14" fill="#FEF3C7" stroke="#D97706" stroke-width="2.2"/><text x="110" y="66" font-size="26" font-weight="900" fill="#B45309" text-anchor="middle">2 + 3 = 5</text>',
    };
    return svgFrame("school", map[arg] || map.circle);
  }

  function renderSpaceSvg(arg) {
    var box = '<rect x="78" y="46" width="64" height="48" rx="8" fill="#FDE68A" stroke="#92400E" stroke-width="2.4"/>';
    var ball = function (cx, cy, r) {
      return '<circle cx="' + cx + '" cy="' + cy + '" r="' + (r || 15) + '" fill="#E63946" stroke="#7F1D1D" stroke-width="2.2"/>';
    };
    var map = {
      in: '<rect x="74" y="44" width="72" height="52" rx="8" fill="#FEF3C7" stroke="#92400E" stroke-width="2.4"/>' + ball(110, 68, 16) + '<path d="M74 68 L146 68 L146 96 L74 96 Z" fill="#FDE68A" opacity="0.65"/>',
      on: box + ball(110, 31, 15),
      under: '<rect x="74" y="20" width="72" height="42" rx="8" fill="#FDE68A" stroke="#92400E" stroke-width="2.4"/>' + ball(110, 82, 15),
      behind: ball(138, 46, 15) + '<rect x="76" y="44" width="66" height="50" rx="8" fill="#FDE68A" stroke="#92400E" stroke-width="2.4"/>',
      beside: '<rect x="52" y="44" width="62" height="48" rx="8" fill="#FDE68A" stroke="#92400E" stroke-width="2.4"/>' + ball(148, 76, 16),
      between: '<rect x="30" y="46" width="48" height="46" rx="8" fill="#FDE68A" stroke="#92400E" stroke-width="2.2"/>' + ball(110, 74, 16) + '<rect x="142" y="46" width="48" height="46" rx="8" fill="#FDE68A" stroke="#92400E" stroke-width="2.2"/>',
      near: '<text x="78" y="72" font-size="34" text-anchor="middle">👧</text><text x="128" y="72" font-size="32" text-anchor="middle">🍎</text><line x1="94" y1="86" x2="114" y2="86" stroke="#2E7D5B" stroke-width="3"/>',
      far: '<text x="44" y="72" font-size="30" text-anchor="middle">👧</text><line x1="68" y1="62" x2="150" y2="62" stroke="#64748B" stroke-width="2.4" stroke-dasharray="6 4"/><text x="176" y="72" font-size="30" text-anchor="middle">⛰️</text>',
      up: '<path d="M110 92 L110 28 M84 52 L110 24 L136 52" fill="none" stroke="#2E7D5B" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>',
      down: '<path d="M110 24 L110 88 M84 64 L110 92 L136 64" fill="none" stroke="#C85A32" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>',
      left: '<path d="M168 58 L54 58 M80 34 L50 58 L80 82" fill="none" stroke="#2563EB" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>',
      right: '<path d="M52 58 L166 58 M140 34 L170 58 L140 82" fill="none" stroke="#2E7D5B" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>',
      front: '<rect x="78" y="34" width="64" height="44" rx="8" fill="#E2E8F0" stroke="#64748B" stroke-width="2"/>' + ball(110, 78, 17),
      back: ball(110, 34, 15) + '<rect x="76" y="42" width="68" height="50" rx="8" fill="#BFDBFE" stroke="#1D4ED8" stroke-width="2.2"/>',
      big: '<circle cx="84" cy="58" r="38" fill="#FDE68A" stroke="#B45309" stroke-width="2.6"/><circle cx="164" cy="76" r="14" fill="#E2E8F0" stroke="#64748B" stroke-width="1.8"/>',
      small: '<circle cx="64" cy="58" r="32" fill="#E2E8F0" stroke="#64748B" stroke-width="1.8"/><circle cx="152" cy="72" r="15" fill="#F472B6" stroke="#BE185D" stroke-width="2.4"/>',
      tall: '<rect x="64" y="18" width="32" height="80" rx="8" fill="#86EFAC" stroke="#15803D" stroke-width="2.4"/><rect x="132" y="64" width="28" height="34" rx="6" fill="#E2E8F0" stroke="#64748B" stroke-width="1.8"/>',
      short: '<rect x="64" y="20" width="28" height="78" rx="6" fill="#E2E8F0" stroke="#64748B" stroke-width="1.8"/><rect x="130" y="64" width="32" height="34" rx="8" fill="#FCA5A5" stroke="#B91C1C" stroke-width="2.4"/>',
      long: '<rect x="26" y="34" width="168" height="18" rx="9" fill="#93C5FD" stroke="#1D4ED8" stroke-width="2.2"/><rect x="26" y="68" width="56" height="18" rx="9" fill="#E2E8F0" stroke="#64748B" stroke-width="1.8"/>',
      heavy: '<line x1="42" y1="74" x2="178" y2="44" stroke="#2B2D42" stroke-width="4"/><polygon points="110,60 98,94 122,94" fill="#94A3B8"/><text x="58" y="66" font-size="30" text-anchor="middle">🪨</text><text x="164" y="38" font-size="24" text-anchor="middle">🪶</text>',
      light: '<text x="110" y="64" font-size="40" text-anchor="middle">🪶</text><path d="M56 82 Q110 66 164 82" fill="none" stroke="#60A5FA" stroke-width="2.2" stroke-dasharray="5 4"/>',
      fast: '<text x="136" y="70" font-size="38" text-anchor="middle">🐆</text><line x1="36" y1="48" x2="88" y2="48" stroke="#F97316" stroke-width="3.5" stroke-linecap="round"/><line x1="48" y1="62" x2="94" y2="62" stroke="#F97316" stroke-width="3.5" stroke-linecap="round"/>',
      slow: '<text x="110" y="74" font-size="42" text-anchor="middle">🐢</text><path d="M40 88 L180 88" stroke="#86EFAC" stroke-width="3" stroke-dasharray="4 6"/>',
      thick: '<rect x="34" y="28" width="152" height="34" rx="8" fill="#FDBA74" stroke="#C2410C" stroke-width="2.4"/><rect x="34" y="78" width="152" height="8" rx="4" fill="#CBD5E1"/>',
      thin: '<rect x="34" y="28" width="152" height="28" rx="6" fill="#E2E8F0"/><rect x="34" y="74" width="152" height="9" rx="4" fill="#3B82F6"/>',
      wide: '<rect x="28" y="28" width="164" height="60" rx="10" fill="#BAE6FD" stroke="#0369A1" stroke-width="2.4"/><path d="M44 58 L176 58 M56 48 L44 58 L56 68 M164 48 L176 58 L164 68" fill="none" stroke="#0369A1" stroke-width="2.6"/>',
      narrow: '<rect x="90" y="22" width="40" height="72" rx="8" fill="#FBCFE8" stroke="#BE185D" stroke-width="2.4"/>',
      deep: '<path d="M36 28 L184 28 L166 96 L54 96 Z" fill="#BAE6FD" stroke="#0369A1" stroke-width="2.4"/><path d="M110 38 L110 84 M98 72 L110 86 L122 72" fill="none" stroke="#0369A1" stroke-width="3"/>',
      straight: '<line x1="30" y1="58" x2="190" y2="58" stroke="#2563EB" stroke-width="6" stroke-linecap="round"/>',
      curved: '<path d="M28 74 Q68 20 110 58 T192 46" fill="none" stroke="#C85A32" stroke-width="6" stroke-linecap="round"/>',
      same: '<text x="72" y="74" font-size="38" text-anchor="middle">⭐</text><text x="110" y="68" font-size="22" font-weight="900" fill="#2E7D5B" text-anchor="middle">=</text><text x="148" y="74" font-size="38" text-anchor="middle">⭐</text>',
      different: '<text x="72" y="74" font-size="38" text-anchor="middle">🍎</text><text x="110" y="68" font-size="22" font-weight="900" fill="#C85A32" text-anchor="middle">≠</text><text x="148" y="74" font-size="38" text-anchor="middle">🍌</text>',
      empty: '<path d="M74 28 L146 28 L138 92 L82 92 Z" fill="#FFFFFF" stroke="#64748B" stroke-width="2.6" stroke-dasharray="6 3"/><text x="110" y="66" font-size="14" font-weight="700" fill="#94A3B8" text-anchor="middle">空杯子</text>',
      full: '<path d="M74 28 L146 28 L138 92 L82 92 Z" fill="#FDE68A" stroke="#B45309" stroke-width="2.6"/><ellipse cx="110" cy="34" rx="33" ry="6" fill="#F59E0B"/>',
      bright: '<circle cx="110" cy="58" r="24" fill="#FDE047" stroke="#CA8A04" stroke-width="2.4"/><path d="M110 18 L110 28 M110 88 L110 98 M70 58 L80 58 M140 58 L150 58 M82 30 L89 37 M131 79 L138 86 M138 30 L131 37 M89 79 L82 86" stroke="#F59E0B" stroke-width="3.2" stroke-linecap="round"/>',
      dark: '<rect x="18" y="14" width="184" height="88" rx="12" fill="#1E293B"/><text x="92" y="68" font-size="34" text-anchor="middle">🌙</text><text x="142" y="54" font-size="20" text-anchor="middle">✨</text>',
      first: '<circle cx="52" cy="58" r="22" fill="#C85A32"/><text x="52" y="66" font-size="20" font-weight="900" fill="#FFFFFF" text-anchor="middle">1</text><circle cx="110" cy="58" r="18" fill="#E2E8F0"/><text x="110" y="64" font-size="16" fill="#64748B" text-anchor="middle">2</text><circle cx="164" cy="58" r="18" fill="#E2E8F0"/><text x="164" y="64" font-size="16" fill="#64748B" text-anchor="middle">3</text>',
      next: '<circle cx="52" cy="58" r="18" fill="#E2E8F0"/><text x="52" y="64" font-size="16" fill="#64748B" text-anchor="middle">1</text><circle cx="110" cy="58" r="22" fill="#2563EB"/><text x="110" y="66" font-size="20" font-weight="900" fill="#FFFFFF" text-anchor="middle">2</text><circle cx="164" cy="58" r="18" fill="#E2E8F0"/><text x="164" y="64" font-size="16" fill="#64748B" text-anchor="middle">3</text>',
      then: '<text x="64" y="68" font-size="26" text-anchor="middle">🌱</text><text x="110" y="66" font-size="24" font-weight="900" fill="#2E7D5B" text-anchor="middle">➜</text><text x="156" y="68" font-size="28" text-anchor="middle">🌸</text>',
      finally: '<circle cx="52" cy="58" r="18" fill="#E2E8F0"/><text x="52" y="64" font-size="16" fill="#64748B" text-anchor="middle">1</text><circle cx="110" cy="58" r="18" fill="#E2E8F0"/><text x="110" y="64" font-size="16" fill="#64748B" text-anchor="middle">2</text><circle cx="166" cy="58" r="22" fill="#2E7D5B"/><text x="166" y="66" font-size="20" font-weight="900" fill="#FFFFFF" text-anchor="middle">🏁</text>',
      before: '<circle cx="66" cy="58" r="22" fill="#FDE68A" stroke="#D97706" stroke-width="2.4"/><text x="66" y="64" font-size="14" font-weight="800" fill="#92400E" text-anchor="middle">先</text><text x="112" y="64" font-size="20" fill="#64748B" text-anchor="middle">➜</text><circle cx="156" cy="58" r="18" fill="#E2E8F0"/>',
      after: '<circle cx="64" cy="58" r="18" fill="#E2E8F0"/><text x="110" y="64" font-size="20" fill="#64748B" text-anchor="middle">➜</text><circle cx="156" cy="58" r="22" fill="#DCF3E3" stroke="#2E7D5B" stroke-width="2.4"/><text x="156" y="64" font-size="14" font-weight="800" fill="#2E7D5B" text-anchor="middle">后</text>',
    };
    return svgFrame("sky", map[arg] || map.in);
  }

  function renderTimeSvg(arg) {
    var calLabels = {
      mon: ["MON", "星期一", "#EF4444"], tue: ["TUE", "星期二", "#F97316"],
      wed: ["WED", "星期三", "#F59E0B"], thu: ["THU", "星期四", "#22C55E"],
      fri: ["FRI", "星期五", "#3B82F6"], sat: ["SAT", "星期六", "#8B5CF6"],
      sun: ["SUN", "星期日", "#EC4899"],
      today: ["TODAY", "今天 ⭐", "#C85A32"], tomorrow: ["NEXT", "明天 ➜", "#2563EB"],
      yesterday: ["PAST", "⬅ 昨天", "#64748B"], week: ["7 DAYS", "一周 7 天", "#2E7D5B"],
      month: ["30 DAYS", "一个月", "#D97706"], year: ["12 MON", "春夏秋冬", "#7C3AED"],
    };
    if (calLabels[arg]) {
      var info = calLabels[arg];
      return svgFrame(
        "school",
        '<rect x="54" y="18" width="112" height="82" rx="12" fill="#FFFFFF" stroke="#2B2D42" stroke-width="2.2"/>' +
        '<path d="M54 30 Q54 18 66 18 L154 18 Q166 18 166 30 L166 42 L54 42 Z" fill="' + info[2] + '"/>' +
        '<circle cx="78" cy="20" r="4" fill="#2B2D42"/><circle cx="142" cy="20" r="4" fill="#2B2D42"/>' +
        '<text x="110" y="70" font-size="22" font-weight="900" fill="#2B2D42" text-anchor="middle">' + info[0] + "</text>" +
        '<text x="110" y="90" font-size="12" font-weight="700" fill="#64748B" text-anchor="middle">' + info[1] + "</text>"
      );
    }
    if (arg === "morning" || arg === "afternoon" || arg === "evening" || arg === "night") {
      if (arg === "night") {
        return svgFrame("magic", '<rect x="14" y="14" width="192" height="88" rx="12" fill="#1E293B"/><text x="90" y="68" font-size="38" text-anchor="middle">🌙</text><text x="146" y="48" font-size="22" text-anchor="middle">⭐</text><text x="158" y="80" font-size="16" text-anchor="middle">✨</text>');
      }
      var sunPos = arg === "morning" ? [64, 62] : arg === "afternoon" ? [110, 38] : [156, 66];
      var skyFill = arg === "evening" ? "#FDE68A" : "#E0F2FE";
      return svgFrame(
        "sky",
        '<rect x="14" y="14" width="192" height="88" rx="12" fill="' + skyFill + '"/>' +
        '<path d="M22 86 Q110 66 198 86 L198 102 L22 102 Z" fill="#86EFAC"/>' +
        '<circle cx="' + sunPos[0] + '" cy="' + sunPos[1] + '" r="18" fill="#FACC15" stroke="#EA580C" stroke-width="2.2"/>'
      );
    }
    // Clock / hour / minute
    var handMin = arg === "minute" ? 'stroke="#2563EB" stroke-width="4.2"' : 'stroke="#2563EB" stroke-width="2.8"';
    var handHr = arg === "hour" ? 'stroke="#C85A32" stroke-width="5.2"' : 'stroke="#C85A32" stroke-width="3.8"';
    return svgFrame(
      "warm",
      '<circle cx="110" cy="58" r="40" fill="#FFFFFF" stroke="#B45309" stroke-width="2.8"/>' +
      '<text x="110" y="30" font-size="11" font-weight="800" fill="#2B2D42" text-anchor="middle">12</text>' +
      '<text x="140" y="62" font-size="11" font-weight="800" fill="#2B2D42" text-anchor="middle">3</text>' +
      '<text x="110" y="92" font-size="11" font-weight="800" fill="#2B2D42" text-anchor="middle">6</text>' +
      '<text x="80" y="62" font-size="11" font-weight="800" fill="#2B2D42" text-anchor="middle">9</text>' +
      '<line x1="110" y1="58" x2="110" y2="33" ' + handMin + ' stroke-linecap="round"/>' +
      '<line x1="110" y1="58" x2="132" y2="58" ' + handHr + ' stroke-linecap="round"/>' +
      '<circle cx="110" cy="58" r="3.6" fill="#2B2D42"/>'
    );
  }

  function renderSceneSvg(vis) {
    var bg = vis.bg || "warm";
    var t = WORD_THEMES[bg] || WORD_THEMES.warm;
    var backdrop = "";
    if (bg === "sky") {
      backdrop = '<circle cx="40" cy="30" r="14" fill="#FFFFFF" opacity="0.85"/><circle cx="54" cy="32" r="11" fill="#FFFFFF" opacity="0.85"/><circle cx="182" cy="84" r="14" fill="#FFFFFF" opacity="0.8"/>';
    } else if (bg === "meadow") {
      backdrop = '<path d="M8 94 Q64 72 118 90 T212 88 L212 108 L8 108 Z" fill="' + t.soft + '"/>';
    } else if (bg === "ocean") {
      backdrop = '<path d="M12 88 Q44 76 76 88 T140 88 T208 88" fill="none" stroke="' + t.stroke + '" stroke-width="3" stroke-linecap="round"/><circle cx="38" cy="36" r="5" fill="#FFFFFF" stroke="' + t.stroke + '"/><circle cx="184" cy="30" r="4" fill="#FFFFFF" stroke="' + t.stroke + '"/>';
    } else if (bg === "magic") {
      backdrop = '<text x="34" y="36" font-size="14" fill="#A78BFA">✦</text><text x="184" y="36" font-size="14" fill="#F59E0B">✦</text><text x="42" y="94" font-size="12" fill="#F472B6">✧</text>';
    } else if (bg === "school") {
      backdrop = '<line x1="16" y1="32" x2="204" y2="32" stroke="' + t.soft + '" stroke-width="1.5"/><line x1="16" y1="58" x2="204" y2="58" stroke="' + t.soft + '" stroke-width="1.5"/><line x1="16" y1="84" x2="204" y2="84" stroke="' + t.soft + '" stroke-width="1.5"/>';
    } else {
      backdrop = '<circle cx="36" cy="30" r="5" fill="' + t.soft + '"/><circle cx="186" cy="88" r="6" fill="' + t.soft + '"/>';
    }
    var subHtml = vis.sub
      ? '<circle cx="170" cy="34" r="17" fill="#FFFFFF" stroke="' + t.stroke + '" stroke-width="1.6"/>' +
        '<text x="170" y="42" font-size="20" text-anchor="middle">' + escapeHtml(vis.sub) + "</text>"
      : "";
    return svgFrame(
      bg,
      backdrop +
      '<circle cx="110" cy="58" r="39" fill="#FFFFFF" stroke="' + t.stroke + '" stroke-width="2.2"/>' +
      '<text x="110" y="74" font-size="46" text-anchor="middle">' + escapeHtml(vis.icon || "⭐") + "</text>" +
      subHtml
    );
  }

  function renderWordPictureSvg(item) {
    var vis = item && item.visual ? item.visual : { kind: "scene", icon: "⭐", bg: "warm" };
    if (vis.kind === "color") return renderColorSvg(vis.arg, vis.sub);
    if (vis.kind === "number") return renderNumberSvg(vis.arg);
    if (vis.kind === "shape") return renderShapeSvg(vis.arg);
    if (vis.kind === "space") return renderSpaceSvg(vis.arg);
    if (vis.kind === "time") return renderTimeSvg(vis.arg);
    return renderSceneSvg(vis);
  }

  function groupsForTier(tier) {
    var out = ["全部"];
    allVocab.forEach(function (w) {
      if (w.tier === tier && out.indexOf(w.category) === -1) out.push(w.category);
    });
    return out;
  }

  function currentWordSlice() {
    var q = (wordSearchQuery || "").trim().toLowerCase();
    if (q) {
      return allVocab.filter(function (w) {
        return (
          w.word.toLowerCase().indexOf(q) !== -1 ||
          w.meaning.toLowerCase().indexOf(q) !== -1 ||
          w.id.toLowerCase().indexOf(q) !== -1 ||
          w.category.toLowerCase().indexOf(q) !== -1
        );
      });
    }
    if (curQuarterVocabFilter) {
      return allVocab.filter(function (w) { return w.quarter === curQuarterVocabFilter; });
    }
    return allVocab.filter(function (w) {
      return w.tier === curTier && (curWordGroup === "全部" || w.category === curWordGroup);
    });
  }

  var wordProgressEl = document.getElementById("word-progress-bar");
  var chkQuizUnmastered = document.getElementById("chk-quiz-unmastered");

  function renderWordProgressBar() {
    if (!wordProgressEl) return;
    var cnt = profile.mastered_vocab_ids.length;
    var pct = Math.min(100, Math.round((cnt / Math.max(1, allVocab.length)) * 100));
    wordProgressEl.innerHTML =
      "<span>🌟 想想已点亮 <strong>" + cnt + " / " + allVocab.length + "</strong> 个核心英语词（" + pct + "%）</span>" +
      '<div class="mastery-track"><div class="mastery-fill" style="width:' + pct + '%"></div></div>' +
      '<span style="color:var(--muted);font-weight:600;">仅存本机，点词卡底部按钮随时打卡</span>';
  }

  function newWordQuiz() {
    var pool = currentWordSlice();
    if (chkQuizUnmastered && chkQuizUnmastered.checked) {
      var unm = pool.filter(function (w) { return profile.mastered_vocab_ids.indexOf(w.id) === -1; });
      if (unm.length >= 4) pool = unm;
    }
    if (pool.length < 4) pool = allVocab;
    if (!pool.length) return;
    quizSolved = false;
    var picked = shuffle(pool).slice(0, 4);
    quizTarget = picked[0];
    var opts = shuffle(picked);
    document.getElementById("wq-feedback").textContent = "";
    document.getElementById("wq-prompt").textContent =
      "听一听读的是哪张图画词卡？（当前范围：" + (curQuarterVocabFilter || (curTier + " · " + curWordGroup)) + "）";
    var optBox = document.getElementById("wq-options");
    optBox.innerHTML = "";
    opts.forEach(function (item) {
      var b = document.createElement("button");
      b.className = "math-opt wq-card-opt";
      b.style.fontSize = "1rem";
      b.innerHTML =
        '<div class="word-picture">' + renderWordPictureSvg(item) + "</div>" +
        "<strong>" + escapeHtml(item.word) + "</strong>" +
        '<span style="font-size:0.82rem;font-weight:600;color:var(--muted);">' + escapeHtml(item.meaning) + "</span>";
      b.addEventListener("click", function () {
        if (quizSolved) return;
        if (item.id === quizTarget.id) {
          quizSolved = true;
          b.classList.add("correct");
          if (profile.mastered_vocab_ids.indexOf(item.id) === -1) {
            profile.mastered_vocab_ids.push(item.id);
            saveProfile();
            renderWordProgressBar();
          }
          document.getElementById("wq-feedback").textContent =
            "🎉 想想耳朵真灵！就是 " + item.word + "（" + item.meaning + "），已自动点亮这颗词卡星！";
          playChime(784, 0.22);
        } else {
          b.classList.add("wrong");
          document.getElementById("wq-feedback").textContent = "💡 再点一下喇叭听一遍，看看小图画试试看！";
          playChime(330, 0.16);
        }
      });
      optBox.appendChild(b);
    });
    speakEnglish(quizTarget.word, vocabAudioUrl(quizTarget.id, true));
  }

  function renderWords() {
    renderWordProgressBar();
    var groups = groupsForTier(curTier);
    if (groups.indexOf(curWordGroup) === -1) curWordGroup = "全部";
    wordTiersEl.innerHTML = "";
    if (curQuarterVocabFilter) {
      var qChip = document.createElement("button");
      qChip.className = "chip active";
      qChip.textContent = "🗓️ 本季推荐词 " + curQuarterVocabFilter + "（点此看全部）";
      qChip.addEventListener("click", function () {
        curQuarterVocabFilter = "";
        renderWords();
      });
      wordTiersEl.appendChild(qChip);
    }
    vocabTiers.forEach(function (tier) {
      var b = document.createElement("button");
      b.className = "chip" + (!curQuarterVocabFilter && !wordSearchQuery && tier === curTier ? " active" : "");
      b.textContent = tier;
      b.addEventListener("click", function () {
        curQuarterVocabFilter = "";
        wordSearchQuery = "";
        if (wordSearchEl) wordSearchEl.value = "";
        curTier = tier;
        curWordGroup = "全部";
        renderWords();
        if (quizMode) newWordQuiz();
      });
      wordTiersEl.appendChild(b);
    });
    wordCatsEl.innerHTML = "";
    if (!curQuarterVocabFilter && !wordSearchQuery) {
      groups.forEach(function (g) {
        var b = document.createElement("button");
        b.className = "chip" + (g === curWordGroup ? " active" : "");
        b.textContent = g;
        b.addEventListener("click", function () {
          curWordGroup = g;
          renderWords();
          if (quizMode) newWordQuiz();
        });
        wordCatsEl.appendChild(b);
      });
    }
    wordGridEl.hidden = quizMode;
    quizBoxEl.hidden = !quizMode;
    if (quizMode) return;
    wordGridEl.innerHTML = "";
    var slice = currentWordSlice();
    if (!slice.length) {
      wordGridEl.innerHTML = '<div class="sketch-card" style="grid-column:1/-1;text-align:center;">没找到匹配的词卡，清空搜索框就能看到全部 600 张图画词卡啦！</div>';
      return;
    }
    slice.forEach(function (item) {
      var card = document.createElement("div");
      card.className = "word-card";
      card.tabIndex = 0;
      var isDone = profile.mastered_vocab_ids.indexOf(item.id) !== -1;
      card.innerHTML =
        '<div class="word-top"><span class="word-ph">' + escapeHtml(item.id) + " · " + escapeHtml(item.phonetic) +
        '</span><span class="speak-tag">🔊 朗读</span></div>' +
        '<div class="word-picture">' + renderWordPictureSvg(item) + "</div>" +
        '<div class="word-en">' + escapeHtml(item.word) + "</div>" +
        '<div class="word-zh">' + escapeHtml(item.meaning) + "</div>" +
        '<div class="word-sent">' + escapeHtml(item.sentence) + "</div>" +
        '<div class="word-act">👐 ' + escapeHtml(item.action) + "</div>" +
        '<button type="button" class="mastery-btn' + (isDone ? " done" : "") + '">' +
        (isDone ? "⭐ 想想会啦" : "☆ 点亮掌握") + "</button>";
      card.querySelector(".mastery-btn").addEventListener("click", function (ev) {
        ev.stopPropagation();
        var idx = profile.mastered_vocab_ids.indexOf(item.id);
        if (idx === -1) {
          profile.mastered_vocab_ids.push(item.id);
          playChime(880, 0.14);
        } else {
          profile.mastered_vocab_ids.splice(idx, 1);
        }
        saveProfile();
        renderWords();
      });
      function onPlay() {
        playChime(660, 0.12);
        var cleanSent = item.sentence.split("（")[0].split("(")[0];
        speakEnglish(item.word + ". " + cleanSent, vocabAudioUrl(item.id, false));
      }
      card.addEventListener("click", onPlay);
      card.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onPlay();
        }
      });
      wordGridEl.appendChild(card);
    });
  }

  if (chkQuizUnmastered) {
    chkQuizUnmastered.addEventListener("change", function () {
      if (quizMode) newWordQuiz();
    });
  }

  if (wordSearchEl) {
    wordSearchEl.addEventListener("input", function () {
      wordSearchQuery = wordSearchEl.value || "";
      renderWords();
    });
  }
  if (btnQuizToggle) {
    btnQuizToggle.addEventListener("click", function () {
      quizMode = !quizMode;
      btnQuizToggle.textContent = quizMode ? "🃏 返回 600 图画词卡" : "👂 听音找图小闯关";
      renderWords();
      if (quizMode) newWordQuiz();
    });
  }
  document.getElementById("btn-wq-replay").addEventListener("click", function () {
    if (quizTarget) speakEnglish(quizTarget.word, vocabAudioUrl(quizTarget.id, true));
  });
  document.getElementById("btn-wq-next").addEventListener("click", newWordQuiz);

  // ---------- 3. Singapore CPA Math Studio (11 Interactive Modes) ----------
  var mathMode = "count";
  var mathStreak = 0;
  var mathAnswer = 0;
  var mathSolved = false;
  var mathCurrentHint = "";
  var mathCurrentSpeech = "";
  var mathCurrentBond = null;
  var subitizeTimer = null;

  var mathQEl = document.getElementById("math-question");
  var mathVisEl = document.getElementById("math-visual");
  var mathOptEl = document.getElementById("math-options");
  var mathFbEl = document.getElementById("math-feedback");
  var mathStreakEl = document.getElementById("math-streak");
  var mathStageBadgeEl = document.getElementById("math-stage-badge");
  var mathHintBoxEl = document.getElementById("math-hint-box");
  var mathMomCueEl = document.getElementById("math-mom-cue");
  var mathChapterLinkEl = document.getElementById("math-chapter-link");
  var mathStarMeterEl = document.getElementById("math-star-meter");

  var MATH_META = {
    count:    { badge: "🟢 Concrete · 动手一一对应点数", href: "../25-math-counting-and-sorting/", linkLabel: "📖 读 STAR-25 点数与分类 →", cue: "💡 妈妈引导口诀：让想想用食指「点一个、唱一个数」，点完问「一共是几呀？」，帮她建立基数概念。" },
    subitize: { badge: "🟢 Concrete · 一眼识数（不逐个数）", href: "../30-math-cpa-bonds-within-10/", linkLabel: "📖 读 STAR-30 数感与数分合 →", cue: "💡 妈妈引导口诀：1–5 颗点子尽量「一眼看形状」直接报数，这是告别掰手指的真正起点。" },
    compare:  { badge: "🟡 Pictorial · 鳄鱼嘴巴比大小", href: "../25-math-counting-and-sorting/", linkLabel: "📖 读 STAR-25 数量比较 →", cue: "💡 妈妈引导口诀：告诉想想「小鳄鱼最爱吃多的一边」，开口永远冲着大数，一样多就画两条平平的等号桥！" },
    bonds:    { badge: "🟡 Pictorial · 新加坡数分合树", href: "../30-math-cpa-bonds-within-10/", linkLabel: "📖 读 STAR-30 45 组数分合 →", cue: "💡 妈妈引导口诀：新加坡数学灵魂！永远说「总数 7 可以分成 4 和几？」，家里用 7 颗蓝莓摆成两堆最直观。" },
    tenframe: { badge: "🟢+🟡 Concrete→Pictorial · 动手填十格阵", href: "../30-math-cpa-bonds-within-10/", linkLabel: "📖 读 STAR-30 十格阵凑十 →", cue: "💡 妈妈引导口诀：先让想想亲手把空格点满宝石，边点边数放进去了几颗，眼睛一下就记住「几和几凑成 10」！" },
    make20:   { badge: "🟡→🔵 Pictorial→Abstract · 20 凑十破十", href: "../31-math-cpa-within-20-arithmetic/", linkLabel: "📖 读 STAR-31 20 以内凑十破十 →", cue: "💡 妈妈引导口诀：加法「看大数、拆小数、凑满 10」；减法「个位不够减，先从左边 10 格里拿走，再把剩下的合起来」。" },
    pattern:  { badge: "🟡 Pictorial · 规律与代数萌芽", href: "../27-math-patterns-and-logic/", linkLabel: "📖 读 STAR-27 规律与逻辑 →", cue: "💡 妈妈引导口诀：带想想用节奏念出来（「雪花-星星、雪花-星星」），耳朵听出循环节比眼睛死盯更快！" },
    symmetry: { badge: "🟡 Pictorial · 空间几何与镜像对称", href: "../32-math-cpa-geometry-space/", linkLabel: "📖 读 STAR-32 空间几何与七巧板 →", cue: "💡 妈妈引导口诀：拿一张纸对折剪蝴蝶，告诉想想「沿着虚线对折能完全抱在一起，就是左右对称！」" },
    balance:  { badge: "🟡→🔵 Pictorial→Abstract · 天平等量代换", href: "../33-math-cpa-logic-bar-model/", linkLabel: "📖 读 STAR-33 等量代换与 Bar Model →", cue: "💡 妈妈引导口诀：先用手指盖住中间那个水果，说「每个菠萝都变成 3 颗草莓」，孩子秒懂代数替换！" },
    barmodel: { badge: "🟡→🔵 Pictorial→Abstract · 新加坡长条模型", href: "../33-math-cpa-logic-bar-model/", linkLabel: "📖 读 STAR-33 Bar Model 应用题 →", cue: "💡 妈妈引导口诀：永远不要死背「一共用加、比少用减」——看长条图哪段长、哪段短，算理一眼就透亮！" },
    shop:     { badge: "🟢→🔵 生活数学 · 货币与超市找零", href: "../35-math-money-time-and-measurement/", linkLabel: "📖 读 STAR-35 货币与时间 →", cue: "💡 妈妈引导口诀：周末真的给想想 10 元去买一根香蕉或酸奶，让她在真实生活里验算找回的硬币！" },
    clock:    { badge: "🟡 Pictorial · 十二生肖认时钟", href: "../35-math-money-time-and-measurement/", linkLabel: "📖 读 STAR-35 认识时钟 →", cue: "💡 妈妈引导口诀：短红针走得慢是「时针宝宝」，长蓝针指 12 是「整点」，指 6 刚好走半圈就是「半点（:30）」！" },
  };

  function updateStarMeter() {
    if (!mathStarMeterEl) return;
    var rem = mathStreak % 5;
    var s = "";
    for (var i = 0; i < 5; i++) s += i < rem ? "★" : "☆";
    mathStarMeterEl.textContent = s;
  }

  function drawClockSvg(hour, half) {
    var minAngle = half ? 180 : 0;
    var hrAngle = ((hour % 12) + (half ? 0.5 : 0)) * 30;
    var ticks = "";
    for (var n = 1; n <= 12; n++) {
      var rad = ((n * 30 - 90) * Math.PI) / 180;
      var x = 90 + Math.cos(rad) * 62;
      var y = 95 + Math.sin(rad) * 62;
      ticks += '<text x="' + x.toFixed(1) + '" y="' + y.toFixed(1) +
        '" text-anchor="middle" font-size="14" font-weight="800" fill="#2b2d42">' + n + "</text>";
    }
    var halfArc = half
      ? '<path d="M90 90 L90 18 A72 72 0 0 1 90 162 Z" fill="#DBEAFE" opacity="0.55"/>'
      : "";
    return (
      '<svg width="180" height="180" viewBox="0 0 180 180" aria-label="手绘时钟">' +
      '<circle cx="90" cy="90" r="80" fill="#fffdf5" stroke="#b45309" stroke-width="3.2" stroke-dasharray="7,3"/>' +
      halfArc +
      ticks +
      '<line x1="90" y1="90" x2="' + (90 + Math.sin((hrAngle * Math.PI) / 180) * 38).toFixed(1) +
      '" y2="' + (90 - Math.cos((hrAngle * Math.PI) / 180) * 38).toFixed(1) +
      '" stroke="#c85a32" stroke-width="6" stroke-linecap="round"/>' +
      '<line x1="90" y1="90" x2="' + (90 + Math.sin((minAngle * Math.PI) / 180) * 56).toFixed(1) +
      '" y2="' + (90 - Math.cos((minAngle * Math.PI) / 180) * 56).toFixed(1) +
      '" stroke="#2563eb" stroke-width="3.8" stroke-linecap="round"/>' +
      '<circle cx="90" cy="90" r="5.5" fill="#2b2d42"/>' +
      "</svg>"
    );
  }

  function drawDotsInCircle(cx, cy, count, color) {
    var layouts = {
      1: [[0, 0]],
      2: [[-10, 0], [10, 0]],
      3: [[0, -9], [-10, 8], [10, 8]],
      4: [[-10, -9], [10, -9], [-10, 9], [10, 9]],
      5: [[-12, -10], [12, -10], [0, 0], [-12, 10], [12, 10]],
      6: [[-13, -9], [0, -9], [13, -9], [-13, 9], [0, 9], [13, 9]],
      7: [[-14, -10], [0, -10], [14, -10], [-14, 2], [0, 2], [14, 2], [0, 14]],
      8: [[-15, -10], [-5, -10], [5, -10], [15, -10], [-15, 8], [-5, 8], [5, 8], [15, 8]],
      9: [[-13, -12], [0, -12], [13, -12], [-13, 0], [0, 0], [13, 0], [-13, 12], [0, 12], [13, 12]],
      10: [[-18, -9], [-9, -9], [0, -9], [9, -9], [18, -9], [-18, 9], [-9, 9], [0, 9], [9, 9], [18, 9]],
    };
    var pts = layouts[count] || [];
    return pts.map(function (p) {
      return '<circle cx="' + (cx + p[0]) + '" cy="' + (cy + p[1]) + '" r="4.2" fill="' + color + '"/>';
    }).join("");
  }

  function drawNumberBondSvg(whole, leftPart, revealRight) {
    return (
      '<div class="cpa-svg-wrap"><svg viewBox="0 0 360 195" xmlns="http://www.w3.org/2000/svg" aria-label="新加坡数分合树">' +
      '<line x1="158" y1="74" x2="108" y2="122" stroke="#B45309" stroke-width="4" stroke-linecap="round"/>' +
      '<line x1="202" y1="74" x2="252" y2="122" stroke="#B45309" stroke-width="4" stroke-linecap="round"/>' +
      '<circle cx="180" cy="52" r="42" fill="#FEF3C7" stroke="#D97706" stroke-width="3"/>' +
      '<text x="180" y="34" font-size="18" font-weight="900" fill="#B45309" text-anchor="middle">' + whole + "</text>" +
      drawDotsInCircle(180, 62, whole, "#C85A32") +
      '<circle cx="96" cy="144" r="38" fill="#DBEAFE" stroke="#2563EB" stroke-width="3"/>' +
      '<text x="96" y="128" font-size="18" font-weight="900" fill="#1D4ED8" text-anchor="middle">' + leftPart + "</text>" +
      drawDotsInCircle(96, 154, leftPart, "#2563EB") +
      '<circle cx="264" cy="144" r="38" fill="#FCE7F3" stroke="#C85A32" stroke-width="3" stroke-dasharray="6 4"/>' +
      (revealRight != null
        ? '<text x="264" y="128" font-size="18" font-weight="900" fill="#C85A32" text-anchor="middle">' + revealRight + "</text>" + drawDotsInCircle(264, 154, revealRight, "#C85A32")
        : '<text x="264" y="154" font-size="30" font-weight="900" fill="#C85A32" text-anchor="middle">?</text>') +
      "</svg></div>"
    );
  }

  function drawBalanceSvg(bp) {
    return (
      '<div class="cpa-svg-wrap"><svg viewBox="0 0 460 190" xmlns="http://www.w3.org/2000/svg" aria-label="手绘天平等量代换">' +
      // Left scale
      '<polygon points="110,126 94,162 126,162" fill="#D97706" stroke="#78350F" stroke-width="2.2"/>' +
      '<line x1="36" y1="126" x2="184" y2="126" stroke="#78350F" stroke-width="5" stroke-linecap="round"/>' +
      '<rect x="24" y="88" width="66" height="34" rx="10" fill="#FFFDF5" stroke="#D97706" stroke-width="2"/>' +
      '<text x="57" y="112" font-size="24" text-anchor="middle">' + bp.big + "</text>" +
      '<rect x="122" y="88" width="84" height="34" rx="10" fill="#FFFDF5" stroke="#D97706" stroke-width="2"/>' +
      '<text x="164" y="111" font-size="21" text-anchor="middle">' + bp.mid.repeat(bp.m) + "</text>" +
      '<text x="110" y="182" font-size="13" font-weight="800" fill="#78350F" text-anchor="middle">天平 ①：1 个 = ' + bp.m + " 个</text>" +
      // Right scale
      '<polygon points="350,126 334,162 366,162" fill="#2563EB" stroke="#1E3A8A" stroke-width="2.2"/>' +
      '<line x1="276" y1="126" x2="424" y2="126" stroke="#1E3A8A" stroke-width="5" stroke-linecap="round"/>' +
      '<rect x="260" y="88" width="64" height="34" rx="10" fill="#FFFDF5" stroke="#2563EB" stroke-width="2"/>' +
      '<text x="292" y="112" font-size="23" text-anchor="middle">' + bp.mid + "</text>" +
      '<rect x="348" y="88" width="98" height="34" rx="10" fill="#FFFDF5" stroke="#2563EB" stroke-width="2"/>' +
      '<text x="397" y="111" font-size="19" text-anchor="middle">' + bp.small.repeat(bp.s) + "</text>" +
      '<text x="350" y="182" font-size="13" font-weight="800" fill="#1E3A8A" text-anchor="middle">天平 ②：1 个 = ' + bp.s + " 个</text>" +
      // Top question banner
      '<rect x="116" y="14" width="228" height="44" rx="14" fill="#FCE7F3" stroke="#C85A32" stroke-width="2.2" stroke-dasharray="6 4"/>' +
      '<text x="230" y="43" font-size="17" font-weight="900" fill="#C85A32" text-anchor="middle">1 个 ' + bp.big + " ＝ ？个 " + bp.small + "</text>" +
      "</svg></div>"
    );
  }

  function drawBarModelSvg(spec) {
    if (spec.type === "partwhole") {
      var w1 = Math.round((spec.a / (spec.a + spec.b)) * 340);
      var w2 = 340 - w1;
      return (
        '<div class="cpa-svg-wrap"><svg viewBox="0 0 420 148" xmlns="http://www.w3.org/2000/svg" aria-label="新加坡长条模型">' +
        '<rect x="40" y="34" width="' + w1 + '" height="48" rx="8" fill="#FDE68A" stroke="#B45309" stroke-width="2.4"/>' +
        '<text x="' + (40 + w1 / 2) + '" y="64" font-size="16" font-weight="800" fill="#92400E" text-anchor="middle">' + escapeHtml(spec.labelA) + " (" + spec.a + ")</text>" +
        '<rect x="' + (40 + w1) + '" y="34" width="' + w2 + '" height="48" rx="8" fill="#BFDBFE" stroke="#1D4ED8" stroke-width="2.4"/>' +
        '<text x="' + (40 + w1 + w2 / 2) + '" y="64" font-size="16" font-weight="800" fill="#1E40AF" text-anchor="middle">' + escapeHtml(spec.labelB) + " (" + spec.b + ")</text>" +
        '<path d="M44 96 Q44 108 60 108 L195 108 Q210 108 210 120 Q210 108 225 108 L360 108 Q376 108 376 96" fill="none" stroke="#C85A32" stroke-width="2.6"/>' +
        '<text x="210" y="140" font-size="18" font-weight="900" fill="#C85A32" text-anchor="middle">一共 = ? ' + escapeHtml(spec.unit) + "</text>" +
        "</svg></div>"
      );
    }
    // Comparison bar model: top bar = big, bottom bar = small + dashed diff
    var bigW = 320;
    var smallW = Math.round((spec.small / spec.big) * bigW);
    var diffW = bigW - smallW;
    return (
      '<div class="cpa-svg-wrap"><svg viewBox="0 0 430 154" xmlns="http://www.w3.org/2000/svg" aria-label="新加坡比较长条模型">' +
      '<text x="14" y="48" font-size="14" font-weight="800" fill="#1E40AF">' + escapeHtml(spec.whoBig) + "</text>" +
      '<rect x="82" y="22" width="' + bigW + '" height="42" rx="8" fill="#BFDBFE" stroke="#1D4ED8" stroke-width="2.4"/>' +
      '<text x="' + (82 + bigW / 2) + '" y="49" font-size="17" font-weight="900" fill="#1E40AF" text-anchor="middle">' + spec.big + " " + escapeHtml(spec.unit) + "</text>" +
      '<text x="14" y="110" font-size="14" font-weight="800" fill="#C85A32">' + escapeHtml(spec.whoSmall) + "</text>" +
      '<rect x="82" y="84" width="' + smallW + '" height="42" rx="8" fill="#FDE68A" stroke="#C85A32" stroke-width="2.4"/>' +
      '<text x="' + (82 + smallW / 2) + '" y="111" font-size="17" font-weight="900" fill="#C85A32" text-anchor="middle">' + (spec.askDiff ? spec.small + " " + escapeHtml(spec.unit) : "?") + "</text>" +
      '<rect x="' + (82 + smallW) + '" y="84" width="' + diffW + '" height="42" rx="8" fill="#FCE7F3" stroke="#C85A32" stroke-width="2.2" stroke-dasharray="6 4"/>' +
      '<text x="' + (82 + smallW + diffW / 2) + '" y="111" font-size="15" font-weight="900" fill="#C85A32" text-anchor="middle">' + (spec.askDiff ? "多 ?" : "少 " + spec.diff) + "</text>" +
      "</svg></div>"
    );
  }

  function newMathProblem() {
    if (subitizeTimer) {
      clearTimeout(subitizeTimer);
      subitizeTimer = null;
    }
    mathSolved = false;
    mathFbEl.textContent = "";
    mathVisEl.innerHTML = "";
    mathOptEl.innerHTML = "";
    if (mathHintBoxEl) {
      mathHintBoxEl.hidden = true;
      mathHintBoxEl.innerHTML = "";
    }
    var meta = MATH_META[mathMode] || MATH_META.count;
    if (mathStageBadgeEl) mathStageBadgeEl.textContent = meta.badge;
    if (mathMomCueEl) mathMomCueEl.textContent = meta.cue;
    if (mathChapterLinkEl) {
      mathChapterLinkEl.href = meta.href;
      mathChapterLinkEl.textContent = meta.linkLabel;
    }
    updateStarMeter();

    var choices = [];
    var SCALE = [523, 587, 659, 698, 784, 880, 987, 1046, 1175];

    if (mathMode === "count") {
      var icons = ["🪷", "⭐", "🍑", "❄️", "🍓", "🎈", "🦋"];
      var icon = icons[randInt(0, icons.length - 1)];
      mathAnswer = randInt(3, 9);
      mathQEl.textContent = "帮小哪吒点一点，一共有几颗 " + icon + " ？（每点一颗都会唱歌并亮出序号哦！）";
      mathCurrentSpeech = "帮小哪吒点一点，数一数一共有几颗？";
      mathCurrentHint = "🎵 <strong>一一对应法：</strong>从左往右点一颗、唱一个数，最后亮出的数字就是总数 <strong>" + mathAnswer + "</strong>！";

      var wrapC = document.createElement("div");
      wrapC.className = "count-wrap";
      var rowC = document.createElement("div");
      rowC.className = "count-items-row";
      var liveBar = document.createElement("div");
      liveBar.className = "count-live-bar";
      liveBar.textContent = "👆 已点亮：0 颗";
      var litOrder = [];

      for (var i = 0; i < mathAnswer; i++) {
        (function () {
          var span = document.createElement("span");
          span.className = "count-item";
          span.textContent = icon;
          span.addEventListener("click", function () {
            var idxIn = litOrder.indexOf(span);
            if (idxIn === -1) {
              litOrder.push(span);
              span.classList.add("counted");
              playChime(SCALE[Math.min(litOrder.length - 1, SCALE.length - 1)], 0.14);
            } else {
              litOrder.splice(idxIn, 1);
              span.classList.remove("counted");
              playChime(392, 0.08);
            }
            litOrder.forEach(function (el, nIdx) {
              var oldB = el.querySelector(".count-num");
              if (!oldB) {
                oldB = document.createElement("span");
                oldB.className = "count-num";
                el.appendChild(oldB);
              }
              oldB.textContent = String(nIdx + 1);
            });
            Array.prototype.forEach.call(rowC.children, function (el) {
              if (litOrder.indexOf(el) === -1) {
                var ob = el.querySelector(".count-num");
                if (ob) ob.remove();
              }
            });
            liveBar.textContent = "👆 已点亮：" + litOrder.length + " 颗";
          });
          rowC.appendChild(span);
        })();
      }
      wrapC.appendChild(rowC);
      wrapC.appendChild(liveBar);
      mathVisEl.appendChild(wrapC);

      var set = [mathAnswer];
      while (set.length < 4) {
        var cand = randInt(1, 10);
        if (set.indexOf(cand) === -1) set.push(cand);
      }
      choices = shuffle(set).map(function (v) { return { label: String(v), val: v }; });

    } else if (mathMode === "subitize") {
      mathAnswer = randInt(2, 6);
      var subColors = ["#C85A32", "#2563EB", "#2E7D5B", "#D97706", "#7C3AED"];
      var dotCol = subColors[randInt(0, subColors.length - 1)];
      mathQEl.textContent = "👀 一眼识数魔法卡！仔细看 2 秒，不用手指逐个数，刚才一共亮了几颗点子？";
      mathCurrentSpeech = "一眼识数魔法卡！仔细看，刚才一共亮了几颗点子？";
      mathCurrentHint = "✨ <strong>一眼识数秘诀：</strong>把点子看成骰子上的形状（例如 5 = 四个角加中间一颗），一眼就能认出是 <strong>" + mathAnswer + "</strong>！";

      var cardS = document.createElement("div");
      cardS.className = "subitize-card";
      var svgDots = '<svg width="150" height="110" viewBox="0 0 150 110">' + drawDotsInCircle(75, 55, mathAnswer, dotCol).replace(/r="4\.2"/g, 'r="9"') + "</svg>";
      function flashSubitize() {
        if (subitizeTimer) clearTimeout(subitizeTimer);
        cardS.innerHTML = svgDots;
        subitizeTimer = setTimeout(function () {
          cardS.innerHTML = '<div style="font-size:2.3rem;">☁️</div><div style="font-size:0.86rem;font-weight:700;color:var(--muted);">小云朵盖住啦！刚才有几颗？</div>';
        }, 2200);
      }
      flashSubitize();
      var replayBtn = document.createElement("button");
      replayBtn.type = "button";
      replayBtn.className = "pill-btn";
      replayBtn.textContent = "👀 再闪 2 秒看一眼";
      replayBtn.addEventListener("click", flashSubitize);

      var subWrap = document.createElement("div");
      subWrap.className = "count-wrap";
      subWrap.appendChild(cardS);
      subWrap.appendChild(replayBtn);
      mathVisEl.appendChild(subWrap);

      var sset = [mathAnswer];
      while (sset.length < 4) {
        var sc2 = randInt(1, 7);
        if (sset.indexOf(sc2) === -1) sset.push(sc2);
      }
      choices = shuffle(sset).map(function (v) { return { label: String(v) + " 颗", val: v }; });

    } else if (mathMode === "compare") {
      var leftN = randInt(2, 8);
      var rightN = randInt(0, 4) === 0 ? leftN : randInt(2, 8);
      var fruitC = ["🍓", "🍎", "🍑", "⭐", "🍪"][randInt(0, 4)];
      mathAnswer = leftN > rightN ? ">" : leftN < rightN ? "<" : "=";
      mathQEl.textContent = "🐊 贪吃小鳄鱼来啦！左边有 " + leftN + " 个，右边有 " + rightN + " 个，鳄鱼嘴巴应该朝哪边张开？";
      mathCurrentSpeech = "贪吃小鳄鱼来啦！左边有" + leftN + "个，右边有" + rightN + "个，鳄鱼嘴巴朝哪边？";
      mathCurrentHint = "🐊 <strong>鳄鱼口诀：</strong>" +
        (mathAnswer === ">" ? "左边 " + leftN + " 比右边 " + rightN + " 多，鳄鱼张大嘴吃左边 → 选 <strong>＞</strong>！"
          : mathAnswer === "<" ? "右边 " + rightN + " 比左边 " + leftN + " 多，鳄鱼张大嘴吃右边 → 选 <strong>＜</strong>！"
          : "两边都是 " + leftN + " 个一样多，鳄鱼闭上嘴巴搭起等号桥 → 选 <strong>＝</strong>！");

      mathVisEl.innerHTML =
        '<div class="compare-stage">' +
        '<div class="compare-basket"><div class="compare-basket-title">左边果篮（' + leftN + ' 个）</div><div class="compare-dots">' + fruitC.repeat(leftN) + "</div></div>" +
        '<div class="compare-mid" id="compare-mid-sign">🐊?</div>' +
        '<div class="compare-basket"><div class="compare-basket-title">右边果篮（' + rightN + ' 个）</div><div class="compare-dots">' + fruitC.repeat(rightN) + "</div></div>" +
        "</div>";
      choices = [
        { label: "＞ 左边大", val: ">" },
        { label: "＝ 一样多", val: "=" },
        { label: "＜ 右边大", val: "<" },
      ];

    } else if (mathMode === "bonds") {
      var wholeB = randInt(5, 10);
      var leftB = randInt(1, wholeB - 1);
      mathAnswer = wholeB - leftB;
      mathCurrentBond = { whole: wholeB, left: leftB, right: mathAnswer };
      mathQEl.textContent = "🌳 新加坡数分合树！一共有 " + wholeB + " 颗小果子，左边篮子放了 " + leftB + " 颗，右边应该放几颗？";
      mathCurrentSpeech = "新加坡数分合树！一共有" + wholeB + "颗果子，左边放了" + leftB + "颗，右边放几颗？";
      mathCurrentHint = "🌳 <strong>数分合算理：</strong>总数 <strong>" + wholeB + "</strong> 分成 <strong>" + leftB + "</strong> 和 <strong>" + mathAnswer + "</strong>（" + leftB + " + " + mathAnswer + " = " + wholeB + "）。";
      mathVisEl.innerHTML = drawNumberBondSvg(wholeB, leftB, null);

      var bndSet = [mathAnswer];
      while (bndSet.length < 4) {
        var bndC = randInt(1, 9);
        if (bndSet.indexOf(bndC) === -1) bndSet.push(bndC);
      }
      choices = shuffle(bndSet).map(function (v) { return { label: String(v) + " 颗", val: v }; });

    } else if (mathMode === "tenframe") {
      var have = randInt(2, 9);
      mathAnswer = 10 - have;
      mathQEl.textContent = "💎 女娲姐姐的十格阵已有 " + have + " 颗宝石，先点空格把十格阵填满，看看还差几颗凑成 10？";
      mathCurrentSpeech = "女娲姐姐的十格阵已经有" + have + "颗宝石，先点空格填满，看看还差几颗凑成10？";
      mathCurrentHint = "💎 <strong>十格阵凑十：</strong>上面一行 5 格 + 下面一行 5 格 = 10 格。已有 <strong>" + have + "</strong> 颗，把空格点满正好放进 <strong>" + mathAnswer + "</strong> 颗！";

      var tfWrap = document.createElement("div");
      tfWrap.className = "count-wrap";
      var frame = document.createElement("div");
      frame.className = "ten-frame";
      var placedInfo = document.createElement("div");
      placedInfo.className = "count-live-bar";
      placedInfo.textContent = "👆 点虚线空格试着放宝石吧（已放入 0 颗）";
      var userPlaced = 0;

      for (var c = 0; c < 10; c++) {
        (function (isFixed) {
          var cell = document.createElement("div");
          if (isFixed) {
            cell.className = "ten-cell filled";
            cell.textContent = "💎";
          } else {
            cell.className = "ten-cell empty interactive";
            cell.title = "点一下放进一颗蓝宝石";
            cell.addEventListener("click", function () {
              if (cell.classList.contains("user-placed")) {
                cell.classList.remove("user-placed");
                cell.classList.add("empty");
                cell.textContent = "";
                userPlaced -= 1;
                playChime(392, 0.08);
              } else {
                cell.classList.remove("empty");
                cell.classList.add("user-placed");
                cell.textContent = "💠";
                userPlaced += 1;
                playChime(SCALE[Math.min(userPlaced - 1, SCALE.length - 1)], 0.14);
              }
              placedInfo.textContent = userPlaced === mathAnswer
                ? "✨ 哇！刚好放满 10 格啦！你一共放了 " + userPlaced + " 颗蓝宝石！"
                : "👆 已放入：" + userPlaced + " 颗蓝宝石";
            });
          }
          frame.appendChild(cell);
        })(c < have);
      }
      tfWrap.appendChild(frame);
      tfWrap.appendChild(placedInfo);
      mathVisEl.appendChild(tfWrap);

      var tset = [mathAnswer];
      while (tset.length < 4) {
        var tcand = randInt(1, 9);
        if (tset.indexOf(tcand) === -1) tset.push(tcand);
      }
      choices = shuffle(tset).map(function (v) { return { label: String(v) + " 颗", val: v }; });

    } else if (mathMode === "make20") {
      var isSub = randInt(0, 1) === 1;
      var wrap20 = document.createElement("div");
      wrap20.className = "count-wrap";
      var framesRow = document.createElement("div");
      framesRow.className = "dual-frames";

      if (!isSub) {
        var a20 = randInt(6, 9);
        var b20 = randInt(10 - a20 + 1, 9);
        var need = 10 - a20;
        var left = b20 - need;
        mathAnswer = a20 + b20;
        mathQEl.textContent = "🪄 凑十法加法：" + a20 + " + " + b20 + " = ?（从 " + b20 + " 里借 " + need + " 颗填满左边 10 格！）";
        mathCurrentSpeech = "凑十法加法，" + a20 + " 加 " + b20 + " 等于几？";
        mathCurrentHint = "🪄 <strong>凑十魔法：</strong>把 <strong>" + b20 + "</strong> 拆成 <strong>" + need + "</strong> 和 <strong>" + left + "</strong> → 先算 " + a20 + " + " + need + " = <strong>10</strong>，再算 10 + " + left + " = <strong>" + mathAnswer + "</strong>！";

        function makeAddGrid(nRed, nBlue) {
          var f = document.createElement("div");
          f.className = "ten-frame";
          for (var i2 = 0; i2 < 10; i2++) {
            var ce = document.createElement("div");
            if (i2 < nRed) { ce.className = "ten-cell filled"; ce.textContent = "🔴"; }
            else if (i2 < nRed + nBlue) {
              ce.className = "ten-cell user-placed";
              ce.textContent = "🔵";
            } else { ce.className = "ten-cell empty"; }
            f.appendChild(ce);
          }
          return f;
        }
        framesRow.appendChild(makeAddGrid(a20, need));
        framesRow.appendChild(makeAddGrid(0, left));
        wrap20.appendChild(framesRow);
        var pillA = document.createElement("div");
        pillA.className = "cpa-split-pill";
        pillA.textContent = a20 + " + " + b20 + "  ➜  (" + a20 + " + " + need + ") + " + left + " = 10 + " + left;
        wrap20.appendChild(pillA);
        mathVisEl.appendChild(wrap20);

        var mset = [mathAnswer];
        while (mset.length < 4) {
          var mc = randInt(11, 18);
          if (mset.indexOf(mc) === -1) mset.push(mc);
        }
        choices = shuffle(mset).map(function (v) { return { label: String(v), val: v }; });
      } else {
        var whole20 = randInt(11, 17);
        var ones20 = whole20 - 10;
        var take20 = randInt(ones20 + 1, 9);
        var rem10 = 10 - take20;
        mathAnswer = whole20 - take20;
        mathQEl.textContent = "🪄 破十法减法：" + whole20 + " − " + take20 + " = ?（右边不够拿，先从左边 10 格里拿走 " + take20 + " 颗！）";
        mathCurrentSpeech = "破十法减法，" + whole20 + " 减 " + take20 + " 等于几？";
        mathCurrentHint = "🪄 <strong>破十魔法：</strong>把 <strong>" + whole20 + "</strong> 看成 <strong>10</strong> 和 <strong>" + ones20 + "</strong> → 先算 10 − " + take20 + " = <strong>" + rem10 + "</strong>，再加上右边的 " + ones20 + " → " + rem10 + " + " + ones20 + " = <strong>" + mathAnswer + "</strong>！";

        var fLeft = document.createElement("div");
        fLeft.className = "ten-frame";
        for (var j2 = 0; j2 < 10; j2++) {
          var cl = document.createElement("div");
          if (j2 < rem10) {
            cl.className = "ten-cell filled";
            cl.textContent = "🔴";
          } else {
            cl.className = "ten-cell empty";
            cl.style.opacity = "0.45";
            cl.textContent = "✖";
          }
          fLeft.appendChild(cl);
        }
        var fRight = document.createElement("div");
        fRight.className = "ten-frame";
        for (var j3 = 0; j3 < 10; j3++) {
          var cr = document.createElement("div");
          if (j3 < ones20) {
            cr.className = "ten-cell user-placed";
            cr.textContent = "🔵";
          } else {
            cr.className = "ten-cell empty";
          }
          fRight.appendChild(cr);
        }
        framesRow.appendChild(fLeft);
        framesRow.appendChild(fRight);
        wrap20.appendChild(framesRow);
        var pillS = document.createElement("div");
        pillS.className = "cpa-split-pill";
        pillS.textContent = whole20 + " − " + take20 + "  ➜  (10 − " + take20 + ") + " + ones20 + " = " + rem10 + " + " + ones20;
        wrap20.appendChild(pillS);
        mathVisEl.appendChild(wrap20);

        var sset2 = [mathAnswer];
        while (sset2.length < 4) {
          var sc3 = randInt(2, 11);
          if (sset2.indexOf(sc3) === -1) sset2.push(sc3);
        }
        choices = shuffle(sset2).map(function (v) { return { label: String(v), val: v }; });
      }

    } else if (mathMode === "balance") {
      var bPool = [
        { big: "🍉", mid: "🍍", small: "🍎", m: 2, s: 2 },
        { big: "🍉", mid: "🍍", small: "🍓", m: 2, s: 3 },
        { big: "🎃", mid: "🍑", small: "🍒", m: 3, s: 2 },
        { big: "🎂", mid: "🧁", small: "🍪", m: 2, s: 4 },
        { big: "🧺", mid: "🍊", small: "🍇", m: 3, s: 3 },
      ];
      var bp = bPool[randInt(0, bPool.length - 1)];
      mathAnswer = bp.m * bp.s;
      mathQEl.textContent = "⚖️ 天平等量代换小侦探！1 个 " + bp.big + " 可以换几个 " + bp.small + " ？";
      mathCurrentSpeech = "天平等量代换！1 个大果子可以换几个小果子？";
      mathCurrentHint = "⚖️ <strong>等量替换步骤：</strong>1 个 " + bp.big + " = " + bp.m + " 个 " + bp.mid + "，每个 " + bp.mid + " 又等于 " + bp.s + " 个 " + bp.small + " → 一共 <strong>" + bp.m + " 组 × " + bp.s + " 个 = " + mathAnswer + " 个</strong>！";
      mathVisEl.innerHTML = drawBalanceSvg(bp);

      var bset = [mathAnswer];
      while (bset.length < 4) {
        var bc = randInt(3, 12);
        if (bset.indexOf(bc) === -1) bset.push(bc);
      }
      choices = shuffle(bset).map(function (v) { return { label: String(v) + " 个", val: v }; });

    } else if (mathMode === "barmodel") {
      var bmKind = randInt(0, 2);
      var bmSpec;
      if (bmKind === 0) {
        var ba = randInt(3, 8);
        var bb = randInt(2, 7);
        mathAnswer = ba + bb;
        bmSpec = { type: "partwhole", a: ba, b: bb, labelA: "想想", labelB: "妈妈给", unit: "颗蓝莓" };
        mathQEl.textContent = "📊 Bar Model 长条图应用题：想想有 " + ba + " 颗蓝莓，妈妈又给了 " + bb + " 颗，现在一共有几颗？";
        mathCurrentSpeech = "想想有" + ba + "颗蓝莓，妈妈又给了" + bb + "颗，现在一共有几颗？";
        mathCurrentHint = "📊 <strong>长条模型一眼懂：</strong>把两段短条接成一条总长条 → " + ba + " + " + bb + " = <strong>" + mathAnswer + " 颗</strong>！";
      } else if (bmKind === 1) {
        var bBig = randInt(8, 14);
        var bDiff = randInt(2, 5);
        mathAnswer = bBig - bDiff;
        bmSpec = { type: "compare", whoBig: "小哪吒", whoSmall: "想想", big: bBig, small: mathAnswer, diff: bDiff, askDiff: false, unit: "个桃" };
        mathQEl.textContent = "📊 Bar Model 比较题：小哪吒摘了 " + bBig + " 个桃子，想想比他少 " + bDiff + " 个，想想摘了几个？";
        mathCurrentSpeech = "小哪吒摘了" + bBig + "个桃子，想想比他少" + bDiff + "个，想想摘了几个？";
        mathCurrentHint = "📊 <strong>长条模型一眼懂：</strong>想想的黄色短条比小哪吒短了 " + bDiff + " → " + bBig + " − " + bDiff + " = <strong>" + mathAnswer + " 个</strong>！";
      } else {
        var bSmall2 = randInt(4, 8);
        var bDiff2 = randInt(2, 6);
        var bBig2 = bSmall2 + bDiff2;
        mathAnswer = bDiff2;
        bmSpec = { type: "compare", whoBig: "艾莎", whoSmall: "想想", big: bBig2, small: bSmall2, diff: bDiff2, askDiff: true, unit: "朵雪花" };
        mathQEl.textContent = "📊 Bar Model 比较题：艾莎画了 " + bBig2 + " 朵雪花，想想画了 " + bSmall2 + " 朵，艾莎比想想多画了几朵？";
        mathCurrentSpeech = "艾莎画了" + bBig2 + "朵雪花，想想画了" + bSmall2 + "朵，艾莎比想想多画了几朵？";
        mathCurrentHint = "📊 <strong>长条模型一眼懂：</strong>看虚线多出来的那一截 → " + bBig2 + " − " + bSmall2 + " = <strong>" + mathAnswer + " 朵</strong>！";
      }
      mathVisEl.innerHTML = drawBarModelSvg(bmSpec);
      var bmSet = [mathAnswer];
      while (bmSet.length < 4) {
        var bmc = Math.max(1, mathAnswer + randInt(-3, 4));
        if (bmSet.indexOf(bmc) === -1) bmSet.push(bmc);
      }
      choices = shuffle(bmSet).map(function (v) { return { label: String(v), val: v }; });

    } else if (mathMode === "shop") {
      var goods = [
        { icon: "🍎", name: "红苹果", price: 3 },
        { icon: "🍌", name: "甜香蕉", price: 2 },
        { icon: "🧁", name: "纸杯蛋糕", price: 4 },
        { icon: "🍓", name: "草莓盒", price: 5 },
        { icon: "🥛", name: "鲜牛奶", price: 4 },
        { icon: "🎈", name: "魔法气球", price: 3 },
        { icon: "🍪", name: "小曲奇", price: 2 },
      ];
      var pickedG = shuffle(goods).slice(0, 2);
      var totalCost = pickedG[0].price + pickedG[1].price;
      var askChange = randInt(0, 1) === 1 && totalCost < 10;
      if (askChange) {
        mathAnswer = 10 - totalCost;
        mathQEl.textContent = "🛒 想想逛超市！买了 " + pickedG[0].name + "（" + pickedG[0].price + "元）和 " + pickedG[1].name + "（" + pickedG[1].price + "元），付给老板 10 元，要找回几元？";
        mathCurrentSpeech = "想想买两样东西一共花了" + totalCost + "元，付了10元，应该找回几元？";
        mathCurrentHint = "🛒 <strong>两步算理：</strong>先算一共花掉 " + pickedG[0].price + " + " + pickedG[1].price + " = <strong>" + totalCost + " 元</strong>；再用十格阵凑十想：10 − " + totalCost + " = <strong>" + mathAnswer + " 元</strong>！";
      } else {
        mathAnswer = totalCost;
        mathQEl.textContent = "🛒 想想逛超市！想买 " + pickedG[0].name + "（" + pickedG[0].price + "元）和 " + pickedG[1].name + "（" + pickedG[1].price + "元），一共要付几元？";
        mathCurrentSpeech = "想想买" + pickedG[0].name + "和" + pickedG[1].name + "，一共要付几元？";
        mathCurrentHint = "🛒 <strong>买单算理：</strong>把两张价格牌合起来 → " + pickedG[0].price + " 元 + " + pickedG[1].price + " 元 = <strong>" + mathAnswer + " 元</strong>！";
      }
      mathVisEl.innerHTML =
        '<div class="shop-stage">' +
        '<div class="shop-item-card"><div class="shop-item-icon">' + pickedG[0].icon + '</div><div class="shop-item-name">' + pickedG[0].name + '</div><div class="shop-price-tag">🪙 ' + pickedG[0].price + " 元</div></div>" +
        '<div class="shop-item-card"><div class="shop-item-icon">' + pickedG[1].icon + '</div><div class="shop-item-name">' + pickedG[1].name + '</div><div class="shop-price-tag">🪙 ' + pickedG[1].price + " 元</div></div>" +
        (askChange ? '<div class="shop-wallet">💵 想想递给老板一张 10 元纸币 → 请算算要找回几元？</div>' : '<div class="shop-wallet">🛍️ 请帮想想算算这两样一共需要几元？</div>') +
        "</div>";
      var shSet = [mathAnswer];
      while (shSet.length < 4) {
        var shc = randInt(1, 10);
        if (shSet.indexOf(shc) === -1) shSet.push(shc);
      }
      choices = shuffle(shSet).map(function (v) { return { label: String(v) + " 元", val: v }; });

    } else if (mathMode === "symmetry") {
      var symPool = [
        { name: "小蝴蝶", leftShape: '<ellipse cx="76" cy="54" rx="30" ry="20" fill="#FBCFE8" stroke="#BE185D" stroke-width="2.4"/><ellipse cx="82" cy="88" rx="22" ry="16" fill="#FDE68A" stroke="#D97706" stroke-width="2.4"/>',
          rightOk: '<ellipse cx="144" cy="54" rx="30" ry="20" fill="#FBCFE8" stroke="#BE185D" stroke-width="2.4"/><ellipse cx="138" cy="88" rx="22" ry="16" fill="#FDE68A" stroke="#D97706" stroke-width="2.4"/>',
          ans: "粉翅膀 + 黄下翼", wrongs: ["绿三角 + 蓝方块", "大星星 + 小圆点", "单颗红色大苹果"] },
        { name: "雪花城堡", leftShape: '<rect x="52" y="48" width="54" height="58" rx="4" fill="#BFDBFE" stroke="#1D4ED8" stroke-width="2.4"/><polygon points="52,48 79,18 106,48" fill="#F9A8D4" stroke="#BE185D" stroke-width="2.4"/>',
          rightOk: '<rect x="114" y="48" width="54" height="58" rx="4" fill="#BFDBFE" stroke="#1D4ED8" stroke-width="2.4"/><polygon points="114,48 141,18 168,48" fill="#F9A8D4" stroke="#BE185D" stroke-width="2.4"/>',
          ans: "蓝城墙 + 粉尖顶", wrongs: ["黄圆圈 + 绿树叶", "红菱形 + 紫波浪", "空空的一片云朵"] },
        { name: "爱心松树", leftShape: '<polygon points="108,20 56,64 108,64" fill="#86EFAC" stroke="#15803D" stroke-width="2.4"/><polygon points="108,54 46,102 108,102" fill="#4ADE80" stroke="#15803D" stroke-width="2.4"/>',
          rightOk: '<polygon points="112,20 164,64 112,64" fill="#86EFAC" stroke="#15803D" stroke-width="2.4"/><polygon points="112,54 174,102 112,102" fill="#4ADE80" stroke="#15803D" stroke-width="2.4"/>',
          ans: "两层绿色三角树冠", wrongs: ["两个橙色大太阳", "一条紫色小鱼尾", "三颗黄色正方形"] },
      ];
      var sp = symPool[randInt(0, symPool.length - 1)];
      mathAnswer = sp.ans;
      mathQEl.textContent = "🦋 镜像对称寻宝！沿着中间虚线对折，帮「" + sp.name + "」选出右边完全对称的另一半！";
      mathCurrentSpeech = "镜像对称寻宝！沿着中间虚线对折，帮" + sp.name + "找出右边完全对称的另一半！";
      mathCurrentHint = "🦋 <strong>对称秘诀：</strong>照镜子时左边是什么颜色和形状，右边就该一模一样反着排 → 选 <strong>" + sp.ans + "</strong>！";
      mathVisEl.innerHTML =
        '<div class="cpa-svg-wrap"><svg viewBox="0 0 220 124" xmlns="http://www.w3.org/2000/svg">' +
        '<rect x="6" y="6" width="208" height="112" rx="14" fill="#FCFBF7" stroke="#D5C7AE" stroke-width="2"/>' +
        sp.leftShape +
        '<line x1="110" y1="12" x2="110" y2="112" stroke="#C85A32" stroke-width="2.6" stroke-dasharray="6 4"/>' +
        '<rect x="122" y="24" width="76" height="76" rx="12" fill="#FFF7EC" stroke="#C85A32" stroke-width="2" stroke-dasharray="5 4"/>' +
        '<text x="160" y="72" font-size="30" font-weight="900" fill="#C85A32" text-anchor="middle">?</text>' +
        "</svg></div>";
      choices = shuffle([sp.ans].concat(sp.wrongs)).map(function (v) { return { label: v, val: v }; });

    } else if (mathMode === "pattern") {
      var sets = [
        ["❄️", "⭐", "🪷", "🍑"],
        ["🐰", "🐻", "🐵", "🐉"],
        ["🍎", "🍓", "🍌", "🍇"],
      ];
      var iconsP = sets[randInt(0, sets.length - 1)];
      var pType = randInt(0, 4);
      var row = document.createElement("div");
      row.className = "pattern-row";
      if (pType === 4) {
        // Growing number pattern: 1, 2, 3, 4, ? or 2, 4, 6, 8, ?
        var step = randInt(0, 1) === 0 ? 1 : 2;
        var start = step === 1 ? randInt(1, 4) : 2;
        var seqN = [start, start + step, start + step * 2, start + step * 3, start + step * 4];
        mathAnswer = seqN[4];
        mathQEl.textContent = "🐒 大圣的递增规律暗号！看看数字每次变大几，问号应该是多少？";
        mathCurrentSpeech = "大圣的递增规律暗号！看看数字每次变大几，问号应该是多少？";
        mathCurrentHint = "🐒 <strong>递增规律：</strong>每个数都比前一个数多 <strong>+" + step + "</strong>，所以 " + seqN[3] + " + " + step + " = <strong>" + mathAnswer + "</strong>！";
        for (var k2 = 0; k2 < 5; k2++) {
          var boxN = document.createElement("div");
          boxN.className = "pattern-cell" + (k2 === 4 ? " blank" : "");
          boxN.textContent = k2 === 4 ? "?" : String(seqN[k2]);
          row.appendChild(boxN);
        }
        mathVisEl.appendChild(row);
        var pnSet = [mathAnswer];
        while (pnSet.length < 4) {
          var pnc = Math.max(1, mathAnswer + randInt(-3, 4));
          if (pnSet.indexOf(pnc) === -1) pnSet.push(pnc);
        }
        choices = shuffle(pnSet).map(function (v) { return { label: String(v), val: v }; });
      } else {
        var kinds = [
          { seq: [iconsP[0], iconsP[1], iconsP[0], iconsP[1], iconsP[0], iconsP[1]], tag: "AB-AB-AB（2 个一组轮流）" },
          { seq: [iconsP[0], iconsP[0], iconsP[1], iconsP[0], iconsP[0], iconsP[1]], tag: "AAB-AAB（两个一样再换一个）" },
          { seq: [iconsP[0], iconsP[1], iconsP[1], iconsP[0], iconsP[1], iconsP[1]], tag: "ABB-ABB（一个配两个）" },
          { seq: [iconsP[0], iconsP[1], iconsP[2], iconsP[0], iconsP[1], iconsP[2]], tag: "ABC-ABC（3 个一组排排坐）" },
        ];
        var chosenK = kinds[pType];
        mathAnswer = chosenK.seq[5];
        mathQEl.textContent = "🐒 大圣的七十二变规律暗号！跟着节奏念一遍，问号应该放谁呀？";
        mathCurrentSpeech = "大圣的七十二变规律暗号！看看前五个，最后一个问号放谁呀？";
        mathCurrentHint = "🐒 <strong>循环节秘密：</strong>这是 <strong>" + chosenK.tag + "</strong>，所以最后一个放 <strong>" + mathAnswer + "</strong>！";
        for (var k = 0; k < 6; k++) {
          var box = document.createElement("div");
          box.className = "pattern-cell" + (k === 5 ? " blank" : "");
          box.textContent = k === 5 ? "?" : chosenK.seq[k];
          row.appendChild(box);
        }
        mathVisEl.appendChild(row);
        choices = shuffle(iconsP).map(function (v) { return { label: v, val: v }; });
      }

    } else {
      var hr = randInt(1, 12);
      var half = randInt(0, 1) === 1;
      mathAnswer = hr + (half ? ":30" : ":00");
      var routineCue = hr === 8 ? "（可能是吃早饭或听睡前故事的时间哦！）"
        : hr === 12 ? "（中午吃香喷喷午饭的时间！）"
        : hr === 4 ? "（下午去公园玩滑梯的时间！）"
        : "（短红针是时针，长蓝针指 12 是整点、指 6 是半点！）";
      mathQEl.textContent = "🕐 十二生肖大时钟现在是几点啦？" + routineCue;
      mathCurrentSpeech = "十二生肖大时钟现在是几点啦？红针短是时针，蓝针长是分针！";
      mathCurrentHint = "🕐 <strong>认时钟口诀：</strong>短红针" + (half ? "刚走过 <strong>" + hr + "</strong> 一半，长蓝针指向 6（蓝色半圈）→ 就是 <strong>" + mathAnswer + "（" + hr + "点半）</strong>！" : "稳稳指向 <strong>" + hr + "</strong>，长蓝针指正上方 12 → 就是 <strong>" + mathAnswer + "（" + hr + "点整）</strong>！");
      mathVisEl.innerHTML = drawClockSvg(hr, half);
      var cset = [mathAnswer];
      while (cset.length < 4) {
        var ch = randInt(1, 12) + (randInt(0, 1) ? ":30" : ":00");
        if (cset.indexOf(ch) === -1) cset.push(ch);
      }
      choices = shuffle(cset).map(function (v) { return { label: v, val: v }; });
    }

    choices.forEach(function (ch) {
      var btn = document.createElement("button");
      btn.className = "math-opt";
      btn.textContent = ch.label;
      btn.addEventListener("click", function () {
        if (mathSolved) return;
        if (ch.val === mathAnswer) {
          mathSolved = true;
          btn.classList.add("correct");
          if (mathMode === "compare") {
            var midS = document.getElementById("compare-mid-sign");
            if (midS) midS.textContent = mathAnswer;
          } else if (mathMode === "bonds" && mathCurrentBond) {
            mathVisEl.innerHTML = drawNumberBondSvg(mathCurrentBond.whole, mathCurrentBond.left, mathCurrentBond.right);
          }
          mathStreak += 1;
          mathStreakEl.textContent = String(mathStreak);
          updateStarMeter();
          if (mathStreak % 5 === 0) {
            profile.stars.math = (profile.stars.math || 0) + 1;
            saveProfile();
            renderStars();
            showToast("⭐ 太厉害啦！连破 5 道数学关，已自动存入 1 颗星星到数学星星罐！");
          }
          mathFbEl.textContent = "🎉 太棒啦想想！答对咯，小哪吒送你一颗闪亮法宝！";
          playChime(784, 0.22);
          setTimeout(function () { playChime(1046, 0.28); }, 140);
        } else {
          btn.classList.add("wrong");
          mathFbEl.textContent = "💡 没关系，点一下右上角「💡 看 CPA 图解」再一起看看！";
          playChime(330, 0.18);
        }
      });
      mathOptEl.appendChild(btn);
    });
  }

  var btnMathSpeak = document.getElementById("btn-math-speak");
  if (btnMathSpeak) {
    btnMathSpeak.addEventListener("click", function () {
      speakChinese(mathCurrentSpeech || mathQEl.textContent, 0.88);
    });
  }
  var btnMathHint = document.getElementById("btn-math-hint");
  if (btnMathHint && mathHintBoxEl) {
    btnMathHint.addEventListener("click", function () {
      mathHintBoxEl.innerHTML = mathCurrentHint;
      mathHintBoxEl.hidden = !mathHintBoxEl.hidden;
      playChime(659, 0.12);
    });
  }

  document.querySelectorAll("#math-modes .chip").forEach(function (ch) {
    ch.addEventListener("click", function () {
      mathMode = ch.dataset.mode;
      document.querySelectorAll("#math-modes .chip").forEach(function (x) {
        x.classList.toggle("active", x === ch);
      });
      newMathProblem();
    });
  });
  document.getElementById("btn-math-next").addEventListener("click", newMathProblem);

  // ---------- 3B. CPA Free Hands-On Sandbox (Dual Ten-Frame + Slidable Clock) ----------
  var btnSandboxToggle = document.getElementById("btn-math-sandbox-toggle");
  var sandboxBox = document.getElementById("math-sandbox-box");
  var sbFramesEl = document.getElementById("sb-dual-frames");
  var sbEqEl = document.getElementById("sb-equation");
  var sbClockEl = document.getElementById("sb-clock-svg");
  var sbClockReadoutEl = document.getElementById("sb-clock-readout");
  var sbHrRange = document.getElementById("sb-hour-range");
  var sbMinRange = document.getElementById("sb-min-range");
  var sbCells = new Array(20).fill(0); // 0=empty, 1=red, 2=blue

  function renderSandboxFrames() {
    if (!sbFramesEl || !sbEqEl) return;
    sbFramesEl.innerHTML = "";
    var reds = 0;
    var blues = 0;
    for (var f = 0; f < 2; f++) {
      var grid = document.createElement("div");
      grid.className = "ten-frame";
      for (var k = 0; k < 10; k++) {
        (function (idx) {
          var v = sbCells[idx];
          if (v === 1) reds += 1;
          else if (v === 2) blues += 1;
          var cell = document.createElement("div");
          cell.className = "ten-cell interactive " + (v === 1 ? "filled" : v === 2 ? "user-placed" : "empty");
          cell.textContent = v === 1 ? "🔴" : v === 2 ? "🔵" : "";
          cell.addEventListener("click", function () {
            sbCells[idx] = (sbCells[idx] + 1) % 3;
            playChime(sbCells[idx] === 1 ? 587 : sbCells[idx] === 2 ? 784 : 392, 0.1);
            renderSandboxFrames();
          });
          grid.appendChild(cell);
        })(f * 10 + k);
      }
      sbFramesEl.appendChild(grid);
    }
    sbEqEl.textContent = "🔴 " + reds + " + 🔵 " + blues + " = " + (reds + blues);
  }

  function renderSandboxClock() {
    if (!sbClockEl || !sbHrRange || !sbMinRange) return;
    var hr = parseInt(sbHrRange.value, 10) || 8;
    var mn = parseInt(sbMinRange.value, 10) || 0;
    var minAngle = mn * 6;
    var hrAngle = ((hr % 12) + mn / 60) * 30;
    var ticks = "";
    for (var n = 1; n <= 12; n++) {
      var rad = ((n * 30 - 90) * Math.PI) / 180;
      var x = 90 + Math.cos(rad) * 62;
      var y = 95 + Math.sin(rad) * 62;
      ticks += '<text x="' + x.toFixed(1) + '" y="' + y.toFixed(1) + '" text-anchor="middle" font-size="14" font-weight="800" fill="#2b2d42">' + n + "</text>";
    }
    sbClockEl.innerHTML =
      '<svg width="170" height="170" viewBox="0 0 180 180" aria-label="互动拨针大时钟">' +
      '<circle cx="90" cy="90" r="80" fill="#fffdf5" stroke="#b45309" stroke-width="3.2" stroke-dasharray="7,3"/>' +
      ticks +
      '<line x1="90" y1="90" x2="' + (90 + Math.sin((hrAngle * Math.PI) / 180) * 38).toFixed(1) +
      '" y2="' + (90 - Math.cos((hrAngle * Math.PI) / 180) * 38).toFixed(1) +
      '" stroke="#c85a32" stroke-width="6" stroke-linecap="round"/>' +
      '<line x1="90" y1="90" x2="' + (90 + Math.sin((minAngle * Math.PI) / 180) * 56).toFixed(1) +
      '" y2="' + (90 - Math.cos((minAngle * Math.PI) / 180) * 56).toFixed(1) +
      '" stroke="#2563eb" stroke-width="3.8" stroke-linecap="round"/>' +
      '<circle cx="90" cy="90" r="5.5" fill="#2b2d42"/>' +
      "</svg>";
    var mStr = String(mn).padStart(2, "0");
    var zhNote = mn === 0 ? hr + " 点整" : mn === 30 ? hr + " 点半" : hr + " 点 " + mn + " 分";
    if (sbClockReadoutEl) sbClockReadoutEl.textContent = "当前时间：" + hr + ":" + mStr + "（" + zhNote + "）";
  }

  if (btnSandboxToggle && sandboxBox) {
    btnSandboxToggle.addEventListener("click", function () {
      sandboxBox.hidden = !sandboxBox.hidden;
      btnSandboxToggle.textContent = sandboxBox.hidden ? "🎨 自由动手沙盒（零做题）" : "✕ 收起自由动手沙盒";
      if (!sandboxBox.hidden) {
        renderSandboxFrames();
        renderSandboxClock();
        playChime(659, 0.14);
      }
    });
  }
  var btnSbClear = document.getElementById("btn-sb-clear");
  if (btnSbClear) {
    btnSbClear.addEventListener("click", function () {
      sbCells = new Array(20).fill(0);
      renderSandboxFrames();
    });
  }
  var btnSbDemo = document.getElementById("btn-sb-demo10");
  if (btnSbDemo) {
    btnSbDemo.addEventListener("click", function () {
      sbCells = new Array(20).fill(0);
      for (var d1 = 0; d1 < 8; d1++) sbCells[d1] = 1;
      for (var d2 = 8; d2 < 13; d2++) sbCells[d2] = 2;
      renderSandboxFrames();
      playChime(784, 0.18);
      showToast("✨ 看！8 颗红豆 + 借 2 颗蓝豆凑满左边 10，右边剩 3 颗 → 13！");
    });
  }
  if (sbHrRange) sbHrRange.addEventListener("input", renderSandboxClock);
  if (sbMinRange) sbMinRange.addEventListener("input", renderSandboxClock);
  var btnSbClockSpeak = document.getElementById("btn-sb-clock-speak");
  if (btnSbClockSpeak && sbClockReadoutEl) {
    btnSbClockSpeak.addEventListener("click", function () {
      speakChinese(sbClockReadoutEl.textContent, 0.88);
    });
  }

  // ---------- 4. Emotion Safe Island ----------
  var EMOTIONS = [
    {
      key: "angry", label: "🔥 生气小火龙", color: "var(--accent)",
      what: "想想此刻大脑「小盖子」掀开了，不是故意发脾气，而是心里觉得「愿望没被满足，或者事情失控了」。",
      momSay: [
        "「妈妈看见你现在气得像喷火小龙一样，没关系，生气是可以的，但我们不打人也不摔东西。」",
        "「我们先来把小火苗吹成彩虹泡泡，等肚子凉下来再一起想办法好不好？」"
      ],
      action: "手心相对用力推 5 秒，或者抱紧大抱枕使劲捏三下，把力气安全放出来。",
      link: "../07-psy-emotion-regulation/"
    },
    {
      key: "scared", label: "☁️ 害怕小乌云", color: "var(--purple)",
      what: "3–6 岁想象力大爆发，怕黑、怕打雷、怕和妈妈分开，都是大脑在努力保护自己，千万别说「这有什么好怕的」。",
      momSay: [
        "「妈妈知道你现在心里有点怕怕的，妈妈就在你身边，抓紧我的手，你很安全。」",
        "「我们拿小手电照一照，看看那个黑影子原来是小熊的帽子呢！」"
      ],
      action: "做「蝴蝶拍」：两手交叉放肩膀上，像小蝴蝶翅膀一样左右轻轻拍 10 下。",
      link: "../06-psy-secure-attachment/"
    },
    {
      key: "sad", label: "🌧️ 伤心小雨滴", color: "var(--blue)",
      what: "玩具坏了、好朋友没和自己玩、或者摔疼了，哭出来就是大脑在自我修复，不需要急着说「不许哭」。",
      momSay: [
        "「我知道你心里难过极了，想哭就靠在妈妈肩膀上哭一会儿，妈妈陪你。」",
        "「等你眼泪掉完，我们再一起看看怎么帮小熊修好翅膀。」"
      ],
      action: "一个持续 20 秒的暖暖大拥抱，轻轻拍背，先接住情绪再谈解决。",
      link: "../07-psy-emotion-regulation/"
    },
    {
      key: "shy", label: "🦌 害羞小鹿", color: "var(--amber)",
      what: "慢热、不敢打招呼是很多小女孩珍贵的谨慎气质，不是没礼貌；越被大人催着叫人，心里越紧张。",
      momSay: [
        "「没关系，小鹿刚到新森林都要先观察一下，你想躲在妈妈腿后面也没事。」",
        "「如果还不想说话，轻轻挥挥小手或者点点头就已经很棒啦！」"
      ],
      action: "允许想想先在妈妈身边观察 3 分钟，给一个安全的小道具（牵着小玩偶）。",
      link: "../10-psy-social-empathy-say-no/"
    },
    {
      key: "happy", label: "☀️ 开心小太阳", color: "var(--green)",
      what: "开心与自豪时刻最适合种下成长型思维！夸她刚才付出的努力、想出的办法和专注的过程。",
      momSay: [
        "「哇，你刚才试了三次都没放弃，最后自己想办法拼出来啦，妈妈为你骄傲！」",
        "「今晚我们把这件开心的事记进想想的成长星星墙吧！」"
      ],
      action: "全家击掌三下，请想想讲一讲刚才最得意的那一小步是怎么做到的。",
      link: "../08-psy-confidence-growth-mindset/"
    }
  ];

  var curEmo = EMOTIONS[0];
  var emoGrid = document.getElementById("emotion-grid");
  var emoCard = document.getElementById("emotion-card");

  function renderEmotion() {
    if (!emoGrid || !emoCard) return;
    emoGrid.innerHTML = "";
    EMOTIONS.forEach(function (e) {
      var b = document.createElement("button");
      b.className = "chip" + (e.key === curEmo.key ? " active" : "");
      b.textContent = e.label;
      b.addEventListener("click", function () {
        curEmo = e;
        renderEmotion();
        playChime(587, 0.14);
      });
      emoGrid.appendChild(b);
    });
    emoCard.innerHTML =
      '<h3 style="margin:0 0 0.45rem;color:' + curEmo.color + ';">' + curEmo.label + "</h3>" +
      "<p><strong>🧠 想想此刻怎么了：</strong>" + curEmo.what + "</p>" +
      "<p><strong>💛 妈妈直接照念的 2 句接纳金句：</strong></p>" +
      '<ul style="margin:0.2rem 0 0.7rem;padding-left:1.2rem;"><li>' + curEmo.momSay[0] + "</li><li>" + curEmo.momSay[1] + "</li></ul>" +
      "<p><strong>🫶 身体降温小动作：</strong>" + curEmo.action + "</p>" +
      '<p style="margin-top:0.75rem;"><a href="' + curEmo.link + '" style="color:var(--accent);font-weight:700;text-decoration:none;">📖 查看对应心理健康完整指南 →</a></p>';
  }

  var breathBtn = document.getElementById("btn-breath-start");
  var breathCircle = document.getElementById("breath-circle");
  var breathHint = document.getElementById("breath-hint");
  var breathBubbles = document.getElementById("breath-bubbles");
  var breathRunning = false;

  function spawnSoapBubbles() {
    if (!breathBubbles) return;
    for (var bi = 0; bi < 7; bi++) {
      (function (delay) {
        setTimeout(function () {
          var bub = document.createElement("span");
          bub.className = "soap-bubble";
          var sz = randInt(16, 36);
          bub.style.width = sz + "px";
          bub.style.height = sz + "px";
          bub.style.left = randInt(15, 85) + "%";
          breathBubbles.appendChild(bub);
          setTimeout(function () { bub.remove(); }, 3500);
        }, delay);
      })(bi * 380);
    }
  }

  if (breathBtn && breathCircle) {
    breathBtn.addEventListener("click", function () {
      if (breathRunning) return;
      breathRunning = true;
      breathBtn.disabled = true;
      var round = 0;
      function step() {
        round += 1;
        if (round > 3) {
          breathCircle.className = "breath-circle";
          breathCircle.textContent = "真棒 💛";
          breathHint.textContent = "3 轮泡泡吹完啦！给彼此一个暖暖的拥抱吧。";
          breathRunning = false;
          breathBtn.disabled = false;
          playChime(880, 0.28);
          speakChinese("太棒啦，三轮泡泡吹完啦，抱一抱！", 0.90, phraseAudioUrl("breath_done"));
          return;
        }
        breathCircle.className = "breath-circle inhale";
        breathCircle.textContent = "闻花香 (" + round + "/3)";
        breathHint.textContent = "慢慢用鼻子吸气 4 秒，闻一闻花园里的草莓香…";
        playChime(523, 0.16);
        speakChinese("慢慢吸气，闻一闻草莓花香", 0.88, phraseAudioUrl("breath_inhale"));
        setTimeout(function () {
          breathCircle.className = "breath-circle exhale";
          breathCircle.textContent = "吹泡泡 (" + round + "/3)";
          breathHint.textContent = "噘起小嘴巴慢慢吹气 4 秒，把不开心吹成彩色泡泡飘走…";
          playChime(392, 0.18);
          spawnSoapBubbles();
          speakChinese("慢慢呼气，吹出彩色大泡泡", 0.88, phraseAudioUrl("breath_exhale"));
          setTimeout(step, 4000);
        }, 4000);
      }
      step();
    });
  }

  // ---------- 5. Bedtime Story Dice + AI Prompt Copy ----------
  var DICE_POOLS = {
    partner: [
      "❄️ 冰雪小公主", "🔥 踏风火轮的小哪吒", "☁️ 乘筋斗云的小悟空",
      "🌈 温柔的女娲姐姐", "🐰 兔警官跳跳", "🌙 嫦娥姐姐与玉兔",
      "🖌️ 神笔小画师马良", "🧜‍♀️ 爱看书的小美人鱼", "🐉 吐彩虹泡泡的小火龙", "🐻 戴围巾的小熊布丁"
    ],
    place: [
      "晶莹剔透的雪花城堡", "开满粉莲花的东海小池塘", "彩虹尽头的云朵糖果山",
      "会发光的海底贝壳图书馆", "挂满红灯笼的十二生肖集市", "客厅里的抱枕魔法小帐篷",
      "飘着桂花香的月亮小船", "住满可爱小动物的铃铛森林"
    ],
    item: [
      "会唱歌的星星魔法棒", "一盏不怕风吹的小莲花灯", "五颗闪闪发光的凑十宝石",
      "一支画什么都会动起来的金毛笔", "一条暖烘烘的混天绫围巾", "一张藏着英文暗号的藏宝图"
    ],
    quest: [
      "帮迷路的小萤火虫找到回家的路", "给过生日的小星星准备三份惊喜礼物",
      "解开三个好玩的小暗号打开宝箱", "帮爱发脾气的小乌云吹走不开心",
      "筹备一场大家轮流表演的森林晚会", "找到掉进云朵里的五颗彩色音符"
    ]
  };
  var lastDice = {};

  function pick(arr) { return arr[randInt(0, arr.length - 1)]; }

  function rollStoryDice() {
    lastDice = {
      partner: pick(DICE_POOLS.partner),
      place: pick(DICE_POOLS.place),
      item: pick(DICE_POOLS.item),
      quest: pick(DICE_POOLS.quest)
    };
    var diceGrid = document.getElementById("dice-grid");
    var cards = [
      { label: "骰子 1 · 今晚伙伴", val: lastDice.partner },
      { label: "骰子 2 · 魔法地点", val: lastDice.place },
      { label: "骰子 3 · 神秘道具", val: lastDice.item },
      { label: "骰子 4 · 暖心小任务", val: lastDice.quest }
    ];
    diceGrid.innerHTML = cards.map(function (c) {
      return '<div class="die-card"><div class="die-label">' + c.label +
        '</div><div class="die-val">' + c.val + "</div></div>";
    }).join("");

    var out = document.getElementById("story-output");
    out.innerHTML =
      "<h3>✨ 爸妈起头段（照着念给想想听）</h3>" +
      "<p>夜深了，窗外亮起了第一颗小星星。想想刚钻进暖烘烘的被窝，就听见窗台传来轻轻的「咚咚咚」——原来是 <strong>" +
      lastDice.partner + "</strong> 来敲门啦！</p>" +
      "<p>「想想，今晚我们去 <strong>" + lastDice.place + "</strong> 玩好不好？」说完，对方递给想想 <strong>" +
      lastDice.item + "</strong>，笑着说：「听说那里需要我们一起 <strong>" + lastDice.quest + "</strong> 呢！」</p>" +
      '<div class="story-prompts"><strong>停下来问想想（把故事接力棒交给她）：</strong><ul>' +
      "<li>1. 出发之前，想想想往小书包里放哪两样小宝贝？</li>" +
      "<li>2. 到了「" + lastDice.place + "」门口，如果门锁住了，我们要喊什么魔法咒语才打得开？</li>" +
      "<li>3. 任务完成之后，想想和「" + lastDice.partner + "」想怎么庆祝，再一起道晚安？</li>" +
      "</ul></div>" +
      '<div class="retell-box"><strong>🗣️ 3 步复述练表达（解决「如何练习表达」）</strong>' +
      "<ol>" +
      "<li><b>🌱 小班一句话接龙</b>：请想想只说一句「我和" + lastDice.partner + "去了" + lastDice.place + "」。</li>" +
      "<li><b>🌼 中班因果复述</b>：请想想连起「带着" + lastDice.item + " → 帮大家" + lastDice.quest + "」。</li>" +
      "<li><b>🚀 大班改编结局</b>：如果明天再来一次，想想会换掉哪一件道具，编出新结局？</li>" +
      "</ol></div>" +
      '<p style="margin-top:0.75rem;font-size:0.86rem;color:var(--muted);">双语睡前小咒语：<strong>"One, two, three, magic star! Sweet dreams, Xiangxiang!"</strong></p>';
    playChime(698, 0.2);
  }
  document.getElementById("btn-roll-dice").addEventListener("click", rollStoryDice);
  var btnDiceSave = document.getElementById("btn-dice-save");
  if (btnDiceSave) {
    btnDiceSave.addEventListener("click", function () {
      if (!lastDice.partner) return;
      var d = new Date();
      var ds = d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
      var summary = "🎲 今晚编的故事：想想和" + lastDice.partner + "去" + lastDice.place + "，带着" + lastDice.item + "一起" + lastDice.quest + "！";
      profile.quotes.unshift({ date: ds, tag: "阅读", text: summary });
      profile.stars.read = (profile.stars.read || 0) + 1;
      saveProfile();
      renderStars();
      playChime(880, 0.22);
      showToast("⭐ 已把今晚摇出的故事存进童言手账，并点亮 1 颗阅读星星！");
    });
  }
  var btnDiceAi = document.getElementById("btn-dice-ai");
  if (btnDiceAi) {
    btnDiceAi.addEventListener("click", function () {
      var prompt =
        "请为 3–6 岁小女孩「想想」创作一篇温暖零说教的 1,200 字睡前故事：\n" +
        "- 伙伴：" + lastDice.partner + "\n" +
        "- 地点：" + lastDice.place + "\n" +
        "- 道具：" + lastDice.item + "\n" +
        "- 任务：" + lastDice.quest + "\n" +
        "请配 1 首四句小童谣、2 处「停下来问想想」开放提问、2 句手绘插画画面描述与 1 句中英晚安咒语。";
      copyText(prompt, "✨ 已复制骰子故事 AI 扩写提示词！");
    });
  }

  // ---------- 6. PE Exercise Wheel + 30s Timer ----------
  var PE_DATA = {
    living: [
      { title: "小哪吒风火轮单脚站", age: "3–6 岁", desc: "两手像混天绫一样平举，一只脚轻轻抬起来像踩着风火轮，坚持 5 秒换另一只脚！", relay: "爸爸面对面比谁摇晃得最搞笑 · 妈妈帮忙数 1 到 5", safe: "在防滑地垫上进行，周围挪开桌角。" },
      { title: "枕头山过小河", age: "2.5–5 岁", desc: "把 4 个客厅抱枕排成一条石墩路，想想踩着抱枕不掉进「小河」里，把小熊送到对岸。", relay: "爸爸当护河大骑士牵手 · 妈妈在对岸拍手迎接", safe: "抱枕间距先近后远，穿防滑袜或光脚最稳。" },
      { title: "雪花小天鹅踮脚走", age: "3–6 岁", desc: "假装穿上了冰雪小公主的舞鞋，轻轻踮起脚尖沿着地板瓷砖缝走直线，再慢慢转一个圈。", relay: "妈妈哼一段慢舞曲 · 爸爸举着丝巾当雪花飘", safe: "自然轻柔伸展即可，绝不强行压腿或下腰。" },
      { title: "小熊钻山洞大冒险", age: "2.5–4.5 岁", desc: "爸爸妈妈手拉手撑起一座「彩虹山洞」，想想手膝着地钻过去再爬回来，练核心与四肢协调。", relay: "爸妈轮流搭高山洞与矮山洞，增加趣味", safe: "地面铺爬行垫保护膝盖。" }
    ],
    park: [
      { title: "大圣筋斗云彩虹跳", age: "3–6 岁", desc: "在草坪上放 3 根树枝或跳绳当小溪，想想双脚并拢「嗖——」地跳过去，落地像小猫一样轻轻蹲一下。", relay: "爸爸示范落地屈膝缓冲 · 妈妈当欢呼拉拉队", safe: "选平坦柔软草坪，穿合脚运动鞋。" },
      { title: "动物小城抛接软球", age: "3.5–6 岁", desc: "相距 1.5 米互相滚球、再升级到轻轻高抛大号软海绵球，接住就喊一句英文颜色！", relay: "爸妈和想想站成三角形互相传球", safe: "优先选轻软大海绵球，不砸脸更敢接。" },
      { title: "红绿灯小兔子变速跑", age: "3–6 岁", desc: "妈妈喊 Green Light 往前快跑，喊 Yellow Light 慢动作大步走，喊 Red Light 立刻摆出公主或悟空木头人姿势！", relay: "妈妈发口令 · 爸爸陪想想一起做搞笑定格", safe: "远离车行道，跑前先喝两口温水。" }
    ],
    rain: [
      { title: "小火龙吹羽毛深呼吸", age: "2.5–6 岁", desc: "把一张纸巾撕成小雪花或拿根轻羽毛，深吸一口气慢慢吹着让它飘过桌子不落地！", relay: "爸爸放纸雪花 · 妈妈一起比赛谁吹得最稳", safe: "既练肺活量与口腔肌肉，也是情绪安抚神技。" },
      { title: "镜子里的魔法模仿操", age: "3–6 岁", desc: "面对面当彼此的小镜子：妈妈举左手、耸耸肩、摸耳朵、弯腰摸脚尖，想想同步镜像跟着做，再互换当小老师！", relay: "想想最爱当「小教练」指挥爸爸做动作", safe: "动作舒缓柔和，适合睡前 1 小时舒展。" },
      { title: "动物瑜伽三连拍", age: "3–6 岁", desc: "小猫拱背伸懒腰 → 小蝴蝶盘腿扇扇翅膀 → 小海星躺平深呼吸数到 5，轻松放松全身。", relay: "全家一起躺在垫子上做小海星", safe: "以舒服不疼为准，不做高难度弯折动作。" }
    ],
    roadmap: [
      { title: "🏊 游泳每周 2 次 · 陆上水感热身", age: "小班–大班（全年坚持）", desc: "趴在地垫上模拟自由泳直腿小幅度打水 15 秒 + 吹泡泡吐气「呼——」5 秒，提前唤醒水感与肺活量。", relay: "爸爸一起趴地垫比谁打水节奏最稳 · 妈妈喊「吸气—吐泡泡」", safe: "游泳馆务必全程由专业教练或家长一对一视线看护，绝不独自玩水。" },
      { title: "🪢 跳绳预备（中班下学期起 · 甩-跨-跳）", age: "中班下–大班（上小学前练熟）", desc: "先不拿绳，原地双脚并拢轻跳 10 下配合「哒-哒-哒」拍手；再用跳绳放地上左右跳，最后过渡到甩绳跳过。", relay: "妈妈打拍子念节奏 · 爸爸示范手腕小圈摇绳、落地屈膝缓冲", safe: "穿缓震运动鞋，避开硬瓷砖，每次练 5 分钟即可防伤膝盖。" },
      { title: "🛼 轮滑平衡起步（中班下学期起）", age: "中班下–大班", desc: "穿好护具在草坪或防滑垫上摆出「小企鹅 V 字脚」原地踏步 10 步，并练习双手抱膝向前轻扑的安全跌倒姿势。", relay: "爸爸扶腰后侧保护不抓手腕 · 妈妈在前方 3 米处张开双臂当终点", safe: "头盔、护膝、护肘、护腕四件套必须穿齐，远离斜坡与车行道。" },
      { title: "🎵 音乐律动打拍子（中班起）", age: "中班–大班", desc: "放一段三拍子或四拍子古典乐/儿歌，用「拍腿-拍手-拍肩」感受强弱拍，培养节奏感与乐感。", relay: "妈妈放音乐带强拍 · 想想当小指挥家决定快慢", safe: "音量保持温和舒适，保护幼儿听觉敏感期。" },
      { title: "🩰 创意小舞蹈自由表达（中班起）", age: "中班–大班", desc: "拿两条丝巾化身「飘落的雪花」或「游动的小金鱼」，跟着音乐舒展手臂与旋转，享受肢体表达快乐。", relay: "爸爸妈妈轮流当观众鼓掌，或一起加入伴舞", safe: "幼儿园阶段以律动和自然伸展为主，绝不强行下腰或过度压腿。" }
    ]
  };

  var curPeEnv = "living";
  var curPeIdx = 0;
  function renderPeCard() {
    var list = PE_DATA[curPeEnv];
    var item = list[curPeIdx % list.length];
    document.getElementById("pe-card").innerHTML =
      '<span class="pe-badge">适龄 ' + item.age + "</span>" +
      "<h3>" + item.title + "</h3>" +
      "<p>" + item.desc + "</p>" +
      '<p class="pe-meta"><strong>👨‍👩‍👧 爸妈分工：</strong>' + item.relay + "</p>" +
      '<p class="pe-meta"><strong>🛡️ 安全小贴士：</strong>' + item.safe + "</p>";
  }
  document.querySelectorAll("#pe-modes .chip").forEach(function (ch) {
    ch.addEventListener("click", function () {
      curPeEnv = ch.dataset.env;
      curPeIdx = 0;
      document.querySelectorAll("#pe-modes .chip").forEach(function (x) {
        x.classList.toggle("active", x === ch);
      });
      renderPeCard();
      playChime(587, 0.14);
    });
  });
  document.getElementById("btn-pe-spin").addEventListener("click", function () {
    curPeIdx += 1;
    renderPeCard();
    playChime(659, 0.16);
  });

  var timerSec = 30;
  var timerId = null;
  var timerEl = document.getElementById("timer-display");
  var btnStart = document.getElementById("btn-timer-start");
  function stopTimer() {
    if (timerId) {
      clearInterval(timerId);
      timerId = null;
    }
    btnStart.textContent = "▶ 开始 30 秒";
  }
  btnStart.addEventListener("click", function () {
    if (timerId) { stopTimer(); return; }
    if (timerSec <= 0) timerSec = 30;
    btnStart.textContent = "⏸ 暂停";
    playChime(523, 0.16);
    timerId = setInterval(function () {
      timerSec -= 1;
      timerEl.textContent = timerSec + "s";
      if (timerSec <= 3 && timerSec > 0) playChime(659, 0.12);
      if (timerSec <= 0) {
        stopTimer();
        timerEl.textContent = "🎉 完成!";
        profile.stars.pe = (profile.stars.pe || 0) + 1;
        saveProfile();
        renderStars();
        playChime(880, 0.35);
        showToast("🏃 30 秒运动打卡完成！已自动存入 1 颗体育小星星！");
      }
    }, 1000);
  });
  document.getElementById("btn-timer-reset").addEventListener("click", function () {
    stopTimer();
    timerSec = 30;
    timerEl.textContent = "30s";
  });

  // ---------- 7. Star Wall & Local JSON Backup Export / Import ----------
  var JARS = [
    { key: "en", title: "🗣️ 英语小星星", color: "var(--blue)" },
    { key: "math", title: "🔢 数学小星星", color: "var(--amber)" },
    { key: "read", title: "📖 阅读与故事星星", color: "var(--purple)" },
    { key: "pe", title: "🏃 体育与科学星星", color: "var(--green)" }
  ];

  function renderStars() {
    var box = document.getElementById("star-jars");
    box.innerHTML = "";
    JARS.forEach(function (j) {
      var count = profile.stars[j.key] || 0;
      var card = document.createElement("div");
      card.className = "jar-card";
      var icons = "⭐".repeat(Math.min(count, 20)) + (count > 20 ? " +" + (count - 20) : "");
      card.innerHTML =
        '<div class="jar-head"><span style="color:' + j.color + '">' + j.title +
        "</span><span>" + count + " 颗</span></div>" +
        '<div class="jar-stars">' + (icons || "✨ 准备点亮第一颗") + "</div>" +
        '<button class="secondary-btn" type="button">+1 颗小星星</button>';
      card.querySelector("button").addEventListener("click", function () {
        profile.stars[j.key] = count + 1;
        saveProfile();
        renderStars();
        playChime(784, 0.2);
      });
      box.appendChild(card);
    });

    var ul = document.getElementById("quote-list");
    ul.innerHTML = "";
    profile.quotes.forEach(function (q, idx) {
      var li = document.createElement("li");
      li.className = "quote-item";
      li.innerHTML =
        "<span><strong>[" + escapeHtml(q.tag) + " · " + escapeHtml(q.date) + "]</strong> " +
        escapeHtml(q.text) + "</span>" +
        '<button class="quote-del" type="button" title="删除">✕</button>';
      li.querySelector("button").addEventListener("click", function () {
        profile.quotes.splice(idx, 1);
        saveProfile();
        renderStars();
      });
      ul.appendChild(li);
    });
  }

  document.getElementById("quote-form").addEventListener("submit", function (e) {
    e.preventDefault();
    var inp = document.getElementById("quote-input");
    var tag = document.getElementById("quote-tag").value;
    var val = inp.value.trim();
    if (!val) return;
    var d = new Date();
    var ds = d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
    profile.quotes.unshift({ date: ds, tag: tag, text: val });
    inp.value = "";
    saveProfile();
    renderStars();
    playChime(880, 0.2);
  });

  document.getElementById("btn-export-log").addEventListener("click", function () {
    var d = new Date();
    var ds = d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
    var blob = new Blob([JSON.stringify(profile, null, 2)], { type: "application/json" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = "xiangxiang-local-backup-" + ds + ".json";
    a.click();
    URL.revokeObjectURL(url);
    showToast("💾 已导出本机私密备份 JSON！");
  });

  var importInp = document.getElementById("input-import-log");
  if (importInp) {
    importInp.addEventListener("change", function () {
      var file = importInp.files && importInp.files[0];
      if (!file) return;
      var reader = new FileReader();
      reader.onload = function () {
        try {
          var parsed = JSON.parse(String(reader.result || "{}"));
          if (parsed.birth_year_month) profile.birth_year_month = parsed.birth_year_month;
          if (parsed.stars) profile.stars = Object.assign({}, profile.stars, parsed.stars);
          if (Array.isArray(parsed.quotes)) profile.quotes = parsed.quotes;
          if (Array.isArray(parsed.played_story_ids)) profile.played_story_ids = parsed.played_story_ids;
          if (Array.isArray(parsed.favorite_story_ids)) profile.favorite_story_ids = parsed.favorite_story_ids;
          if (Array.isArray(parsed.mastered_vocab_ids)) profile.mastered_vocab_ids = parsed.mastered_vocab_ids;
          if (Array.isArray(parsed.mastered_hanzi_ids)) profile.mastered_hanzi_ids = parsed.mastered_hanzi_ids;
          saveProfile();
          if (birthInput) birthInput.value = profile.birth_year_month;
          curQuarterIdx = quarterIndexForMonths(computeMonthsFromBirth(profile.birth_year_month));
          renderRadar();
          renderStoryLibrary();
          renderWords();
          renderHanzi();
          renderStars();
          showToast("📂 已从本地 JSON 备份恢复想想的成长手账！");
        } catch (_) {
          showToast("⚠️ 备份文件格式有误，请确认选择的是导出的 JSON 文件");
        }
      };
      reader.readAsText(file);
      importInp.value = "";
    });
  }

  // ---------- 2B. 200 Pictograph Hanzi Cards, Tianzige Tracing & 30 Radical Magic Puzzles ----------
  var hanziGroups = [];
  allHanzi.forEach(function (h) {
    if (hanziGroups.indexOf(h.group) === -1) hanziGroups.push(h.group);
  });
  var curHanziGroup = hanziGroups[0] || "";
  var hanziSearchQuery = "";
  var radicalMode = false;
  var traceMode = false;
  var radicalSolved = false;
  var hanziGroupsEl = document.getElementById("hanzi-groups");
  var hanziGridEl = document.getElementById("hanzi-grid");
  var hanziSearchEl = document.getElementById("hanzi-search-input");
  var hanziProgressEl = document.getElementById("hanzi-progress-bar");
  var radBoxEl = document.getElementById("radical-game-box");
  var btnRadToggle = document.getElementById("btn-radical-toggle");
  var traceBoxEl = document.getElementById("hanzi-trace-box");
  var btnTraceToggle = document.getElementById("btn-trace-toggle");

  var RADICAL_PUZZLES = [
    { left: "日", right: "月", ans: "明", hint: "太阳和月亮肩并肩，照得天地亮晶晶！", opts: ["明", "林", "好", "休"] },
    { left: "女", right: "子", ans: "好", hint: "妈妈怀里抱着小宝宝，就是最温暖的「好」！", opts: ["好", "妈", "姐", "安"] },
    { left: "木", right: "木", ans: "林", hint: "两棵大树排排站，变成绿油油的小树林！", opts: ["林", "森", "本", "花"] },
    { left: "亻", right: "木", ans: "休", hint: "走累的人靠在大树旁乘凉歇一歇！", opts: ["休", "体", "明", "从"] },
    { left: "氵", right: "青", ans: "清", hint: "加上三点水，河水变得清澈见底！", opts: ["清", "晴", "情", "请"] },
    { left: "日", right: "青", ans: "晴", hint: "太阳公公出来笑，今天是个大晴天！", opts: ["晴", "清", "情", "星"] },
    { left: "忄", right: "青", ans: "情", hint: "竖心旁藏着小心脏，代表今天的好心情！", opts: ["情", "清", "晴", "想"] },
    { left: "小", right: "土", ans: "尘", hint: "很小很小的泥土粒飘在阳光里，就是灰尘！", opts: ["尘", "尖", "坐", "地"] },
    { left: "口", right: "鸟", ans: "鸣", hint: "小鸟张开嘴巴叽叽喳喳唱歌叫「鸣」！", opts: ["鸣", "唱", "鸡", "鸭"] },
    { left: "雨", right: "田", ans: "雷", hint: "下雨天轰隆隆响在田野上空的雷声！", opts: ["雷", "雪", "云", "电"] },
    { left: "小", right: "大", ans: "尖", hint: "上面小小、下面大大，像削好的尖尖铅笔！", opts: ["尖", "尘", "光", "美"] },
    { left: "手", right: "目", ans: "看", hint: "像小悟空把手搭在眼睛上面向远处张望！", opts: ["看", "听", "哭", "笑"] },
    { left: "人", right: "人", ans: "从", hint: "一个小朋友跟着前面另一个小朋友排排走！", opts: ["从", "众", "休", "明"] },
    { left: "木", right: "林", ans: "森", hint: "三棵大树在一起，变成茂密的大森林！", opts: ["森", "林", "树", "桃"] },
    { left: "女", right: "马", ans: "妈", hint: "女字旁加马，就是每天最爱想想的「妈妈」！", opts: ["妈", "好", "姐", "妹"] },
    { left: "父", right: "巴", ans: "爸", hint: "父字头加巴，就是陪想想搭积木的「爸爸」！", opts: ["爸", "爷", "哥", "弟"] },
    { left: "日", right: "生", ans: "星", hint: "天上像小太阳一样亮晶晶闪耀的星星！", opts: ["星", "晴", "早", "春"] },
    { left: "氵", right: "可", ans: "河", hint: "三点水加可，弯弯流淌的小河水！", opts: ["河", "海", "湖", "清"] },
    { left: "木", right: "兆", ans: "桃", hint: "花果山上长在木头树上的香甜大蟠桃！", opts: ["桃", "树", "果", "林"] },
    { left: "艹", right: "化", ans: "花", hint: "草字头下面变魔法，开出五颜六色的小花！", opts: ["花", "草", "莲", "叶"] },
    { left: "艹", right: "早", ans: "草", hint: "春天一早钻出泥土的绿油油小草！", opts: ["草", "花", "苗", "叶"] },
    { left: "口", right: "十", ans: "叶", hint: "树枝上长出的圆圆嫩绿小树叶！", opts: ["叶", "听", "唱", "问"] },
    { left: "门", right: "口", ans: "问", hint: "走到门口张开小嘴巴，礼貌地「问一问」！", opts: ["问", "闪", "间", "闭"] },
    { left: "门", right: "人", ans: "闪", hint: "一个人从门里一眨眼跑过去，像星星一闪一闪！", opts: ["闪", "问", "间", "门"] },
    { left: "宀", right: "女", ans: "安", hint: "屋顶下面有妈妈陪着，心里暖暖的「晚安」！", opts: ["安", "家", "宝", "字"] },
    { left: "宀", right: "玉", ans: "宝", hint: "家里珍藏的一块温润美玉，就是「宝贝」！", opts: ["宝", "安", "家", "宇"] },
    { left: "口", right: "斤", ans: "听", hint: "竖起耳朵专心听妈妈讲睡前故事！", opts: ["听", "说", "唱", "看"] },
    { left: "土", right: "也", ans: "地", hint: "脚下踩着厚厚泥土的大地和草地！", opts: ["地", "田", "尘", "坐"] },
    { left: "鱼", right: "羊", ans: "鲜", hint: "小鱼和小羊炖在一起，味道香喷喷真新鲜！", opts: ["鲜", "明", "好", "甜"] },
    { left: "田", right: "力", ans: "男", hint: "在田野里很有力气干活的小男子汉！", opts: ["男", "雷", "画", "思"] },
  ];
  var curRadIdx = 0;

  function newRadicalPuzzle() {
    if (!radBoxEl) return;
    radicalSolved = false;
    curRadIdx = (curRadIdx + 1) % RADICAL_PUZZLES.length;
    var p = RADICAL_PUZZLES[curRadIdx];
    document.getElementById("rad-prompt").textContent =
      "汉字变魔法（第 " + (curRadIdx + 1) + "/" + RADICAL_PUZZLES.length + " 关）！把下面两个好朋友拼在一起，会变成哪个汉字？";
    document.getElementById("rad-feedback").textContent = "";
    document.getElementById("rad-visual").innerHTML =
      '<div class="radical-formula">' +
      '<span class="radical-tile">' + escapeHtml(p.left) + "</span>" +
      "<span>+</span>" +
      '<span class="radical-tile">' + escapeHtml(p.right) + "</span>" +
      "<span>=</span>" +
      '<span class="radical-tile mystery" id="rad-mystery">？</span>' +
      "</div>";
    var optBox = document.getElementById("rad-options");
    optBox.innerHTML = "";
    shuffle(p.opts).forEach(function (ch) {
      var b = document.createElement("button");
      b.className = "math-opt";
      b.style.fontFamily = '"Kaiti SC","STKaiti",serif';
      b.style.fontSize = "1.65rem";
      b.textContent = ch;
      b.addEventListener("click", function () {
        if (radicalSolved) return;
        if (ch === p.ans) {
          radicalSolved = true;
          b.classList.add("correct");
          var mEl = document.getElementById("rad-mystery");
          if (mEl) {
            mEl.textContent = p.ans;
            mEl.classList.remove("mystery");
          }
          document.getElementById("rad-feedback").textContent = "🎉 变出来啦！就是「" + p.ans + "」——" + p.hint;
          profile.stars.read = (profile.stars.read || 0) + 1;
          saveProfile();
          renderStars();
          playChime(880, 0.25);
          speakChinese(p.ans + "，" + p.hint, 0.88);
        } else {
          b.classList.add("wrong");
          document.getElementById("rad-feedback").textContent = "💡 再看看左边和右边的部件，试试另一个字！";
          playChime(330, 0.16);
        }
      });
      optBox.appendChild(b);
    });
  }

  // Tianzige Finger-Tracing Canvas
  var traceIdx = 0;
  var traceColor = "#C85A32";
  var traceCanvas = document.getElementById("trace-canvas");
  var traceCtx = traceCanvas ? traceCanvas.getContext("2d") : null;
  var traceDrawing = false;

  function clearTraceCanvas() {
    if (traceCtx && traceCanvas) {
      traceCtx.clearRect(0, 0, traceCanvas.width, traceCanvas.height);
    }
  }

  function loadTraceChar(idx) {
    if (!allHanzi.length) return;
    traceIdx = ((idx % allHanzi.length) + allHanzi.length) % allHanzi.length;
    var h = allHanzi[traceIdx];
    var titleEl = document.getElementById("trace-char-title");
    var pictoEl = document.getElementById("trace-char-picto");
    var ghostEl = document.getElementById("trace-ghost");
    if (titleEl) titleEl.textContent = "✍️ 跟着画意描一描：「" + h.char + "」（" + h.id + " · " + h.words + "）";
    if (pictoEl) pictoEl.textContent = "🎨 画意：" + h.pictograph + " ｜ 妈妈顺手玩：" + h.play;
    if (ghostEl) ghostEl.textContent = h.char;
    clearTraceCanvas();
  }

  if (traceCanvas && traceCtx) {
    function getPos(ev) {
      var rect = traceCanvas.getBoundingClientRect();
      var pt = ev.touches && ev.touches[0] ? ev.touches[0] : ev;
      return {
        x: ((pt.clientX - rect.left) / rect.width) * traceCanvas.width,
        y: ((pt.clientY - rect.top) / rect.height) * traceCanvas.height,
      };
    }
    function startDraw(ev) {
      ev.preventDefault();
      traceDrawing = true;
      var p = getPos(ev);
      traceCtx.beginPath();
      traceCtx.moveTo(p.x, p.y);
      traceCtx.strokeStyle = traceColor;
      traceCtx.lineWidth = 14;
      traceCtx.lineCap = "round";
      traceCtx.lineJoin = "round";
    }
    function moveDraw(ev) {
      if (!traceDrawing) return;
      ev.preventDefault();
      var p = getPos(ev);
      traceCtx.lineTo(p.x, p.y);
      traceCtx.stroke();
    }
    function endDraw() { traceDrawing = false; }
    traceCanvas.addEventListener("mousedown", startDraw);
    traceCanvas.addEventListener("mousemove", moveDraw);
    window.addEventListener("mouseup", endDraw);
    traceCanvas.addEventListener("touchstart", startDraw, { passive: false });
    traceCanvas.addEventListener("touchmove", moveDraw, { passive: false });
    traceCanvas.addEventListener("touchend", endDraw);
  }

  document.querySelectorAll("#trace-colors .crayon-dot").forEach(function (dot) {
    dot.addEventListener("click", function () {
      traceColor = dot.dataset.color || "#C85A32";
      document.querySelectorAll("#trace-colors .crayon-dot").forEach(function (d) {
        d.classList.toggle("active", d === dot);
      });
      playChime(659, 0.08);
    });
  });
  var btnTracePrev = document.getElementById("btn-trace-prev");
  var btnTraceNext = document.getElementById("btn-trace-next");
  var btnTraceSpeak = document.getElementById("btn-trace-speak");
  var btnTraceClear = document.getElementById("btn-trace-clear");
  var btnTracePraise = document.getElementById("btn-trace-praise");
  if (btnTracePrev) btnTracePrev.addEventListener("click", function () { loadTraceChar(traceIdx - 1); });
  if (btnTraceNext) btnTraceNext.addEventListener("click", function () { loadTraceChar(traceIdx + 1); });
  if (btnTraceSpeak) {
    btnTraceSpeak.addEventListener("click", function () {
      var h = allHanzi[traceIdx];
      if (h) speakChinese(h.char + "。" + h.words.replace(/·/g, "，") + "。" + h.pictograph, 0.90, hanziAudioUrl(h.id));
    });
  }
  if (btnTraceClear) btnTraceClear.addEventListener("click", clearTraceCanvas);
  if (btnTracePraise) {
    btnTracePraise.addEventListener("click", function () {
      var h = allHanzi[traceIdx];
      if (h && profile.mastered_hanzi_ids.indexOf(h.id) === -1) {
        profile.mastered_hanzi_ids.push(h.id);
      }
      profile.stars.read = (profile.stars.read || 0) + 1;
      saveProfile();
      renderStars();
      renderHanzi();
      playChime(880, 0.25);
      showToast("⭐ 想想画得真可爱！「" + (h ? h.char : "") + "」已点亮并存入 1 颗阅读星星！");
      speakChinese("哇！想想画得太棒啦！", 0.92, phraseAudioUrl("praise_trace"));
    });
  }

  function renderHanziProgressBar() {
    if (!hanziProgressEl) return;
    var cnt = profile.mastered_hanzi_ids.length;
    var pct = Math.min(100, Math.round((cnt / Math.max(1, allHanzi.length)) * 100));
    hanziProgressEl.innerHTML =
      "<span>🌟 想想已认得 <strong>" + cnt + " / " + allHanzi.length + "</strong> 个象形汉字（" + pct + "%）</span>" +
      '<div class="mastery-track"><div class="mastery-fill" style="width:' + pct + '%"></div></div>' +
      '<span style="color:var(--muted);font-weight:600;">点字卡听画意，或点「✍️ 描一描」用手指画！</span>';
  }

  function renderHanzi() {
    if (!hanziGroupsEl || !hanziGridEl) return;
    renderHanziProgressBar();
    hanziGroupsEl.innerHTML = "";
    hanziGroups.forEach(function (g) {
      var b = document.createElement("button");
      b.className = "chip" + (!hanziSearchQuery && g === curHanziGroup ? " active" : "");
      b.textContent = g;
      b.addEventListener("click", function () {
        hanziSearchQuery = "";
        if (hanziSearchEl) hanziSearchEl.value = "";
        curHanziGroup = g;
        renderHanzi();
      });
      hanziGroupsEl.appendChild(b);
    });
    if (radBoxEl) radBoxEl.hidden = !radicalMode;
    if (traceBoxEl) traceBoxEl.hidden = !traceMode;
    hanziGridEl.innerHTML = "";
    var q = (hanziSearchQuery || "").trim().toLowerCase();
    var list = q
      ? allHanzi.filter(function (h) {
          return (
            h.char.indexOf(q) !== -1 ||
            h.words.toLowerCase().indexOf(q) !== -1 ||
            h.pictograph.toLowerCase().indexOf(q) !== -1 ||
            h.id.toLowerCase().indexOf(q) !== -1
          );
        })
      : allHanzi.filter(function (h) { return h.group === curHanziGroup; });
    if (!list.length) {
      hanziGridEl.innerHTML = '<div class="sketch-card" style="grid-column:1/-1;text-align:center;">没找到匹配的象形字，清空搜索框就能看到全部 200 字啦！</div>';
      return;
    }
    list.forEach(function (h) {
      var card = document.createElement("article");
      card.className = "hanzi-card";
      var isDone = profile.mastered_hanzi_ids.indexOf(h.id) !== -1;
      card.innerHTML =
        '<div class="hanzi-top">' +
        '<span class="word-ph">' + escapeHtml(h.id) + "</span>" +
        '<span class="speak-tag">🔊 听一听</span>' +
        "</div>" +
        '<div class="hanzi-visual-row">' +
        '<span class="hanzi-glyph">' + escapeHtml(h.char) + "</span>" +
        '<div class="hanzi-picture">' + renderWordPictureSvg(h) + "</div>" +
        "</div>" +
        '<div class="hanzi-picto">🎨 ' + escapeHtml(h.pictograph) + "</div>" +
        '<div class="hanzi-words">📖 绘本词：' + escapeHtml(h.words) + "</div>" +
        '<div class="hanzi-play">✨ 妈妈顺手一玩：' + escapeHtml(h.play) + "</div>" +
        '<div style="display:flex;gap:0.4rem;flex-wrap:wrap;">' +
        '<button type="button" class="mastery-btn btn-hz-done' + (isDone ? " done" : "") + '">' + (isDone ? "⭐ 认得啦" : "☆ 点亮认字") + "</button>" +
        '<button type="button" class="mastery-btn btn-hz-trace">✍️ 描一描</button>' +
        "</div>";
      card.querySelector(".btn-hz-done").addEventListener("click", function (ev) {
        ev.stopPropagation();
        var idx = profile.mastered_hanzi_ids.indexOf(h.id);
        if (idx === -1) {
          profile.mastered_hanzi_ids.push(h.id);
          playChime(880, 0.14);
        } else {
          profile.mastered_hanzi_ids.splice(idx, 1);
        }
        saveProfile();
        renderHanzi();
      });
      card.querySelector(".btn-hz-trace").addEventListener("click", function (ev) {
        ev.stopPropagation();
        traceMode = true;
        if (btnTraceToggle) btnTraceToggle.textContent = "✕ 收起田字格画板";
        if (traceBoxEl) traceBoxEl.hidden = false;
        loadTraceChar(allHanzi.indexOf(h));
        if (traceBoxEl) traceBoxEl.scrollIntoView({ behavior: "smooth", block: "center" });
      });
      card.addEventListener("click", function () {
        speakChinese(h.char + "。" + h.words.replace(/·/g, "，") + "。" + h.pictograph, 0.90, hanziAudioUrl(h.id));
        playChime(587, 0.12);
      });
      hanziGridEl.appendChild(card);
    });
  }

  if (hanziSearchEl) {
    hanziSearchEl.addEventListener("input", function () {
      hanziSearchQuery = hanziSearchEl.value || "";
      renderHanzi();
    });
  }
  if (btnTraceToggle) {
    btnTraceToggle.addEventListener("click", function () {
      traceMode = !traceMode;
      btnTraceToggle.textContent = traceMode ? "✕ 收起田字格画板" : "✍️ 田字格手指画一画";
      if (traceBoxEl) traceBoxEl.hidden = !traceMode;
      if (traceMode) loadTraceChar(traceIdx);
    });
  }
  if (btnRadToggle) {
    btnRadToggle.addEventListener("click", function () {
      radicalMode = !radicalMode;
      btnRadToggle.textContent = radicalMode ? "🀄 返回看 200 象形字卡" : "🧩 偏旁魔法（30关）";
      if (radBoxEl) radBoxEl.hidden = !radicalMode;
      if (radicalMode) newRadicalPuzzle();
    });
  }
  var btnRadNext = document.getElementById("btn-rad-next");
  if (btnRadNext) btnRadNext.addEventListener("click", newRadicalPuzzle);

  // ---------- 2C. K3 Pinyin Blending Cards & Primary-School Required Poems ----------
  var PINYIN_PUZZLES = [
    { key: "py_01", init: "b", fin: "ā", ans: "bā（八）", song: "右下半圆 b b b，张大嘴巴 ā ā ā，拼成 bā，数字八！", opts: ["bā（八）", "pā（趴）", "mā（妈）", "dā（搭）"] },
    { key: "py_02", init: "m", fin: "ā", ans: "mā（妈）", song: "两个门洞 m m m，拼上 ā，最爱想想的妈妈！", opts: ["mā（妈）", "bā（八）", "fā（发）", "nā（拿）"] },
    { key: "py_03", init: "p", fin: "ō", ans: "pō（坡）", song: "右上半圆 p p p，圆圆嘴巴 ō ō ō，爬上小山坡 pō！", opts: ["pō（坡）", "bō（波）", "mō（摸）", "fō（佛）"] },
    { key: "py_04", init: "d", fin: "à", ans: "dà（大）", song: "左下半圆 d d d，拼上四声 à，大大大西瓜 dà！", opts: ["dà（大）", "tā（他）", "nà（那）", "lā（拉）"] },
    { key: "py_05", init: "t", fin: "ù", ans: "tù（兔）", song: "伞柄朝下 t t t，乌鸦小窝 ù ù ù，小白兔 tù！", opts: ["tù（兔）", "dù（肚）", "lù（路）", "nù（怒）"] },
    { key: "py_06", init: "l", fin: "ù", ans: "lù（鹿）", song: "一根小棍 l l l，拼上 ù，梅花小鹿 lù！", opts: ["lù（鹿）", "tù（兔）", "gù（故）", "hù（护）"] },
    { key: "py_07", init: "g", fin: "ē", ans: "gē（歌）", song: "9 字加弯 g g g，白鹅倒影 ē ē ē，唱首好听的歌 gē！", opts: ["gē（歌）", "kē（颗）", "hē（喝）", "lè（乐）"] },
    { key: "py_08", init: "h", fin: "uā", ans: "huā（花）", song: "一把椅子 h h h，三拼音节 h-u-ā，开出小红花 huā！", opts: ["huā（花）", "guā（瓜）", "kuā（夸）", "shuā（刷）"] },
    { key: "py_09", init: "x", fin: "ī", ans: "xī（西）", song: "一个大叉 x x x，牙齿对齐 ī ī ī，甜甜大西瓜 xī！", opts: ["xī（西）", "jī（鸡）", "qī（七）", "yī（一）"] },
    { key: "py_10", init: "sh", fin: "ān", ans: "shān（山）", song: "翘舌声母 sh，前鼻韵母 ān，高高的小青山 shān！", opts: ["shān（山）", "sān（三）", "chān（搀）", "rān（然）"] },
    { key: "py_11", init: "x", fin: "īng", ans: "xīng（星）", song: "x 碰上后鼻韵母 īng，天上一闪一闪小星星 xīng！", opts: ["xīng（星）", "qīng（青）", "jīng（京）", "tīng（听）"] },
    { key: "py_12", init: "y", fin: "uè", ans: "yuè（月）", song: "整体认读 yuè，小鱼 ü 见大 y 摘掉墨镜，弯弯小月亮 yuè！", opts: ["yuè（月）", "yún（云）", "yú（鱼）", "yè（叶）"] },
  ];
  var REQUIRED_POEMS = [
    { key: "poem_01", title: "《咏鹅》· 骆宾王", lead: "鹅，鹅，鹅，曲项向天歌。", ask: "白毛浮绿水，", ans: "红掌拨清波。", opts: ["红掌拨清波。", "春风吹又生。", "粒粒皆辛苦。", "低头思故乡。"] },
    { key: "poem_02", title: "《悯农》· 李绅", lead: "锄禾日当午，汗滴禾下土。", ask: "谁知盘中餐，", ans: "粒粒皆辛苦。", opts: ["粒粒皆辛苦。", "红掌拨清波。", "更上一层楼。", "早有蜻蜓立上头。"] },
    { key: "poem_03", title: "《春晓》· 孟浩然", lead: "春眠不觉晓，处处闻啼鸟。", ask: "夜来风雨声，", ans: "花落知多少。", opts: ["花落知多少。", "霜叶红于二月花。", "一岁一枯荣。", "疑是地上霜。"] },
    { key: "poem_04", title: "《静夜思》· 李白", lead: "床前明月光，疑是地上霜。", ask: "举头望明月，", ans: "低头思故乡。", opts: ["低头思故乡。", "花落知多少。", "忙趁东风放纸鸢。", "一行白鹭上青天。"] },
    { key: "poem_05", title: "《画》· 王维", lead: "远看山有色，近听水无声。", ask: "春去花还在，", ans: "人来鸟不惊。", opts: ["人来鸟不惊。", "低头思故乡。", "清泉石上流。", "红掌拨清波。"] },
    { key: "poem_06", title: "《小池》· 杨万里", lead: "泉眼无声惜细流，树阴照水爱晴柔。", ask: "小荷才露尖尖角，", ans: "早有蜻蜓立上头。", opts: ["早有蜻蜓立上头。", "忙趁东风放纸鸢。", "一行白鹭上青天。", "孤帆一片日边来。"] },
    { key: "poem_07", title: "《村居》· 高鼎", lead: "草长莺飞二月天，拂堤杨柳醉春烟。", ask: "儿童散学归来早，", ans: "忙趁东风放纸鸢。", opts: ["忙趁东风放纸鸢。", "早有蜻蜓立上头。", "遥知不是雪。", "鱼戏莲叶间。"] },
    { key: "poem_08", title: "《江南》· 汉乐府", lead: "江南可采莲，莲叶何田田。", ask: "鱼戏莲叶间，鱼戏莲叶东……", ans: "鱼戏莲叶北。", opts: ["鱼戏莲叶北。", "人来鸟不惊。", "红掌拨清波。", "花落知多少。"] },
    { key: "poem_09", title: "《梅花》· 王安石", lead: "墙角数枝梅，凌寒独自开。", ask: "遥知不是雪，", ans: "为有暗香来。", opts: ["为有暗香来。", "低头思故乡。", "粒粒皆辛苦。", "春风吹又生。"] },
    { key: "poem_10", title: "《绝句》· 杜甫", lead: "两个黄鹂鸣翠柳，一行白鹭上青天。", ask: "窗含西岭千秋雪，", ans: "门泊东吴万里船。", opts: ["门泊东吴万里船。", "为有暗香来。", "忙趁东风放纸鸢。", "早有蜻蜓立上头。"] },
  ];

  var pinyinMode = false;
  var poemMode = false;
  var curPyIdx = -1;
  var curPoemIdx = -1;
  var pySolved = false;
  var poemSolved = false;
  var pyBoxEl = document.getElementById("pinyin-game-box");
  var btnPyToggle = document.getElementById("btn-pinyin-toggle");
  var poemBoxEl = document.getElementById("poem-game-box");
  var btnPoemToggle = document.getElementById("btn-poem-toggle");

  function newPinyinPuzzle() {
    if (!pyBoxEl) return;
    pySolved = false;
    curPyIdx = (curPyIdx + 1) % PINYIN_PUZZLES.length;
    var p = PINYIN_PUZZLES[curPyIdx];
    document.getElementById("py-prompt").textContent =
      "大班拼音碰碰卡（第 " + (curPyIdx + 1) + "/" + PINYIN_PUZZLES.length + " 关）：把声母和韵母碰在一起，会拼出哪个音？";
    document.getElementById("py-feedback").textContent = "";
    document.getElementById("py-visual").innerHTML =
      '<div class="radical-formula">' +
      '<span class="radical-tile">' + escapeHtml(p.init) + "</span>" +
      "<span>+</span>" +
      '<span class="radical-tile">' + escapeHtml(p.fin) + "</span>" +
      "<span>=</span>" +
      '<span class="radical-tile mystery" id="py-mystery">？</span>' +
      "</div>";
    var optBox = document.getElementById("py-options");
    optBox.innerHTML = "";
    shuffle(p.opts).forEach(function (opt) {
      var b = document.createElement("button");
      b.className = "math-opt";
      b.style.fontSize = "1.18rem";
      b.textContent = opt;
      b.addEventListener("click", function () {
        if (pySolved) return;
        if (opt === p.ans) {
          pySolved = true;
          b.classList.add("correct");
          var m = document.getElementById("py-mystery");
          if (m) {
            m.textContent = p.ans.split("（")[0];
            m.classList.remove("mystery");
          }
          document.getElementById("py-feedback").textContent = "🎉 拼对啦！" + p.song;
          profile.stars.read = (profile.stars.read || 0) + 1;
          saveProfile();
          renderStars();
          playChime(880, 0.24);
          speakChinese(p.song, 0.9, phraseAudioUrl(p.key));
        } else {
          b.classList.add("wrong");
          document.getElementById("py-feedback").textContent = "💡 先轻轻读出声母「" + p.init + "」，再滑向韵母「" + p.fin + "」试试看！";
          playChime(330, 0.15);
        }
      });
      optBox.appendChild(b);
    });
  }

  function newPoemPuzzle() {
    if (!poemBoxEl) return;
    poemSolved = false;
    curPoemIdx = (curPoemIdx + 1) % REQUIRED_POEMS.length;
    var p = REQUIRED_POEMS[curPoemIdx];
    document.getElementById("poem-prompt").textContent =
      "小学一二年级必背古诗接龙（第 " + (curPoemIdx + 1) + "/" + REQUIRED_POEMS.length + " 首）：听韵律接出下一句！";
    document.getElementById("poem-feedback").textContent = "";
    document.getElementById("poem-visual").innerHTML =
      '<div class="poem-lines">' +
      '<div class="poem-title">' + escapeHtml(p.title) + "</div>" +
      "<div>" + escapeHtml(p.lead) + "</div>" +
      "<div>" + escapeHtml(p.ask) + '<span class="poem-blank" id="poem-blank"> ？ </span></div>' +
      "</div>";
    var optBox = document.getElementById("poem-options");
    optBox.innerHTML = "";
    shuffle(p.opts).forEach(function (opt) {
      var b = document.createElement("button");
      b.className = "math-opt";
      b.style.fontSize = "1.08rem";
      b.textContent = opt;
      b.addEventListener("click", function () {
        if (poemSolved) return;
        if (opt === p.ans) {
          poemSolved = true;
          b.classList.add("correct");
          var bl = document.getElementById("poem-blank");
          if (bl) {
            bl.textContent = p.ans;
            bl.style.borderStyle = "solid";
          }
          document.getElementById("poem-feedback").textContent = "🎉 接得真顺口！奖励想想 1 颗阅读小星星！";
          profile.stars.read = (profile.stars.read || 0) + 1;
          saveProfile();
          renderStars();
          playChime(880, 0.25);
          speakChinese(p.title + "。" + p.lead + p.ask + p.ans, 0.86, phraseAudioUrl(p.key));
        } else {
          b.classList.add("wrong");
          document.getElementById("poem-feedback").textContent = "💡 读一读前一句的画面，再挑一句最押韵的！";
          playChime(330, 0.15);
        }
      });
      optBox.appendChild(b);
    });
  }

  if (btnPyToggle) {
    btnPyToggle.addEventListener("click", function () {
      pinyinMode = !pinyinMode;
      btnPyToggle.textContent = pinyinMode ? "✕ 收起拼音碰碰卡" : "🔤 大班拼音碰碰卡";
      if (pyBoxEl) pyBoxEl.hidden = !pinyinMode;
      if (pinyinMode) newPinyinPuzzle();
    });
  }
  var btnPyNext = document.getElementById("btn-py-next");
  if (btnPyNext) btnPyNext.addEventListener("click", newPinyinPuzzle);
  var btnPySpeak = document.getElementById("btn-py-speak");
  if (btnPySpeak) {
    btnPySpeak.addEventListener("click", function () {
      var p = PINYIN_PUZZLES[Math.max(0, curPyIdx)];
      if (p) speakChinese(p.song, 0.9, phraseAudioUrl(p.key));
    });
  }

  if (btnPoemToggle) {
    btnPoemToggle.addEventListener("click", function () {
      poemMode = !poemMode;
      btnPoemToggle.textContent = poemMode ? "✕ 收起古诗接龙" : "📜 必背古诗接龙";
      if (poemBoxEl) poemBoxEl.hidden = !poemMode;
      if (poemMode) newPoemPuzzle();
    });
  }
  var btnPoemNext = document.getElementById("btn-poem-next");
  if (btnPoemNext) btnPoemNext.addEventListener("click", newPoemPuzzle);
  var btnPoemSpeak = document.getElementById("btn-poem-speak");
  if (btnPoemSpeak) {
    btnPoemSpeak.addEventListener("click", function () {
      var p = REQUIRED_POEMS[Math.max(0, curPoemIdx)];
      if (p) speakChinese(p.title + "。" + p.lead + p.ask + p.ans, 0.86, phraseAudioUrl(p.key));
    });
  }

  // Math K1/K2/K3 quick-pick bar linkage
  document.querySelectorAll("#math-stage-picks .stage-pick").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var mode = btn.getAttribute("data-mode");
      var targetChip = document.querySelector('#math-modes .chip[data-mode="' + mode + '"]');
      if (targetChip) targetChip.click();
    });
  });

  // ---------- A4 Screen-Free Weekly Family Printable Kit ----------
  var printModal = document.getElementById("print-kit-modal");
  var printBody = document.getElementById("print-kit-body");
  var btnPrintKit = document.getElementById("btn-print-kit");
  var btnPrintClose = document.getElementById("btn-print-close");
  var btnPrintNow = document.getElementById("btn-print-now");
  var btnPrintRefresh = document.getElementById("btn-print-refresh");

  function renderPrintKit() {
    if (!printBody) return;
    var q = curriculum[curQuarterIdx] || curriculum[0] || { id: "Q01", label: "3 岁起步" };
    var qWords = allVocab.filter(function (w) { return w.quarter === q.id; });
    var pickedWords = shuffle(qWords.length >= 6 ? qWords : allVocab).slice(0, 6);
    var pickedHanzi = shuffle(allHanzi).slice(0, 6);

    var cardsHtml = pickedWords
      .map(function (w) {
        return (
          '<div class="print-cut-card">' +
          '<div class="print-cut-illust">' + renderWordPictureSvg(w) + "</div>" +
          '<div class="print-cut-big">' + escapeHtml(w.word) + "</div>" +
          '<div class="print-cut-sub">' + escapeHtml(w.meaning) + " · " + escapeHtml(w.phonetic || "") + "</div>" +
          "</div>"
        );
      })
      .concat(
        pickedHanzi.map(function (h) {
          return (
            '<div class="print-cut-card">' +
            '<div class="print-cut-illust">' + renderWordPictureSvg(h) + "</div>" +
            '<div class="print-cut-big" style="font-family:Kaiti SC,STKaiti,serif;font-size:1.9rem;">' + escapeHtml(h.char) + "</div>" +
            '<div class="print-cut-sub">' + escapeHtml(h.words) + "</div>" +
            "</div>"
          );
        })
      )
      .join("");

    var tenCells = new Array(10).fill('<div class="print-ten-cell"></div>').join("");

    printBody.innerHTML =
      '<div class="print-block">' +
      "<h3>🗓️ 冰箱贴：想想的本周 20 分钟零焦虑陪伴表（" + escapeHtml(q.label) + "）</h3>" +
      '<table class="print-sched-table">' +
      "<thead><tr><th>星期</th><th>白天 5 分钟顺手玩</th><th>睡前 15 分钟绘本/故事</th><th>完成画星星</th></tr></thead>" +
      "<tbody>" +
      "<tr><td>周一</td><td>玩 2 张英语词卡（点物说词）</td><td>选 1 篇双图睡前故事 + 抱抱</td><td>☆</td></tr>" +
      "<tr><td>周二</td><td>用下方十格阵摆 5 颗红豆分合</td><td>跟唱 1 首童谣或古诗演戏</td><td>☆</td></tr>" +
      "<tr><td>周三</td><td>挑 2 张象形字卡贴冰箱寻宝</td><td>选 1 篇中国神话双图故事</td><td>☆</td></tr>" +
      "<tr><td>周四</td><td>客厅/公园 10 分钟感统跑跳</td><td>吹泡泡深呼吸 + 聊今天开心事</td><td>☆</td></tr>" +
      "<tr><td>周五</td><td>厨房小实验或超市数水果</td><td>摇故事骰子全家轮流编故事</td><td>☆</td></tr>" +
      "<tr><td>周末</td><td>2 小时大户外 + 节气小仪式</td><td>挑想想最爱的一篇再听一遍</td><td>☆☆</td></tr>" +
      "</tbody></table></div>" +
      '<div class="print-block">' +
      "<h3>🔢 剪下来摆红豆/纽扣：新加坡 CPA 空白双十格阵（20 以内凑十专用）</h3>" +
      '<div class="print-ten-wrap">' +
      '<div class="print-ten-grid">' + tenCells + "</div>" +
      '<div class="print-ten-grid">' + tenCells + "</div>" +
      "</div></div>" +
      '<div class="print-block">' +
      "<h3>✂️ 沿虚线剪开：本周 12 张「6 英语词 + 6 象形字」离手小纸卡</h3>" +
      '<div class="print-cut-grid">' + cardsHtml + "</div>" +
      "</div>" +
      '<div class="print-block">' +
      "<h3>⭐ 想想本周勇敢涂色星星墙（每完成一件小事，让想想亲手涂亮一颗星！）</h3>" +
      '<div class="print-star-row">☆ ☆ ☆ ☆ ☆ ☆ ☆ ☆ ☆ ☆</div>' +
      "</div>";
  }

  function openPrintKit() {
    if (!printModal) return;
    renderPrintKit();
    printModal.hidden = false;
    document.body.style.overflow = "hidden";
  }
  function closePrintKit() {
    if (!printModal) return;
    printModal.hidden = true;
    document.body.style.overflow = "";
  }
  if (btnPrintKit) btnPrintKit.addEventListener("click", openPrintKit);
  var btnRadarPrintKit = document.getElementById("btn-radar-print-kit");
  if (btnRadarPrintKit) btnRadarPrintKit.addEventListener("click", openPrintKit);
  var btnRadarPrintStory = document.getElementById("btn-radar-print-story");
  if (btnRadarPrintStory) {
    btnRadarPrintStory.addEventListener("click", function () {
      switchTab("library");
      showToast("📖 点开任意一篇双图双语绘本，按右上角「🖨️ 打印本篇 A4」就能印成纸质书！");
    });
  }
  if (btnPrintClose) btnPrintClose.addEventListener("click", closePrintKit);
  if (btnPrintRefresh) btnPrintRefresh.addEventListener("click", renderPrintKit);
  if (btnPrintNow) {
    btnPrintNow.addEventListener("click", function () {
      document.body.classList.remove("printing-story");
      window.print();
    });
  }
  if (printModal) {
    printModal.addEventListener("click", function (e) {
      if (e.target === printModal) closePrintKit();
    });
  }

  // Initial render across all tabs
  renderRadar();
  renderStoryLibrary();
  renderWords();
  renderHanzi();
  newMathProblem();
  renderEmotion();
  rollStoryDice();
  renderPeCard();
  renderStars();

  // Unified Deep Link & Kid Focus Mode
  if (window.XXCore) {
    window.XXCore.initKidMode({
      container: document.querySelector(".topbar-actions"),
      onEnter: function () {
        var curRadar = document.getElementById("tab-radar");
        if (curRadar && curRadar.classList.contains("active")) {
          switchTab("library");
        }
      },
    });
    window.XXCore.initMinimalChrome({ slug: "3to6", primaryTabs: ["library", "words", "hanzi", "math"], defaultTab: "library" });
    var dl = window.XXCore.parseDeepLink();
    if (dl.print) {
      openPrintKit();
    } else if (dl.tab && document.getElementById("tab-" + dl.tab)) {
      switchTab(dl.tab);
    }
    if (dl.q) {
      if (dl.tab === "words" && wordSearchEl) {
        wordSearchEl.value = dl.q;
        wordSearchQuery = dl.q;
        renderWords();
      } else if (dl.tab === "hanzi" && hanziSearchEl) {
        hanziSearchEl.value = dl.q;
        hanziSearchQuery = dl.q;
        renderHanzi();
      } else if (dl.tab === "library" && storySearchEl) {
        storySearchEl.value = dl.q;
        storySearchQuery = dl.q;
        renderStoryLibrary();
      }
    }
    if (dl.id) {
      var foundStory = allStories.find(function (st) { return st.id === dl.id; });
      if (foundStory) {
        switchTab("library");
        openStoryReader(foundStory);
      }
    }
  } else {
    var initialHash = (window.location.hash || "").replace(/^#/, "");
    if (initialHash === "print") {
      openPrintKit();
    } else if (initialHash && document.getElementById("tab-" + initialHash)) {
      switchTab(initialHash);
    }
  }
})();
