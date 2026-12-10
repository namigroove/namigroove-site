#!/usr/bin/env python3
"""静的ページを、WordPressが出していたURL(/tools/ など)と同じ場所に並べる。

  python3 scripts/build_pages.py <リポジトリのルート> <出力先>

- 各HTMLの <link rel="canonical"> のパスに index.html として置く(例: ear.html → /tools/ear/)
- 元のファイル(ear.html など)も、そのまま残す(古いリンクが切れない)
- ページ内の相対リンクを、新しいURLに直す
- namigroove.github.io の絶対URLを、サイト内の絶対パスに直す
"""
import os, re, shutil, sys
from urllib.parse import urlparse

src, out = sys.argv[1], sys.argv[2]
# ---- 謎解き『ヤミーミステリー』の公開スイッチ(ここ1か所だけ) ----------------------------
# False(いま): 謎解きの入口ページ(yummymystery.html)は noindex、sitemap-pages.xml に載せず、
#              Works一覧・トップの入口リンク(data-yummy-launch を付けた要素)はビルド結果から取り除く。
# True(2月の公開日): 入口ページは検索に出る・sitemapに載る、入口リンクも表示される。
# 公開するときは True にして main に push する(GitHub Actions が再ビルドする)。
# ②〜⑤の結果ページ(yummy-2〜5.html)は、このスイッチに関係なく、いつも noindex・sitemap対象外。
YUMMY_PUBLIC = False
YUMMY_ENTRY = "yummymystery.html"

SKIP = {".git", ".github", "scripts", "node_modules", "__pycache__", "blog"}
GH = "https://namigroove.github.io/namigroove-site/"
HOST = "www.namigroove.com"

# 1) 全部コピー
for dp, dns, fns in os.walk(src):
    dns[:] = [d for d in dns if d not in SKIP]
    for fn in fns:
        s = os.path.join(dp, fn)
        d = os.path.join(out, os.path.relpath(s, src))
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(s, d)

# 謎解きのページは、元のファイル名(yummy-4.html など)のままでは出さない(場所を推測されないように)
for fn in os.listdir(out):
    if fn.startswith("yummy") and fn.endswith(".html"):
        os.remove(os.path.join(out, fn))

# 2) ページ → 新しいパス
pages = {}
for fn in sorted(os.listdir(src)):
    if not fn.endswith(".html"):
        continue
    t = open(os.path.join(src, fn), encoding="utf8").read()
    m = re.search(r'<link rel="canonical" href="([^"]+)"', t)
    if not m:
        continue
    u = urlparse(m.group(1))
    if u.netloc != HOST:
        continue
    pages[fn] = u.path
# works.html と profile.html は同じ /works/ を指す。works.html を優先
if "profile.html" in pages and "works.html" in pages and pages["profile.html"] == pages["works.html"]:
    del pages["profile.html"]

ROOT_DIRS = ("img/", "data/", "fonts/", "audio/", "i18n/")

ABS = "https://" + HOST + "/"

def fix(text, is_page):
    if is_page:
        # SNSの共有画像(og:image / twitter:image)と構造化データの画像は、絶対URLでないと読まれない。
        # 先に絶対URLにしておいて、残りの github.io を "/" に直す
        text = re.sub(r'((?:og:image|twitter:image)"[^>]*?content=")' + re.escape(GH), r"\1" + ABS, text)
        text = re.sub(r'("(?:image|logo|thumbnailUrl|contentUrl)":")' + re.escape(GH), r"\1" + ABS, text)
    text = text.replace(GH, "/")
    if not is_page:
        return text
    # 他ページへのリンク: "tools.html#x" → "/tools/#x"
    def link(m):
        q, name, tail = m.group(1), m.group(2), m.group(3)
        if name + ".html" in pages:
            p = pages[name + ".html"]
            return f'{q}{p}{tail}'
        return m.group(0)
    text = re.sub(r'''(["'])([a-z0-9\-]+)\.html((?:[#?][^"']*)?)(?=["'])''', lambda m: link(m) if re.match(r"^[a-z0-9\-]+$", m.group(2)) else m.group(0), text)
    # index.html も "/" に
    text = re.sub(r'''(["'])index\.html((?:[#?][^"']*)?)(?=["'])''', lambda m: f'{m.group(1)}/{m.group(2)}', text)
    # 相対の資源: "img/..." → "/img/..."(href/src/fetch/url(...))
    for d in ROOT_DIRS:
        text = re.sub(r'''(["'(])''' + re.escape(d), lambda m, d=d: f'{m.group(1)}/{d}', text)
    # manifest / sw などの相対名
    text = re.sub(r'''(["'])((?:manifest[\w\-]*\.webmanifest|sw\.js|nami-[\w\-]+\.js|favs\.js))''', r'\1/\2', text)
    return text

