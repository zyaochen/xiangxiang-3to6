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

  function speakEnglish(text) {
    if (!("speechSynthesis" in window)) return;
    try {
      window.speechSynthesis.cancel();
      var utter = new SpeechSynthesisUtterance(text);
      utter.lang = "en-US";
      var slow = document.getElementById("chk-slow-speech");
      utter.rate = slow && slow.checked ? 0.78 : 0.96;
      utter.pitch = 1.08;
      window.speechSynthesis.speak(utter);
    } catch (_) {
      /* ignore speech error */
    }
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
      mastered_vocab_ids: [],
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
        mastered_vocab_ids: Array.isArray(parsed.mastered_vocab_ids) ? parsed.mastered_vocab_ids : [],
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

  var btnTheme = document.getElementById("btn-theme");
  btnTheme.addEventListener("click", function () {
    document.body.classList.toggle("night");
    var isNight = document.body.classList.contains("night");
    btnTheme.textContent = isNight ? "☀️ 暖纸模式" : "🌙 睡前护眼";
  });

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

  function speakChinese(text, rate) {
    if (!("speechSynthesis" in window)) {
      showToast("当前浏览器暂不支持语音朗读");
      return;
    }
    try {
      window.speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance(String(text || ""));
      u.lang = "zh-CN";
      u.rate = rate || 0.86;
      u.pitch = 1.04;
      window.speechSynthesis.speak(u);
    } catch (_) {
      /* ignore */
    }
  }

  function resolveIllust(story, idx) {
    if (story.assets && Array.isArray(story.assets.ai_illust_urls) && story.assets.ai_illust_urls[idx]) {
      return story.assets.ai_illust_urls[idx];
    }
    var rel = story.illustrations && story.illustrations[idx];
    return rel ? "../" + rel : "../assets/00-overview-02.svg";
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
  var btnFontDec = document.getElementById("btn-reader-font-dec");
  var btnFontInc = document.getElementById("btn-reader-font-inc");
  var ttsPlaying = false;
  var ttsLang = "zh-CN";
  var ttsQueue = [];
  var readerLangMode = "bi";
  try {
    var savedLang = localStorage.getItem("xiangxiang_reader_lang");
    if (savedLang === "zh" || savedLang === "bi" || savedLang === "en") readerLangMode = savedLang;
  } catch (_) {
    /* ignore */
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

  function stopStoryTts() {
    ttsPlaying = false;
    ttsQueue = [];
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
    var chunk = ttsQueue.shift();
    try {
      var u = new SpeechSynthesisUtterance(chunk);
      u.lang = ttsLang;
      u.rate = ttsLang === "en-US" ? 0.82 : 0.84;
      u.pitch = 1.04;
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

  if (btnReaderTts) {
    btnReaderTts.addEventListener("click", function () {
      if (!activeStory) return;
      if (!("speechSynthesis" in window)) {
        showToast("当前浏览器暂不支持中文朗读，请妈妈亲自温柔演读哦");
        return;
      }
      if (ttsPlaying && ttsLang === "zh-CN") {
        stopStoryTts();
        return;
      }
      stopStoryTts();
      ttsLang = "zh-CN";
      ttsQueue = ["今晚的故事叫，" + activeStory.title + "。"];
      (activeStory.part1 || []).concat(activeStory.part2 || []).forEach(function (entry) {
        var clean = String(entry.text || "").replace(/\*+/g, "").trim();
        if (clean) ttsQueue.push(clean);
      });
      ttsPlaying = true;
      btnReaderTts.textContent = "⏹️ 停中文";
      speakNextStoryChunk();
    });
  }

  if (btnReaderEnTts) {
    btnReaderEnTts.addEventListener("click", function () {
      if (!activeStory) return;
      if (!("speechSynthesis" in window)) {
        showToast("当前浏览器暂不支持英文朗读");
        return;
      }
      if (ttsPlaying && ttsLang === "en-US") {
        stopStoryTts();
        return;
      }
      stopStoryTts();
      ttsLang = "en-US";
      ttsQueue = [];
      (activeStory.part1 || []).concat(activeStory.part2 || []).forEach(function (entry) {
        if (entry.en) ttsQueue.push(entry.en);
      });
      if (!ttsQueue.length && Array.isArray(activeStory.bilingual_lines)) {
        activeStory.bilingual_lines.forEach(function (ln) {
          if (ln.en) ttsQueue.push(ln.en);
        });
      }
      if (!ttsQueue.length && activeStory.goodnight_spell) {
        ttsQueue.push(activeStory.goodnight_spell.split("（")[0].split("(")[0].trim());
      }
      if (!ttsQueue.length) {
        showToast("本篇暂无英文句子可朗读");
        return;
      }
      ttsPlaying = true;
      btnReaderEnTts.textContent = "⏹️ 停英文";
      speakNextStoryChunk();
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

  function openStoryReader(story) {
    if (!story || !readerModal) return;
    stopStoryTts();
    activeStory = story;
    var biLabel = story.bilingual_mode === "full" ? "🌍 逐段中英双语" : "🎭 双语亲子小剧场";
    readerMeta.textContent =
      story.id + " · " + story.series + "（" + story.chapter_code + "）· 适龄 " + story.age + " · " + biLabel;
    readerTitle.textContent = "《" + story.title + "》";

    var img1 = resolveIllust(story, 0);
    var img2 = resolveIllust(story, 1);

    var html = "";
    if (story.assets && story.assets.audio_url) {
      html +=
        '<div class="reader-audio-box"><strong>🎙️ 爸妈睡前有声版：</strong>' +
        '<audio controls preload="none" src="' + escapeHtml(story.assets.audio_url) + '"></audio></div>';
    }
    html +=
      '<figure class="reader-fig-wrap">' +
      '<img class="reader-fig" src="' + escapeHtml(img1) + '" alt="第一幕手绘插画：' + escapeHtml(story.title) + '" />' +
      '<figcaption class="reader-fig-cap">第一幕 · 故事开场插画（指着画面和想想一起认识今晚的伙伴）</figcaption>' +
      "</figure>";

    html += (story.part1 || []).map(renderStoryBlock).join("");

    html +=
      '<figure class="reader-fig-wrap">' +
      '<img class="reader-fig" src="' + escapeHtml(img2) + '" alt="第二幕魔法时刻插画：' + escapeHtml(story.title) + '" />' +
      '<figcaption class="reader-fig-cap">第二幕 · 魔法时刻与暖心晚安插画</figcaption>' +
      "</figure>";

    html += (story.part2 || []).map(renderStoryBlock).join("");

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

    html +=
      '<p style="margin-top:1.1rem;text-align:center;">' +
      '<a class="radar-link-btn" href="../' + escapeHtml(story.chapter_slug) + '/">📖 在电子书正文页面阅读本卷 →</a>' +
      "</p>";

    readerBody.innerHTML = html;
    applyReaderLangMode();
    readerBody.scrollTop = 0;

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
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && readerModal && !readerModal.hidden) closeStoryReader();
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
    "🌍 逐段双语绘本",
    "🌙 睡前安抚",
    "💛 情绪与勇气",
    "🌈 英语与童话",
    "🏮 中国神话",
    "🔢 数感思维",
    "🤸 习惯与运动",
  ];

  function createStoryCard(s) {
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "story-card";
    var played = profile.played_story_ids.indexOf(s.id) !== -1;
    var biBadge = " · 🌍逐段双语";
    btn.innerHTML =
      '<img class="story-thumb" loading="lazy" src="' + escapeHtml(resolveIllust(s, 0)) +
      '" alt="插画预览：' + escapeHtml(s.title) + '" />' +
      '<span class="story-tag">' + escapeHtml(s.series) + " · " + escapeHtml(s.id) + biBadge + (played ? " · ⭐已听" : "") + "</span>" +
      '<div class="story-title">《' + escapeHtml(s.title) + "》</div>" +
      '<div class="story-meta">2 幅手绘插画 · ' + escapeHtml(s.age) + " · 点开双语朗读 / 打印 A4 →</div>";
    btn.addEventListener("click", function () {
      openStoryReader(s);
    });
    return btn;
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
    storyCatsEl.innerHTML = "";
    getStoryCats().forEach(function (cat) {
      var b = document.createElement("button");
      b.className = "chip" + (cat === curStoryCat ? " active" : "");
      b.textContent = cat;
      b.addEventListener("click", function () {
        curStoryCat = cat;
        renderStoryLibrary();
      });
      storyCatsEl.appendChild(b);
    });
    if (storyMoodsEl) {
      storyMoodsEl.innerHTML = '<span class="mood-label">今晚想听哪种心情 / 双语：</span>';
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
    var filtered = allStories.filter(function (s) {
      var catOk = curStoryCat === "全部 120 篇" || s.series === curStoryCat;
      var moodOk =
        curStoryMood === "全部心情" ||
        (Array.isArray(s.moods) && s.moods.indexOf(curStoryMood) !== -1);
      return catOk && moodOk;
    });
    storyListEl.innerHTML = "";
    if (!filtered.length) {
      storyListEl.innerHTML =
        '<div class="sketch-card" style="grid-column:1/-1;text-align:center;">这一组合下暂时没有故事，点「全部 120 篇」或「全部心情」看看别的绘本吧 ✨</div>';
      return;
    }
    filtered.forEach(function (s) {
      storyListEl.appendChild(createStoryCard(s));
    });
  }

  var btnPickTonight = document.getElementById("btn-pick-tonight");
  if (btnPickTonight && allStories.length) {
    btnPickTonight.addEventListener("click", function () {
      var s = allStories[randInt(0, allStories.length - 1)];
      openStoryReader(s);
    });
  }

  // ---------- 2. 600 Graded Bilingual Flashcards + Audio Quiz ----------
  var vocabTiers = [];
  allVocab.forEach(function (w) {
    if (vocabTiers.indexOf(w.tier) === -1) vocabTiers.push(w.tier);
  });
  var curTier = vocabTiers[0] || "";
  var curWordGroup = "全部";
  var curQuarterVocabFilter = "";
  var quizMode = false;
  var quizTarget = null;
  var quizSolved = false;

  var wordTiersEl = document.getElementById("word-tiers");
  var wordCatsEl = document.getElementById("word-cats");
  var wordGridEl = document.getElementById("word-grid");
  var quizBoxEl = document.getElementById("word-quiz-box");
  var btnQuizToggle = document.getElementById("btn-word-quiz-toggle");

  function groupsForTier(tier) {
    var out = ["全部"];
    allVocab.forEach(function (w) {
      if (w.tier === tier && out.indexOf(w.category) === -1) out.push(w.category);
    });
    return out;
  }

  function currentWordSlice() {
    if (curQuarterVocabFilter) {
      return allVocab.filter(function (w) { return w.quarter === curQuarterVocabFilter; });
    }
    return allVocab.filter(function (w) {
      return w.tier === curTier && (curWordGroup === "全部" || w.category === curWordGroup);
    });
  }

  function newWordQuiz() {
    var pool = currentWordSlice();
    if (pool.length < 4) pool = allVocab;
    if (!pool.length) return;
    quizSolved = false;
    var picked = shuffle(pool).slice(0, 4);
    quizTarget = picked[0];
    var opts = shuffle(picked);
    document.getElementById("wq-feedback").textContent = "";
    document.getElementById("wq-prompt").textContent =
      "听一听读的是哪个单词？（当前范围：" + (curQuarterVocabFilter || (curTier + " · " + curWordGroup)) + "）";
    var optBox = document.getElementById("wq-options");
    optBox.innerHTML = "";
    opts.forEach(function (item) {
      var b = document.createElement("button");
      b.className = "math-opt";
      b.style.fontSize = "1rem";
      b.innerHTML = "<strong>" + escapeHtml(item.word) + "</strong><br><span style='font-size:0.82rem;font-weight:600'>" + escapeHtml(item.meaning) + "</span>";
      b.addEventListener("click", function () {
        if (quizSolved) return;
        if (item.id === quizTarget.id) {
          quizSolved = true;
          b.classList.add("correct");
          document.getElementById("wq-feedback").textContent =
            "🎉 想想耳朵真灵！就是 " + item.word + "（" + item.meaning + "）！";
          playChime(784, 0.22);
        } else {
          b.classList.add("wrong");
          document.getElementById("wq-feedback").textContent = "💡 再点一下喇叭听一遍试试看！";
          playChime(330, 0.16);
        }
      });
      optBox.appendChild(b);
    });
    speakEnglish(quizTarget.word);
  }

  function renderWords() {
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
      b.className = "chip" + (!curQuarterVocabFilter && tier === curTier ? " active" : "");
      b.textContent = tier;
      b.addEventListener("click", function () {
        curQuarterVocabFilter = "";
        curTier = tier;
        curWordGroup = "全部";
        renderWords();
        if (quizMode) newWordQuiz();
      });
      wordTiersEl.appendChild(b);
    });
    wordCatsEl.innerHTML = "";
    if (!curQuarterVocabFilter) {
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
    currentWordSlice().forEach(function (item) {
      var card = document.createElement("div");
      card.className = "word-card";
      card.tabIndex = 0;
      card.innerHTML =
        '<div class="word-top"><span class="word-ph">' + escapeHtml(item.id) + " · " + escapeHtml(item.phonetic) +
        '</span><span class="speak-tag">🔊 朗读</span></div>' +
        '<div class="word-en">' + escapeHtml(item.word) + "</div>" +
        '<div class="word-zh">' + escapeHtml(item.meaning) + "</div>" +
        '<div class="word-sent">' + escapeHtml(item.sentence) + "</div>" +
        '<div class="word-act">👐 ' + escapeHtml(item.action) + "</div>";
      function onPlay() {
        playChime(660, 0.12);
        var cleanSent = item.sentence.split("（")[0].split("(")[0];
        speakEnglish(item.word + ". " + cleanSent);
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

  if (btnQuizToggle) {
    btnQuizToggle.addEventListener("click", function () {
      quizMode = !quizMode;
      btnQuizToggle.textContent = quizMode ? "🃏 返回 600 词卡列表" : "👂 听音找词小闯关";
      renderWords();
      if (quizMode) newWordQuiz();
    });
  }
  document.getElementById("btn-wq-replay").addEventListener("click", function () {
    if (quizTarget) speakEnglish(quizTarget.word);
  });
  document.getElementById("btn-wq-next").addEventListener("click", newWordQuiz);

  // ---------- 3. Singapore CPA Math Room (6 modes) ----------
  var mathMode = "count";
  var mathStreak = 0;
  var mathAnswer = 0;
  var mathSolved = false;

  var mathQEl = document.getElementById("math-question");
  var mathVisEl = document.getElementById("math-visual");
  var mathOptEl = document.getElementById("math-options");
  var mathFbEl = document.getElementById("math-feedback");
  var mathStreakEl = document.getElementById("math-streak");

  function drawClockSvg(hour, half) {
    var minAngle = half ? 180 : 0;
    var hrAngle = ((hour % 12) + (half ? 0.5 : 0)) * 30;
    var ticks = "";
    for (var n = 1; n <= 12; n++) {
      var rad = ((n * 30 - 90) * Math.PI) / 180;
      var x = 80 + Math.cos(rad) * 56;
      var y = 85 + Math.sin(rad) * 56;
      ticks += '<text x="' + x.toFixed(1) + '" y="' + y.toFixed(1) +
        '" text-anchor="middle" font-size="13" font-weight="700" fill="#2b2d42">' + n + "</text>";
    }
    return (
      '<svg width="160" height="160" viewBox="0 0 160 160" aria-label="手绘时钟">' +
      '<circle cx="80" cy="80" r="72" fill="#fffdf5" stroke="#b45309" stroke-width="3" stroke-dasharray="6,3"/>' +
      ticks +
      '<line x1="80" y1="80" x2="' + (80 + Math.sin((hrAngle * Math.PI) / 180) * 34).toFixed(1) +
      '" y2="' + (80 - Math.cos((hrAngle * Math.PI) / 180) * 34).toFixed(1) +
      '" stroke="#c85a32" stroke-width="5.5" stroke-linecap="round"/>' +
      '<line x1="80" y1="80" x2="' + (80 + Math.sin((minAngle * Math.PI) / 180) * 50).toFixed(1) +
      '" y2="' + (80 - Math.cos((minAngle * Math.PI) / 180) * 50).toFixed(1) +
      '" stroke="#2563eb" stroke-width="3.5" stroke-linecap="round"/>' +
      '<circle cx="80" cy="80" r="5" fill="#2b2d42"/>' +
      "</svg>"
    );
  }

  function newMathProblem() {
    mathSolved = false;
    mathFbEl.textContent = "";
    mathVisEl.innerHTML = "";
    mathOptEl.innerHTML = "";
    var choices = [];

    if (mathMode === "count") {
      var icons = ["🪷", "⭐", "🍑", "❄️", "🍓", "🎈"];
      var icon = icons[randInt(0, icons.length - 1)];
      mathAnswer = randInt(2, 9);
      mathQEl.textContent = "帮小哪吒点一点，一共有几颗 " + icon + " ？（点一个会亮一个哦！）";
      for (var i = 0; i < mathAnswer; i++) {
        var span = document.createElement("span");
        span.className = "count-item";
        span.textContent = icon;
        span.addEventListener("click", function () {
          this.classList.toggle("counted");
          playChime(523 + randInt(0, 120), 0.12);
        });
        mathVisEl.appendChild(span);
      }
      var set = [mathAnswer];
      while (set.length < 4) {
        var cand = randInt(1, 10);
        if (set.indexOf(cand) === -1) set.push(cand);
      }
      choices = shuffle(set).map(function (v) { return { label: String(v), val: v }; });
    } else if (mathMode === "tenframe") {
      var have = randInt(2, 9);
      mathAnswer = 10 - have;
      mathQEl.textContent = "女娲姐姐的十格阵已经有 " + have + " 颗五彩石，还差几颗凑满 10？";
      var frame = document.createElement("div");
      frame.className = "ten-frame";
      for (var c = 0; c < 10; c++) {
        var cell = document.createElement("div");
        cell.className = "ten-cell " + (c < have ? "filled" : "empty");
        cell.textContent = c < have ? "💎" : "";
        frame.appendChild(cell);
      }
      mathVisEl.appendChild(frame);
      var tset = [mathAnswer];
      while (tset.length < 4) {
        var tcand = randInt(1, 9);
        if (tset.indexOf(tcand) === -1) tset.push(tcand);
      }
      choices = shuffle(tset).map(function (v) { return { label: String(v) + " 颗", val: v }; });
    } else if (mathMode === "make20") {
      var a20 = randInt(6, 9);
      var b20 = randInt(10 - a20 + 1, 9);
      var need = 10 - a20;
      var left = b20 - need;
      mathAnswer = a20 + b20;
      mathQEl.textContent = "双十格阵凑十法：" + a20 + " + " + b20 + " = ?（拆 " + need + " 填满左边 10，右边剩 " + left + "）";
      var wrap = document.createElement("div");
      wrap.className = "dual-frames";
      function makeGrid(nRed, nBlue) {
        var f = document.createElement("div");
        f.className = "ten-frame";
        for (var i2 = 0; i2 < 10; i2++) {
          var ce = document.createElement("div");
          if (i2 < nRed) { ce.className = "ten-cell filled"; ce.textContent = "🔴"; }
          else if (i2 < nRed + nBlue) {
            ce.className = "ten-cell filled";
            ce.style.background = "var(--blue-soft)";
            ce.style.borderColor = "var(--blue)";
            ce.textContent = "🔵";
          } else { ce.className = "ten-cell empty"; }
          f.appendChild(ce);
        }
        return f;
      }
      wrap.appendChild(makeGrid(a20, need));
      wrap.appendChild(makeGrid(0, left));
      mathVisEl.appendChild(wrap);
      var mset = [mathAnswer];
      while (mset.length < 4) {
        var mc = randInt(11, 18);
        if (mset.indexOf(mc) === -1) mset.push(mc);
      }
      choices = shuffle(mset).map(function (v) { return { label: String(v), val: v }; });
    } else if (mathMode === "balance") {
      var bPool = [
        { big: "🍉", mid: "🍍", small: "🍎", m: 2, s: 2 },
        { big: "🍉", mid: "🍍", small: "🍓", m: 2, s: 3 },
        { big: "🎃", mid: "🍑", small: "🍒", m: 3, s: 2 },
        { big: "🎂", mid: "🧁", small: "🍪", m: 2, s: 4 }
      ];
      var bp = bPool[randInt(0, bPool.length - 1)];
      mathAnswer = bp.m * bp.s;
      mathQEl.textContent = "天平等量代换小侦探！1 个 " + bp.big + " 可以换几个 " + bp.small + " ？";
      mathVisEl.innerHTML =
        '<div class="balance-box">' +
        '<div class="balance-row"><span>1 × ' + bp.big + "</span><span>＝</span><span>" + bp.mid.repeat(bp.m) + "（" + bp.m + " 个）</span></div>" +
        '<div class="balance-row"><span>1 × ' + bp.mid + "</span><span>＝</span><span>" + bp.small.repeat(bp.s) + "（" + bp.s + " 个）</span></div>" +
        '<div class="balance-row" style="border-color:var(--accent);color:var(--accent);"><span>1 × ' + bp.big + "</span><span>＝</span><span>？个 " + bp.small + "</span></div>" +
        "</div>";
      var bset = [mathAnswer];
      while (bset.length < 4) {
        var bc = randInt(3, 12);
        if (bset.indexOf(bc) === -1) bset.push(bc);
      }
      choices = shuffle(bset).map(function (v) { return { label: String(v) + " 个", val: v }; });
    } else if (mathMode === "pattern") {
      var sets = [
        ["❄️", "⭐", "🪷", "🍑"],
        ["🐰", "🐻", "🐵", "🐉"],
        ["🍎", "🍓", "🍌", "🍇"]
      ];
      var iconsP = sets[randInt(0, sets.length - 1)];
      var kinds = [
        [iconsP[0], iconsP[1], iconsP[0], iconsP[1], iconsP[0], iconsP[1]],
        [iconsP[0], iconsP[0], iconsP[1], iconsP[0], iconsP[0], iconsP[1]],
        [iconsP[0], iconsP[1], iconsP[2], iconsP[0], iconsP[1], iconsP[2]]
      ];
      var seq = kinds[randInt(0, kinds.length - 1)];
      mathAnswer = seq[5];
      mathQEl.textContent = "大圣的七十二变规律暗号！看一看前五个，最后一个问号应该放谁呀？";
      var row = document.createElement("div");
      row.className = "pattern-row";
      for (var k = 0; k < 6; k++) {
        var box = document.createElement("div");
        box.className = "pattern-cell" + (k === 5 ? " blank" : "");
        box.textContent = k === 5 ? "?" : seq[k];
        row.appendChild(box);
      }
      mathVisEl.appendChild(row);
      choices = shuffle(iconsP).map(function (v) { return { label: v, val: v }; });
    } else {
      var hr = randInt(1, 12);
      var half = randInt(0, 1) === 1;
      mathAnswer = hr + (half ? ":30" : ":00");
      mathQEl.textContent = "十二生肖的大时钟现在是几点啦？（红针短是时针，蓝针长是分针）";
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
          mathStreak += 1;
          mathStreakEl.textContent = String(mathStreak);
          mathFbEl.textContent = "🎉 太棒啦想想！答对咯，小哪吒送你一颗闪亮法宝！";
          playChime(784, 0.22);
          setTimeout(function () { playChime(1046, 0.28); }, 140);
        } else {
          btn.classList.add("wrong");
          mathFbEl.textContent = "💡 没关系，我们再用小手指慢慢点着数一遍试试看！";
          playChime(330, 0.18);
        }
      });
      mathOptEl.appendChild(btn);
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
  var breathRunning = false;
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
          return;
        }
        breathCircle.className = "breath-circle inhale";
        breathCircle.textContent = "闻花香 (" + round + "/3)";
        breathHint.textContent = "慢慢用鼻子吸气 4 秒，闻一闻花园里的草莓香…";
        playChime(523, 0.16);
        setTimeout(function () {
          breathCircle.className = "breath-circle exhale";
          breathCircle.textContent = "吹雪花 (" + round + "/3)";
          breathHint.textContent = "噘起小嘴巴慢慢吹气 4 秒，把不开心吹成大泡泡飘走…";
          playChime(392, 0.18);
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
      '<p style="margin-top:0.75rem;font-size:0.86rem;color:var(--muted);">双语睡前小咒语：<strong>"One, two, three, magic star! Sweet dreams, Xiangxiang!"</strong></p>';
    playChime(698, 0.2);
  }
  document.getElementById("btn-roll-dice").addEventListener("click", rollStoryDice);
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
        playChime(880, 0.35);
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
          if (Array.isArray(parsed.mastered_vocab_ids)) profile.mastered_vocab_ids = parsed.mastered_vocab_ids;
          saveProfile();
          if (birthInput) birthInput.value = profile.birth_year_month;
          curQuarterIdx = quarterIndexForMonths(computeMonthsFromBirth(profile.birth_year_month));
          renderRadar();
          renderStoryLibrary();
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

  // ---------- 2B. 200 Pictograph Hanzi Cards & Radical Magic Game ----------
  var hanziGroups = [];
  allHanzi.forEach(function (h) {
    if (hanziGroups.indexOf(h.group) === -1) hanziGroups.push(h.group);
  });
  var curHanziGroup = hanziGroups[0] || "";
  var radicalMode = false;
  var radicalSolved = false;
  var hanziGroupsEl = document.getElementById("hanzi-groups");
  var hanziGridEl = document.getElementById("hanzi-grid");
  var radBoxEl = document.getElementById("radical-game-box");
  var btnRadToggle = document.getElementById("btn-radical-toggle");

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
  ];
  var curRadIdx = 0;

  function newRadicalPuzzle() {
    if (!radBoxEl) return;
    radicalSolved = false;
    curRadIdx = (curRadIdx + 1) % RADICAL_PUZZLES.length;
    var p = RADICAL_PUZZLES[curRadIdx];
    document.getElementById("rad-prompt").textContent = "汉字变魔法！把下面两个好朋友拼在一起，会变成哪个汉字？";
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

  function renderHanzi() {
    if (!hanziGroupsEl || !hanziGridEl) return;
    hanziGroupsEl.innerHTML = "";
    hanziGroups.forEach(function (g) {
      var b = document.createElement("button");
      b.className = "chip" + (g === curHanziGroup ? " active" : "");
      b.textContent = g;
      b.addEventListener("click", function () {
        curHanziGroup = g;
        renderHanzi();
      });
      hanziGroupsEl.appendChild(b);
    });
    if (radBoxEl) radBoxEl.hidden = !radicalMode;
    hanziGridEl.innerHTML = "";
    allHanzi
      .filter(function (h) { return h.group === curHanziGroup; })
      .forEach(function (h) {
        var card = document.createElement("article");
        card.className = "hanzi-card";
        card.innerHTML =
          '<div class="hanzi-top">' +
          '<span class="hanzi-glyph">' + escapeHtml(h.char) + "</span>" +
          '<span class="speak-tag">' + escapeHtml(h.id) + " · 🔊 听一听</span>" +
          "</div>" +
          '<div class="hanzi-picto">🎨 ' + escapeHtml(h.pictograph) + "</div>" +
          '<div class="hanzi-words">📖 绘本词：' + escapeHtml(h.words) + "</div>" +
          '<div class="hanzi-play">✨ 妈妈顺手一玩：' + escapeHtml(h.play) + "</div>";
        card.addEventListener("click", function () {
          speakChinese(h.char + "。" + h.words.replace(/·/g, "，") + "。" + h.pictograph, 0.85);
          playChime(587, 0.12);
        });
        hanziGridEl.appendChild(card);
      });
  }

  if (btnRadToggle) {
    btnRadToggle.addEventListener("click", function () {
      radicalMode = !radicalMode;
      btnRadToggle.textContent = radicalMode ? "🀄 返回看 200 象形字卡" : "🧩 偏旁魔法拼字游戏";
      if (radBoxEl) radBoxEl.hidden = !radicalMode;
      if (radicalMode) newRadicalPuzzle();
    });
  }
  var btnRadNext = document.getElementById("btn-rad-next");
  if (btnRadNext) btnRadNext.addEventListener("click", newRadicalPuzzle);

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
          '<div class="print-cut-big">' + escapeHtml(w.word) + "</div>" +
          '<div class="print-cut-sub">' + escapeHtml(w.meaning) + " · " + escapeHtml(w.phonetic || "") + "</div>" +
          "</div>"
        );
      })
      .concat(
        pickedHanzi.map(function (h) {
          return (
            '<div class="print-cut-card">' +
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

  // Support direct hash links from book chapters (e.g., playground/#words, playground/#hanzi, playground/#print)
  var initialHash = (window.location.hash || "").replace(/^#/, "");
  if (initialHash === "print") {
    openPrintKit();
  } else if (initialHash && document.getElementById("tab-" + initialHash)) {
    switchTab(initialHash);
  }
})();
