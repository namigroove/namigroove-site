/* ④⑤のシェア。3つの道:
   1) Xで結果をシェア(Xボタン本体。文面とURLはこのリンクから読み取る)
   2) ほかのアプリで結果をシェア(OSの共有メニュー。出せない環境では、LINE/コピーの小窓)
   3) 友達に謎をシェア(謎解きの入口①だけを紹介。結果や答えは含めない) */
(function () {
  var x = document.querySelector("a.btn.x");
  if (!x) return;
  var u = new URL(x.href), resultText = u.searchParams.get("text") || "", url = u.searchParams.get("url") || location.href;
  var friendText = "『ヤミーミステリー』の謎解きに挑戦！ヤミヤミレストランの場所をつきとめられるかな？ #ヤミーミステリー";
  var dlg;

  function copy(full, btn) {
    var done = function () { var o = btn.textContent; btn.textContent = "コピーしました"; setTimeout(function () { btn.textContent = o; }, 2000); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(full).then(done, function () { window.prompt("コピーしてください", full); });
    else window.prompt("コピーしてください", full);
  }
  function panel(title, text) {
    var full = text + "\n" + url;
    if (!dlg) {
      dlg = document.createElement("dialog"); dlg.className = "sdlg"; dlg.setAttribute("aria-label", "シェア");
      document.body.appendChild(dlg);
      dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });
    }
    dlg.innerHTML = "";
    var h = document.createElement("p"); h.className = "msg"; h.textContent = title; dlg.appendChild(h);
    var box = document.createElement("p"); box.className = "sbox"; box.textContent = full; dlg.appendChild(box);
    var row = document.createElement("div"); row.className = "row"; dlg.appendChild(row);
    var line = document.createElement("a"); line.className = "btn sub line"; line.target = "_blank"; line.rel = "noopener";
    line.href = "https://line.me/R/share?text=" + encodeURIComponent(full); line.textContent = "LINEで送る"; row.appendChild(line);
    var cp = document.createElement("button"); cp.type = "button"; cp.className = "btn sub"; cp.textContent = "文面をコピー";
    cp.addEventListener("click", function () { copy(full, cp); }); row.appendChild(cp);
    if (navigator.share) {
      var more = document.createElement("button"); more.type = "button"; more.className = "btn sub"; more.textContent = "ほかのアプリを選ぶ";
      more.addEventListener("click", function () { navigator.share({text: text, url: url}).catch(function () {}); }); row.appendChild(more);
    }
    var cl = document.createElement("button"); cl.type = "button"; cl.className = "btn sub"; cl.textContent = "閉じる";
    cl.addEventListener("click", function () { dlg.close(); }); row.appendChild(cl);
    dlg.showModal();
  }
  function share(title, text) { panel(title, text); }
  function mk(label, fn) {
    var b = document.createElement("button"); b.type = "button"; b.className = "btn sub"; b.textContent = label;
    b.addEventListener("click", fn); return b;
  }
  var b1 = mk("ほかのアプリで結果をシェア", function () { share("結果をシェア", resultText); });
  var b2 = mk("友達に謎をシェア", function () { share("友達に謎をシェア", friendText); });
  x.insertAdjacentElement("afterend", b1); b1.insertAdjacentElement("afterend", b2);
})();