for fn, p in pages.items():
    t = open(os.path.join(src, fn), encoding="utf8").read()
    t = fix(t, True)
    dest = os.path.join(out, p.strip("/"), "index.html") if p != "/" else os.path.join(out, "index.html")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, "w", encoding="utf8").write(t)

# 2.5) 謎解きの公開スイッチ。入口ページの robots と、入口リンクの取り除き
def strip_launch(text):
    """data-yummy-launch を付けた要素を、入れ子のタグも数えて丸ごと取り除く"""
    while True:
        m = re.search(r'<([a-zA-Z0-9]+)\b[^>]*\sdata-yummy-launch\b[^>]*>', text)
        if not m:
            return text
        pat = re.compile(r'<(/?)%s\b[^>]*>' % m.group(1))
        depth = 1
        for mm in pat.finditer(text, m.end()):
            depth += -1 if mm.group(1) else 1
            if depth == 0:
                text = text[:m.start()] + text[mm.end():]
                break
        else:
            raise SystemExit("data-yummy-launch の閉じタグが見つかりません")

for dp, _, fns in os.walk(out):
    for fn in fns:
        if not fn.endswith(".html"):
            continue
        f = os.path.join(dp, fn)
        t = open(f, encoding="utf8").read()
        n = t
        if "<!--yummy-robots-->" in n:
            n = n.replace("<!--yummy-robots-->", "" if YUMMY_PUBLIC else '<meta name="robots" content="noindex,nofollow">')
        if not YUMMY_PUBLIC and "data-yummy-launch" in n:
            n = strip_launch(n)
        if n != t:
            open(f, "w", encoding="utf8").write(n)

# 3) js / webmanifest / json の中の github.io も直す
for dp, _, fns in os.walk(out):
    for fn in fns:
        if fn.endswith((".js", ".webmanifest", ".json", ".css")):
            f = os.path.join(dp, fn)
            try:
                t = open(f, encoding="utf8").read()
            except Exception:
                continue
            if GH in t:
                open(f, "w", encoding="utf8").write(t.replace(GH, "/"))

