/* 「Xでポストしてシェア」ボタンの隣に、LINE・コピー(・その他のアプリ)を足す。
   投稿文とURLは、Xボタンのリンクから読み取る(文面を1か所で管理するため)。 */
(function () {
  var x = document.querySelector("a.btn.x");
  if (!x) return;
  var u = new URL(x.href), text = u.searchParams.get("text") || "", url = u.searchParams.get("url") || location.href;
  var full = text + "\n" + url;
  var made = [];
  function mk(label, cls, fn) {
    var b = document.createElement("button"); b.type = "button"; b.className = "btn sub " + cls; b.textContent = label;
    b.addEventListener("click", fn); made.push(b); return b;
  }
  var line = document.createElement("a");
  line.className = "btn sub line"; line.target = "_blank"; line.rel = "noopener";
  line.href = "https://line.me/R/share?text=" + encodeURIComponent(full); line.textContent = "LINEで送る";
  made.push(line);
  var cp = mk("文面をコピー", "copy", function () {
    var done = function () { cp.textContent = "コピーしました"; setTimeout(function () { cp.textContent = "文面をコピー"; }, 2000); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(full).then(done, function () { window.prompt("コピーしてください", full); });
    else window.prompt("コピーしてください", full);
  });
  if (navigator.share) mk("ほかのアプリで共有", "more", function () { navigator.share({text: text, url: url}).catch(function () {}); });
  var prev = x; made.forEach(function (el) { prev.insertAdjacentElement("afterend", el); prev = el; });
})();
