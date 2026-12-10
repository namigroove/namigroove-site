/* 画像のタップ/クリック拡大。<button data-zoom="大きい画像のURL" data-zoom-alt="説明"> を押すと、全画面で表示する(スクロールで見回せる) */
(function () {
  var dlg;
  function open(url, alt, cls) {
    if (!dlg) {
      dlg = document.createElement("dialog");
      dlg.className = "zdlg";
      dlg.setAttribute("aria-label", "拡大表示");
      dlg.innerHTML = '<button type="button" class="zclose">閉じる</button><span class="zload">読み込み中…</span><img class="zimg" alt="" draggable="false">';
      document.body.appendChild(dlg);
      dlg.querySelector(".zclose").addEventListener("click", function () { dlg.close(); });
      dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });
      dlg.addEventListener("close", function () { document.documentElement.style.overflow = ""; });
    }
    var im = dlg.querySelector(".zimg"), ld = dlg.querySelector(".zload");
    dlg.className = "zdlg " + (cls || "");
    ld.hidden = false;
    im.onload = function () { ld.hidden = true; };
    im.alt = alt || "";
    im.src = url;
    document.documentElement.style.overflow = "hidden";
    if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", "");
    dlg.scrollTo(0, 0);
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-zoom]");
    if (b) open(b.getAttribute("data-zoom"), b.getAttribute("data-zoom-alt"), b.getAttribute("data-zoom-class"));
  });
})();
