(function () {
  "use strict";

  var soundOn = true;
  var audioCtx = null;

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

  // ---------- Top controls & Tabs ----------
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

  document.querySelectorAll(".tab-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var target = btn.dataset.tab;
      document.querySelectorAll(".tab-btn").forEach(function (b) {
        b.classList.toggle("active", b === btn);
        b.setAttribute("aria-selected", String(b === btn));
      });
      document.querySelectorAll(".panel").forEach(function (p) {
        p.classList.toggle("active", p.id === "tab-" + target);
      });
      playChime(523, 0.14);
    });
  });

  // ---------- 1. Magic Bilingual Flashcards ----------
  var WORD_DATA = {
    "童话与神话": [
      { emoji: "⭐", en: "star", zh: "星星", sent: "Twinkle, twinkle, little star!（一闪一闪小星星！）" },
      { emoji: "🏰", en: "castle", zh: "城堡", sent: "Look at the snow castle!（看这座冰雪城堡！）" },
      { emoji: "👑", en: "crown", zh: "小皇冠", sent: "Put on your shiny crown!（戴上闪亮的小皇冠！）" },
      { emoji: "❄️", en: "snowflake", zh: "雪花", sent: "Catch a soft snowflake!（接住一片软绵绵的雪花！）" },
      { emoji: "🪷", en: "lotus", zh: "莲花", sent: "Nezha has a pink lotus!（哪吒有一朵粉红莲花！）" },
      { emoji: "☁️", en: "cloud", zh: "筋斗云", sent: "Jump onto the fluffy cloud!（跳上软软的筋斗云！）" },
      { emoji: "🌙", en: "moon", zh: "月亮", sent: "Good night, bright moon!（晚安，亮亮的月亮！）" },
      { emoji: "🌈", en: "rainbow", zh: "彩虹", sent: "Count the colors in the rainbow!（数数彩虹有几种颜色！）" },
      { emoji: "🪄", en: "magic", zh: "魔法", sent: "Wave your magic wand!（挥挥你的魔法棒！）" },
      { emoji: "🐉", en: "dragon", zh: "小龙", sent: "The friendly dragon blows bubbles!（温柔的小龙吐泡泡！）" },
      { emoji: "🧜‍♀️", en: "mermaid", zh: "美人鱼", sent: "The mermaid loves reading books!（小美人鱼爱看书！）" },
      { emoji: "🏮", en: "lantern", zh: "红灯笼", sent: "Light up the warm lantern!（点亮暖暖的红灯笼！）" }
    ],
    "动物好朋友": [
      { emoji: "🐰", en: "rabbit", zh: "小兔子", sent: "Hop, hop, little rabbit!（蹦蹦跳跳的小兔子！）" },
      { emoji: "🐻", en: "bear", zh: "小熊", sent: "Give the bear a big hug!（给小熊一个大拥抱！）" },
      { emoji: "🐵", en: "monkey", zh: "小猴子", sent: "The monkey loves sweet peaches!（小猴子爱吃甜甜的桃子！）" },
      { emoji: "🐱", en: "cat", zh: "小猫", sent: "Pet the soft cat gently!（轻轻摸摸软软的小猫！）" },
      { emoji: "🐶", en: "puppy", zh: "小狗", sent: "The happy puppy wags its tail!（开心的小狗摇尾巴！）" },
      { emoji: "🦋", en: "butterfly", zh: "蝴蝶", sent: "Fly like a colorful butterfly!（像花蝴蝶一样飞吧！）" },
      { emoji: "🐸", en: "frog", zh: "小青蛙", sent: "Jump like a green frog!（像小青蛙一样跳！）" },
      { emoji: "🦆", en: "duck", zh: "小鸭子", sent: "Quack, quack, swim in the pond!（嘎嘎，在池塘游泳！）" },
      { emoji: "🐼", en: "panda", zh: "大熊猫", sent: "The panda eats green bamboo!（大熊猫吃绿竹子！）" },
      { emoji: "🦉", en: "owl", zh: "猫头鹰", sent: "Hoo-hoo, time for bedtime stories!（咕咕，讲睡前故事啦！）" }
    ],
    "颜色与数字": [
      { emoji: "🔴", en: "red", zh: "红色", sent: "Find something red in the room!（在房间找一个红色的东西！）" },
      { emoji: "🔵", en: "blue", zh: "蓝色", sent: "The sky is bright blue!（天空是亮晶晶的蓝色！）" },
      { emoji: "🟡", en: "yellow", zh: "黄色", sent: "A sunny yellow banana!（阳光一样的黄香蕉！）" },
      { emoji: "🟢", en: "green", zh: "绿色", sent: "Soft green grass in the park!（公园里软软的绿草坪！）" },
      { emoji: "🟣", en: "purple", zh: "紫色", sent: "Sweet purple grapes!（甜甜的紫葡萄！）" },
      { emoji: "🌸", en: "pink", zh: "粉色", sent: "A pretty pink dress!（漂亮的粉色小裙子！）" },
      { emoji: "1️⃣", en: "one", zh: "一", sent: "One little kiss for Mom!（给妈妈一个亲亲！）" },
      { emoji: "3️⃣", en: "three", zh: "三", sent: "One, two, three, jump!（一、二、三，跳！）" },
      { emoji: "5️⃣", en: "five", zh: "五", sent: "Give me a high five!（和我击个掌！）" },
      { emoji: "🔟", en: "ten", zh: "十", sent: "Ten tiny fingers wiggle!（十根小手指扭一扭！）" }
    ],
    "食物与日常": [
      { emoji: "🍎", en: "apple", zh: "苹果", sent: "Crunch, crunch, yummy apple!（咔嚓咔嚓，好吃的苹果！）" },
      { emoji: "🍓", en: "strawberry", zh: "草莓", sent: "Share a sweet strawberry!（分享一颗甜草莓！）" },
      { emoji: "🥛", en: "milk", zh: "牛奶", sent: "Warm milk before bed!（睡前喝杯温牛奶！）" },
      { emoji: "🍰", en: "cake", zh: "小蛋糕", sent: "Let's have a pretend tea party!（我们来开假装下午茶！）" },
      { emoji: "🛁", en: "bubbles", zh: "泡泡", sent: "Pop the soap bubbles!（戳破肥皂泡泡！）" },
      { emoji: "🪥", en: "brush", zh: "刷牙", sent: "Brush, brush, shiny teeth!（刷呀刷，亮晶晶的小白牙！）" },
      { emoji: "📖", en: "book", zh: "绘本", sent: "Pick your favorite book tonight!（今晚挑一本你最爱的书！）" },
      { emoji: "🧸", en: "hug", zh: "抱抱", sent: "Come here for a cozy hug!（过来给个暖暖的抱抱！）" }
    ],
    "动作与情绪": [
      { emoji: "🏃‍♀️", en: "jump", zh: "跳起来", sent: "Can you jump like Nezha?（你能像哪吒一样跳吗？）" },
      { emoji: "💃", en: "spin", zh: "转圈圈", sent: "Spin around like a snowflake!（像雪花一样转个圈！）" },
      { emoji: "👏", en: "clap", zh: "拍拍手", sent: "Clap your hands if you're happy!（开心就拍拍手！）" },
      { emoji: "😊", en: "happy", zh: "开心", sent: "Your smile makes me so happy!（你的笑容让我好开心！）" },
      { emoji: "😤", en: "angry", zh: "生气", sent: "Take a deep breath when angry!（生气时吹一口魔法长气！）" },
      { emoji: "🦁", en: "brave", zh: "勇敢", sent: "You are as brave as Mulan!（你像花木兰一样勇敢！）" },
      { emoji: "🤗", en: "kind", zh: "善良友好", sent: "Thank you for being so kind!（谢谢你这么温柔友好！）" },
      { emoji: "😴", en: "sleepy", zh: "困困啦", sent: "Time to rest, sleepy star!（困困的小星星该休息啦！）" }
    ]
  };

  var curWordCat = Object.keys(WORD_DATA)[0];
  var wordCatsEl = document.getElementById("word-cats");
  var wordGridEl = document.getElementById("word-grid");

  function renderWords() {
    wordCatsEl.innerHTML = "";
    Object.keys(WORD_DATA).forEach(function (cat) {
      var b = document.createElement("button");
      b.className = "chip" + (cat === curWordCat ? " active" : "");
      b.textContent = cat;
      b.addEventListener("click", function () {
        curWordCat = cat;
        renderWords();
      });
      wordCatsEl.appendChild(b);
    });
    wordGridEl.innerHTML = "";
    WORD_DATA[curWordCat].forEach(function (item) {
      var card = document.createElement("div");
      card.className = "word-card";
      card.tabIndex = 0;
      card.innerHTML =
        '<div class="word-top"><span class="word-emoji">' + item.emoji +
        '</span><span class="speak-tag">🔊 点我发音</span></div>' +
        '<div class="word-en">' + item.en + "</div>" +
        '<div class="word-zh">' + item.zh + "</div>" +
        '<div class="word-sent">' + item.sent + "</div>";
      function onPlay() {
        playChime(660, 0.12);
        var cleanSent = item.sent.split("（")[0];
        speakEnglish(item.en + ". " + cleanSent);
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
  renderWords();

  // ---------- 2. Nezha Math Room ----------
  var mathMode = "count";
  var mathStreak = 0;
  var mathAnswer = 0;
  var mathSolved = false;

  var mathQEl = document.getElementById("math-question");
  var mathVisEl = document.getElementById("math-visual");
  var mathOptEl = document.getElementById("math-options");
  var mathFbEl = document.getElementById("math-feedback");
  var mathStreakEl = document.getElementById("math-streak");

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
  newMathProblem();

  // ---------- 3. Bedtime Story Dice ----------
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

  function pick(arr) { return arr[randInt(0, arr.length - 1)]; }

  function rollStoryDice() {
    var partner = pick(DICE_POOLS.partner);
    var place = pick(DICE_POOLS.place);
    var item = pick(DICE_POOLS.item);
    var quest = pick(DICE_POOLS.quest);
    var diceGrid = document.getElementById("dice-grid");
    var cards = [
      { label: "骰子 1 · 今晚伙伴", val: partner },
      { label: "骰子 2 · 魔法地点", val: place },
      { label: "骰子 3 · 神秘道具", val: item },
      { label: "骰子 4 · 暖心小任务", val: quest }
    ];
    diceGrid.innerHTML = cards.map(function (c) {
      return '<div class="die-card"><div class="die-label">' + c.label +
        '</div><div class="die-val">' + c.val + "</div></div>";
    }).join("");

    var out = document.getElementById("story-output");
    out.innerHTML =
      "<h3>✨ 爸妈起头段（照着念给想想听）</h3>" +
      "<p>夜深了，窗外亮起了第一颗小星星。想想刚钻进暖烘烘的被窝，就听见窗台传来轻轻的「咚咚咚」——原来是 <strong>" +
      partner + "</strong> 来敲门啦！</p>" +
      "<p>「想想，今晚我们去 <strong>" + place + "</strong> 玩好不好？」说完，对方递给想想 <strong>" +
      item + "</strong>，笑着说：「听说那里需要我们一起 <strong>" + quest + "</strong> 呢！」</p>" +
      '<div class="story-prompts"><strong>停下来问想想（把故事接力棒交给她）：</strong><ul>' +
      "<li>1. 出发之前，想想想往小书包里放哪两样小宝贝？</li>" +
      "<li>2. 到了「" + place + "」门口，如果门锁住了，我们要喊什么魔法咒语才打得开？</li>" +
      "<li>3. 任务完成之后，想想和「" + partner + "」想怎么庆祝，再一起道晚安？</li>" +
      "</ul></div>" +
      '<p style="margin-top:0.75rem;font-size:0.86rem;color:var(--muted);">双语睡前小咒语：<strong>"One, two, three, magic star! Sweet dreams, Xiangxiang!"</strong></p>';
    playChime(698, 0.2);
  }
  document.getElementById("btn-roll-dice").addEventListener("click", rollStoryDice);
  rollStoryDice();

  // ---------- 4. PE Exercise Wheel + 30s Timer ----------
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
  renderPeCard();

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
    if (timerId) {
      stopTimer();
      return;
    }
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

  // ---------- 5. Star Wall & Quotes (localStorage) ----------
  var STORE_KEY = "xiangxiang_3to6_stars_v1";
  var DEFAULT_STATE = {
    stars: { en: 3, math: 3, read: 4, pe: 3 },
    quotes: [
      { date: "今天", tag: "日常", text: "欢迎开启想想的 3–6 岁成长手账！在这里记下每一句让爸妈笑出声的小金句。" }
    ]
  };

  function loadState() {
    try {
      var raw = localStorage.getItem(STORE_KEY);
      if (!raw) return JSON.parse(JSON.stringify(DEFAULT_STATE));
      var parsed = JSON.parse(raw);
      return {
        stars: Object.assign({}, DEFAULT_STATE.stars, parsed.stars || {}),
        quotes: Array.isArray(parsed.quotes) ? parsed.quotes : []
      };
    } catch (_) {
      return JSON.parse(JSON.stringify(DEFAULT_STATE));
    }
  }

  var starState = loadState();
  function saveState() {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(starState)); } catch (_) { /* ignore */ }
  }

  var JARS = [
    { key: "en", title: "🗣️ 英语小星星", color: "var(--blue)" },
    { key: "math", title: "🔢 数学小星星", color: "var(--amber)" },
    { key: "read", title: "📖 阅读小星星", color: "var(--purple)" },
    { key: "pe", title: "🏃 体育小星星", color: "var(--green)" }
  ];

  function renderStars() {
    var box = document.getElementById("star-jars");
    box.innerHTML = "";
    JARS.forEach(function (j) {
      var count = starState.stars[j.key] || 0;
      var card = document.createElement("div");
      card.className = "jar-card";
      var icons = "⭐".repeat(Math.min(count, 20)) + (count > 20 ? " +" + (count - 20) : "");
      card.innerHTML =
        '<div class="jar-head"><span style="color:' + j.color + '">' + j.title +
        "</span><span>" + count + " 颗</span></div>" +
        '<div class="jar-stars">' + (icons || "✨ 准备点亮第一颗") + "</div>" +
        '<button class="secondary-btn" type="button">+1 颗小星星</button>';
      card.querySelector("button").addEventListener("click", function () {
        starState.stars[j.key] = count + 1;
        saveState();
        renderStars();
        playChime(784, 0.2);
      });
      box.appendChild(card);
    });

    var ul = document.getElementById("quote-list");
    ul.innerHTML = "";
    starState.quotes.forEach(function (q, idx) {
      var li = document.createElement("li");
      li.className = "quote-item";
      li.innerHTML =
        "<span><strong>[" + q.tag + " · " + q.date + "]</strong> " +
        q.text.replace(/</g, "&lt;") + "</span>" +
        '<button class="quote-del" type="button" title="删除">✕</button>';
      li.querySelector("button").addEventListener("click", function () {
        starState.quotes.splice(idx, 1);
        saveState();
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
    starState.quotes.unshift({ date: ds, tag: tag, text: val });
    inp.value = "";
    saveState();
    renderStars();
    playChime(880, 0.2);
  });

  document.getElementById("btn-export-log").addEventListener("click", function () {
    var blob = new Blob([JSON.stringify(starState, null, 2)], { type: "application/json" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = "xiangxiang-growth-stars.json";
    a.click();
    URL.revokeObjectURL(url);
  });

  renderStars();

  // ---------- 0. 82-Story Tonight Jukebox ----------
  var allStories = Array.isArray(window.XIANGXIANG_STORIES) ? window.XIANGXIANG_STORIES : [];
  var curStoryCat = "全部 82 篇";
  var storyCatsEl = document.getElementById("story-cats");
  var storyListEl = document.getElementById("story-list");
  var tonightBox = document.getElementById("tonight-pick");

  function getStoryCats() {
    var seen = ["全部 82 篇"];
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
    var filtered = curStoryCat === "全部 82 篇"
      ? allStories
      : allStories.filter(function (s) { return s.series === curStoryCat; });
    storyListEl.innerHTML = filtered.map(function (s) {
      return '<a class="story-card" href="' + s.url + '">' +
        '<span class="story-tag">' + s.series + " · " + s.code + "</span>" +
        '<div class="story-title">' + s.title + "</div>" +
        '<div class="story-meta">点击直达正文与专属手绘插画 →</div>' +
        "</a>";
    }).join("");
  }

  var btnPickTonight = document.getElementById("btn-pick-tonight");
  if (btnPickTonight && tonightBox && allStories.length) {
    btnPickTonight.addEventListener("click", function () {
      var s = allStories[randInt(0, allStories.length - 1)];
      tonightBox.hidden = false;
      tonightBox.innerHTML =
        "<h3>🌙 今晚给想想讲这一篇吧：" + s.title + "</h3>" +
        '<p style="margin:0 0 0.7rem;font-size:0.9rem;">所属系列：<strong>' + s.series +
        "</strong>（" + s.code + "）· 约 6 分钟睡前故事 + 专属手绘插画 + 互动提问</p>" +
        '<a class="primary-btn" style="display:inline-block;text-decoration:none;" href="' +
        s.url + '">📖 立刻打开开始念故事 →</a>';
      playChime(784, 0.22);
    });
  }
  renderStoryLibrary();
})();