# 4) sitemap-pages.xml と robots.txt(静的ページ用。記事のsitemap.xmlは Hugo が出す)
import subprocess
from xml.sax.saxutils import escape
SITE = "https://" + HOST
urls = []
for fn, p in sorted(pages.items(), key=lambda kv: kv[1]):
    t = open(os.path.join(src, fn), encoding="utf8").read()
    if re.search(r'<meta name="robots" content="[^"]*noindex', t):
        continue
    if fn == YUMMY_ENTRY and not YUMMY_PUBLIC:
        continue
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', t).group(1)
    try:
        d = subprocess.run(["git", "-C", src, "log", "-1", "--format=%cs", "--", fn], capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception:
        d = ""
    urls.append((canon, d))
sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
for loc, d in urls:
    sm += "  <url><loc>%s</loc>%s</url>\n" % (escape(loc), "<lastmod>%s</lastmod>" % d if d else "")
sm += "</urlset>\n"
open(os.path.join(out, "sitemap-pages.xml"), "w", encoding="utf8").write(sm)
if not os.path.exists(os.path.join(out, "robots.txt")):
    open(os.path.join(out, "robots.txt"), "w", encoding="utf8").write(
        "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\nSitemap: %s/sitemap-pages.xml\n" % (SITE, SITE))
print("sitemap-pages:", len(urls))

# 5) JSで描画している一覧(トップ・英語トップ・Worksの代表作)を、最初からHTMLにも入れておく。
#    検索エンジンが実行を待たなくても読める。JSは読み込み後に同じ内容で置き換える
import json, html as _html
def _e(x): return _html.escape(str(x), quote=True)
def _i32(n):
    n &= 0xFFFFFFFF
    return n - (1 << 32) if n & 0x80000000 else n
def _jsmod(a, b):
    r = abs(a) % b
    return -r if a < 0 else r
def _jacket_bg(s):
    h = 0
    for c in s:
        h = (h * 31 + ord(c)) & 0xFFFFFFFF
    a = [214, 220, 226, 232, 206, 16][h % 6]
    hs = _i32(h)
    b = (a + 14 + _jsmod(hs >> 3, 30)) % 360
    return ("radial-gradient(circle at %d%% %d%%, hsl(%d 70%% 62%% / .9), transparent 60%%), "
            "linear-gradient(%ddeg, hsl(%d 55%% 38%%), hsl(%d 60%% 50%%))") % (
            20 + h % 60, 20 + ((hs >> 5) % 50 if (hs >> 5) >= 0 else _jsmod(hs >> 5, 50)), b, _jsmod(hs >> 7, 360), a, b)
def _load(name):
    try:
        return json.load(open(os.path.join(src, "data", name), encoding="utf8"))
    except Exception:
        return None
def _fill(path, marker, content):
    if not os.path.exists(path):
        print("prerender: skip (no file)", path); return
    t = open(path, encoding="utf8").read()
    if marker not in t:
        print("prerender: skip (marker not found)", path, marker); return
    open(path, "w", encoding="utf8").write(t.replace(marker, marker[:-6] + content + "</div>", 1))
cr = _load("credits.json")
xp = _load("x-posts.json")
if cr:
    L = sorted([dict(c, _i=i) for i, c in enumerate(cr["credits"])], key=lambda c: (0 if c.get("pin") else 1, c["_i"]))
    def credit(c, en):
        cl = (c.get("client_en") if en else None) or c["client"]
        ro = (c.get("role_en") if en else None) or c.get("role", "")
        tag = ('a href="%s"' % _e(c["u"])) if c.get("u") else "div"
        end = "a" if c.get("u") else "div"
        img = '<img src="%s" alt="%s" loading="lazy" onerror="this.remove()">' % (_e(c["img"]), _e(c["t"])) if c.get("img") else ""
        return ('<%s class="credit"><div class="c-thumb" style="background:%s"><b>%s</b>%s<span class="c-year">%s</span></div>'
                '<span class="c-client">%s</span><span class="c-title">%s</span><span class="c-role">%s</span></%s>') % (
                tag, _e(_jacket_bg(c["client"] + c["t"])), _e(cl), img, c["y"], _e(cl), _e(c["t"]), _e(ro), end)
    _fill(os.path.join(out, "index.html"), '<div class="credits" id="creditList"></div>', "".join(credit(c, False) for c in L))
    _fill(os.path.join(out, "en", "index.html"), '<div class="credits" id="creditList"></div>', "".join(credit(c, True) for c in L))
    def pick(c):
        by = c["client"] + (" / " + c["role"] if c.get("role") else "")
        a = ('a href="%s"' % _e(c["u"])) if c.get("u") else "div"
        end = "a" if c.get("u") else "div"
        img = '<img src="%s" alt="%s ジャケット" loading="lazy" onerror="this.remove()">' % (_e(c["img"]), _e(c["t"])) if c.get("img") else ""
        return ('<%s class="work"><div class="jacket" style="background:%s"><b>%s</b>%s<i>WORKS</i></div><div class="w-title">%s</div>'
                '<div class="w-meta"><span class="yr">%s</span><span>%s</span></div></%s>') % (
                a, _e(_jacket_bg(c["t"])), _e(c["t"]), img, _e(c["t"]), c["y"], _e(by), end)
    _fill(os.path.join(out, "works", "index.html"), '<div class="grid" id="workGrid"></div>', "".join(pick(c) for c in L[:12]))
if xp:
    posts = sorted(xp["posts"], key=lambda p: p["date"], reverse=True)
    def note(p, en):
        lab = ({"notice": "mochinfo", "release": "New release", "event": "Appearances"} if en else {"notice": "₺ƾらせ", "release": "新曲", "event": "出現情報"}).get(p["type"], "")
        txt = p.get("en") if en else p["text"]
        return ('<a class="note k-%s" href="https://x.com/namigroove/status/%s" target="_blank" rel="noopener"><span class="tag" translate="no">%s · X</span>'
                '<h3>%s</h3><time datetime="%s">%s</time></a>') % (_e(p["type"]), _e(p["id"]), _e(lab), _e(txt), _e(p["date"]), _e(p["date"].replace("-", ".")))
    _fill(os.path.join(out, "index.html"), '<div class="notes" id="noteList"></div>', "".join(note(p, False) for p in posts[:6]))
    _fill(os.path.join(out, "en", "index.html"), '<div class="notes" id="noteList"></div>', "".join(note(p, True) for p in [q for q in posts if q.get("en")][:6]))

print("pages:", len(pages))
for fn, p in pages.items():
    print(f"  {fn:16s} -> {p}")

# 6) 辞書のあるツールを、英語の独立URL(/en/tools/…)としても書き出す(node が要る)
try:
    subprocess.run([sys.executable, os.path.join(src, "scripts", "build_en_tools.py"), src, out], check=True)
except Exception as e:
    print("en-tools: スキップ(", e, ")")

