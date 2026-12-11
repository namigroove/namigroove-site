/* 画像のタップ/クリック拡大。<button data-zoom="大きい画像のURL" data-zoom-alt="説明"> を押すと全画面で表示する。
   ・最初は画像全体が画面に収まる大きさ(スマホは左右いっぱい)。それより小さくはしない
   ・スマホ: 2本指のピンチで拡大縮小、1本指でなぞって移動、ダブルタップで2.5倍/全体
   ・PC: ホイールで拡大縮小、ドラッグで移動、ダブルクリックで2.5倍/全体、左下の「−」「全体」「＋」ボタン */
(function () {
  var dlg, im, vw = 0, vh = 0, ih = 0, minS = 1, s = 1, x = 0, y = 0, MAX = 6, ptrs = {}, last = null, pinch = null, lastTap = 0;
  function fit() {
    vw = document.documentElement.clientWidth; vh = innerHeight;
    ih = im.naturalWidth ? (im.naturalHeight / im.naturalWidth) * vw : vh;
    minS = Math.min(1, vh / ih);
  }
  function clamp() {
    var W = vw * s, H = ih * s;
    x = W <= vw ? (vw - W) / 2 : Math.min(0, Math.max(vw - W, x));
    y = H <= vh ? (vh - H) / 2 : Math.min(0, Math.max(vh - H, y));
  }
  function canPan() { return vw * s > vw + 0.5 || ih * s > vh + 0.5; }
  function draw() { clamp(); im.style.transform = "translate(" + x + "px," + y + "px) scale(" + s + ")"; dlg.classList.toggle("pan", canPan()); }
  function zoomAt(px, py, ns) {
    ns = Math.max(minS, Math.min(MAX, ns));
    var lx = (px - x) / s, ly = (py - y) / s;
    s = ns; x = px - lx * s; y = py - ly * s; draw();
  }
  function reset() { fit(); s = minS; x = 0; y = 0; draw(); }
  function open(url, alt, cls) {
    if (!dlg) {
      dlg = document.createElement("dialog");
      dlg.className = "zdlg";
      dlg.setAttribute("aria-label", "拡大表示");
      var fine = window.matchMedia && matchMedia("(pointer:fine)").matches;
      dlg.innerHTML = '<button type="button" class="zclose">閉じる</button><span class="zload">読み込み中…</span><img class="zimg" alt="" draggable="false">' +
        '<div class="zbar"><button type="button" data-a="out" aria-label="縮小">−</button><button type="button" data-a="fit">全体</button><button type="button" data-a="in" aria-label="拡大">＋</button></div>' +
        '<p class="zhelp">' + (fine ? "ドラッグで移動　ホイールで拡大縮小　ダブルクリックで拡大" : "2本指で拡大縮小　ドラッグで移動　ダブルタップで拡大") + '</p>';
      document.body.appendChild(dlg);
      im = dlg.querySelector(".zimg");
      dlg.querySelector(".zclose").addEventListener("click", function () { dlg.close(); });
      dlg.querySelector(".zbar").addEventListener("click", function (e) {
        var b = e.target.closest("button"); if (!b) return;
        var a = b.getAttribute("data-a");
        if (a === "fit") reset(); else zoomAt(vw / 2, vh / 2, s * (a === "in" ? 1.5 : 1 / 1.5));
      });
      dlg.addEventListener("close", function () { document.documentElement.style.overflow = ""; ptrs = {}; pinch = null; last = null; });
      dlg.addEventListener("pointerdown", function (e) {
        if (e.target.closest(".zclose") || e.target.closest(".zbar")) return;
        ptrs[e.pointerId] = {x: e.clientX, y: e.clientY};
        try { dlg.setPointerCapture(e.pointerId); } catch (err) {}
        dlg.classList.add("drag");
        var ids = Object.keys(ptrs);
        if (ids.length === 2) {
          var a = ptrs[ids[0]], b = ptrs[ids[1]];
          pinch = {d: Math.hypot(a.x - b.x, a.y - b.y), s: s};
          lastTap = 0;
        } else {
          last = {x: e.clientX, y: e.clientY};
          var now = Date.now();
          if (now - lastTap < 300) {
            lastTap = 0;
            if (s > minS * 1.05) reset(); else zoomAt(e.clientX, e.clientY, 2.5);
          } else lastTap = now;
        }
      });
      dlg.addEventListener("pointermove", function (e) {
        if (!ptrs[e.pointerId]) return;
        ptrs[e.pointerId] = {x: e.clientX, y: e.clientY};
        var ids = Object.keys(ptrs);
        if (ids.length >= 2 && pinch) {
          var a = ptrs[ids[0]], b = ptrs[ids[1]];
          var d = Math.hypot(a.x - b.x, a.y - b.y);
          zoomAt((a.x + b.x) / 2, (a.y + b.y) / 2, pinch.s * d / pinch.d);
        } else if (ids.length === 1 && last && canPan()) {
          x += e.clientX - last.x; y += e.clientY - last.y; last = {x: e.clientX, y: e.clientY}; draw();
        }
      });
      function up(e) {
        delete ptrs[e.pointerId];
        pinch = null;
        var k = Object.keys(ptrs);
        if (k.length === 0) { last = null; dlg.classList.remove("drag"); }
        else last = {x: ptrs[k[0]].x, y: ptrs[k[0]].y};
      }
      dlg.addEventListener("pointerup", up);
      dlg.addEventListener("pointercancel", up);
      dlg.addEventListener("wheel", function (e) {
        e.preventDefault();
        zoomAt(e.clientX, e.clientY, s * Math.exp(-e.deltaY / (e.ctrlKey ? 100 : 400)));
      }, {passive: false});
      addEventListener("resize", function () { if (dlg && dlg.open) { var r = s; fit(); s = Math.max(minS, r); draw(); } });
    }
    var ld = dlg.querySelector(".zload");
    dlg.className = "zdlg " + (cls || "");
    ld.hidden = false;
    im.onload = function () { ld.hidden = true; reset(); };
    im.alt = alt || "";
    im.src = url;
    document.documentElement.style.overflow = "hidden";
    if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", "");
    reset();
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-zoom]");
    if (b) open(b.getAttribute("data-zoom"), b.getAttribute("data-zoom-alt"), b.getAttribute("data-zoom-class"));
  });
})();
/* ドット絵の踊り: まず静止画を出し、読み込みが終わったらGIFに差し替える(data-gif を持つ画像) */
(function () {
  function swap() {
    document.querySelectorAll("img[data-gif]").forEach(function (im) {
      var pre = new Image();
      pre.onload = function () { im.src = im.getAttribute("data-gif"); };
      pre.src = im.getAttribute("data-gif");
    });
  }
  if (document.readyState === "complete") swap(); else addEventListener("load", swap);
})();
/* ドット絵の大きさ: 元の絵は96×96マス。表示は「画面の物理ピクセルでちょうど整数倍」になる大きさに合わせる
   (中途半端な倍率だと、マスの大きさがばらついてガタガタに見えるため)。 */
(function () {
  function fitDots() {
    var box = document.querySelector(".stage.dots");
    if (!box) return;
    var imgs = box.querySelectorAll("img");
    if (!imgs.length) return;
    var dpr = window.devicePixelRatio || 1;
    var avail = (box.clientWidth - 12 * (imgs.length - 1)) / imgs.length;
    var n = Math.max(1, Math.floor(Math.min(avail, 192) * dpr / 96));
    var w = (n * 96 / dpr) + "px";
    imgs.forEach(function (im) { im.style.width = w; });
  }
  fitDots();
  addEventListener("resize", fitDots);
  addEventListener("load", fitDots);
})();
