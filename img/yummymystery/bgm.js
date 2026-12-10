/* 謎解きページのBGM。右下の「♪ BGM」ボタンで入/切。
   ・ブラウザの決まりで、最初はユーザーが押すまで鳴らせない。いちど入れると、ほかのページへ進んでも続きから流れる。
   ・再生位置は localStorage に保存し、ページが変わったらその分だけ進めた位置から再開する(ごく短い間は空く)。 */
(function () {
  var SRC = "/img/yummymystery/bgm.mp3?v=1", KEY = "ym-bgm", VOL = 0.5, FADE = 800;
  var st = {on: false, pos: 0, at: 0};
  try { st = Object.assign(st, JSON.parse(localStorage.getItem(KEY) || "{}")); } catch (e) {}
  var a = new Audio(); a.loop = true; a.preload = "none"; a.src = SRC; a.volume = 0;
  var btn = document.createElement("button");
  btn.type = "button"; btn.className = "bgm-btn";
  var nav = document.querySelector("header.top nav");
  if (nav) { btn.classList.add("head"); nav.appendChild(btn); } else { document.body.appendChild(btn); }

  function save() {
    try { localStorage.setItem(KEY, JSON.stringify({on: st.on, pos: a.currentTime || st.pos, at: Date.now()})); } catch (e) {}
  }
  function paint(playing) {
    btn.setAttribute("aria-pressed", st.on ? "true" : "false");
    btn.textContent = st.on ? (playing ? "♪ BGM ON" : "♪ タップで再生") : "♪ BGM OFF";
    btn.classList.toggle("on", st.on && playing);
  }
  function fade(to, ms, done) {
    var from = a.volume, t0 = performance.now();
    (function step(t) {
      var k = Math.min(1, (t - t0) / ms);
      a.volume = Math.max(0, Math.min(1, from + (to - from) * k));
      if (k < 1) requestAnimationFrame(step); else if (done) done();
    })(t0);
  }
  function start() {
    var seek = function () {
      var d = a.duration || 0;
      if (d && st.pos) { a.currentTime = (st.pos + Math.max(0, (Date.now() - st.at) / 1000)) % d; }
    };
    if (a.readyState >= 1) seek(); else a.addEventListener("loadedmetadata", seek, {once: true});
    return a.play().then(function () { fade(VOL, FADE); paint(true); }, function () { paint(false); return Promise.reject(); });
  }
  function stop() {
    fade(0, 300, function () { a.pause(); save(); });
  }

  btn.addEventListener("click", function (e) {
    e.stopPropagation();
    if (st.on && !a.paused) { st.on = false; stop(); paint(false); }
    else { st.on = true; start().catch(function () {}); }
    save();
  });

  paint(false);
  if (st.on) {
    start().catch(function () {
      // 自動で鳴らせなかったとき(iPhoneなど)は、ページのどこかを最初にタップした瞬間に再開する
      var once = function () { removeEventListener("pointerdown", once, true); if (st.on) start().catch(function () {}); };
      addEventListener("pointerdown", once, true);
    });
  }
  setInterval(function () { if (!a.paused) save(); }, 1000);
  addEventListener("pagehide", function () { if (st.on) save(); });
  document.addEventListener("visibilitychange", function () { if (document.hidden && !a.paused) a.pause(); else if (!document.hidden && st.on) a.play().catch(function () {}); });
})();
