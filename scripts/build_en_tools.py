#!/usr/bin/env python3
"""辞書のあるツールページを、英語の独立URL(/en/tools/…)として書き出す。

日本語ページ(ビルド済みの out/tools/<名前>/index.html)を読み、nami-i18n.js と i18n/<名前>.js の
辞書で本文・属性・タイトルを置き換えて out/en/tools/<名前>/index.html に置く。
実行時のJSは data-static-en 付きのページでは英語に固定される(辞書にない動的な文もJSが訳す)。

使い方: build_en_tools.py <src> <out>
"""
import html as H, json, os, re, subprocess, sys
src, out = sys.argv[1], sys.argv[2]
HOST = "www.namigroove.com"
TOOLS = ["tuner", "bpmms", "mora", "analyze", "ear", "fingering", "brass", "rhythm",
         "chords", "scales", "audio2mp3", "gifmaker", "imgconv", "vidcompress", "piano", "drums", "jam", "tabmaker", "imgfx", "cooltext", "gold"]   # 辞書のある個別ツール
LIST = "tools"                                                                         # /tools/ 一覧
PAGES = TOOLS + [LIST]
EN_PATH = lambda n: "/en/tools/" if n == LIST else "/en/tools/%s/" % n
JA_PATH = lambda n: "/tools/" if n == LIST else "/tools/%s/" % n
EN_SET = {JA_PATH(n): EN_PATH(n) for n in PAGES}
EN_SET.update({"/": "/en/", "/contact/": "/en/contact/"})

d = json.loads(subprocess.run(["node", os.path.join(src, "scripts", "dump_i18n.js"), src] + PAGES, capture_output=True, text=True, check=True).stdout)
common = d["_common"]
JP = re.compile(r"[぀-ヿ㐀-鿿]")

def make_look(page):
    dic = dict(common); dic.update(d.get(page, {}))
    rx = [
        (re.compile(r"^記譜 (.+)$"), lambda m: "Written " + m[1]),
        (re.compile(r"^(.+)の運指$"), lambda m: "Fingering for " + m[1]),
        (re.compile(r"^実音 (.+)$"), lambda m: "Sounding " + m[1]),
        (re.compile(r"^(\d+)番目$"), lambda m: "No. " + m[1]),
    ]
    def look(t):
        if t in dic: return dic[t]
        for r, f in rx:
            m = r.match(t)
            if m: return f(m)
        return None
    return look

SKIP_TAGS = {"script", "style", "noscript", "code", "pre", "kbd", "textarea", "svg", "canvas"}
VOID = {"meta", "link", "br", "img", "input", "hr", "source", "area", "base", "col", "embed", "param", "track", "wbr", "path", "circle", "rect", "line", "polyline", "polygon", "ellipse", "use", "stop"}
TOK = re.compile(r"(<!--.*?-->|<script\b.*?</script>|<style\b.*?</style>|<[^>]+>)", re.S)
ATTR = re.compile(r'\b(title|placeholder|aria-label|alt)="([^"]*)"')

def translate(text, look):
    stack = []   # (tag, skip)
    res = []
    unk = []
    for tok in TOK.split(text):
        if not tok: continue
        if tok.startswith("<!--") or tok.startswith("<!") :
            res.append(tok); continue
        if tok.startswith("<script") or tok.startswith("<style"):
            res.append(tok); continue
        if tok.startswith("</"):
            name = re.match(r"</\s*([a-zA-Z0-9]+)", tok).group(1).lower()
            for i in range(len(stack) - 1, -1, -1):
                if stack[i][0] == name:
                    del stack[i:]; break
            res.append(tok); continue
        if tok.startswith("<"):
            m = re.match(r"<\s*([a-zA-Z0-9]+)", tok)
            name = m.group(1).lower() if m else ""
            parent_skip = any(s for _, s in stack)
            own_skip = name in SKIP_TAGS or 'translate="no"' in tok or "data-i18n-skip" in tok
            if not (parent_skip or own_skip):
                def rep(am):
                    v = H.unescape(am.group(2)); e = look(v.strip())
                    return '%s="%s"' % (am.group(1), H.escape(e, quote=True)) if e else am.group(0)
                tok = ATTR.sub(rep, tok)
            if name not in VOID and not tok.endswith("/>"):
                stack.append((name, own_skip))
            res.append(tok); continue
        # テキスト
        if any(s for _, s in stack) or not tok.strip():
            res.append(tok); continue
        t = H.unescape(tok).strip()
        e = look(t)
        if e:
            lead = tok[:len(tok) - len(tok.lstrip())]; trail = tok[len(tok.rstrip()):]
            res.append(lead + H.escape(e, quote=False) + trail)
        else:
            res.append(tok)
            if JP.search(t): unk.append(t)
    return "".join(res), unk

def set_meta(t, attr, key, val):
    return re.sub(r'(<meta\s+%s="%s"\s+content=")[^"]*(")' % (attr, re.escape(key)), lambda m: m.group(1) + H.escape(val, quote=True) + m.group(2), t)

sitemap_add = []
report = {}
for n in PAGES:
    p = os.path.join(out, JA_PATH(n).strip("/"), "index.html")
    if not os.path.exists(p):
        print("en-tools: skip (not built)", n); continue
    t = open(p, encoding="utf8").read()
    look = make_look(n)
    if n == LIST:   # 更新履歴は日本語のみ。英語ページには出さない
        t = re.sub(r'<div class="hub-sec" id="updates">.*?</div>\s*<div class="log">.*?\n  </div>\n', "", t, flags=re.S)
    # <title> と meta(日本語のまま辞書で引く。なければ元のまま)
    def tl(m):
        v = H.unescape(m.group(2)); e = look(v.strip())
        return m.group(1) + (H.escape(e, quote=False) if e else m.group(2)) + m.group(3)
    t = re.sub(r"(<title>)(.*?)(</title>)", tl, t, flags=re.S)
    for attr, key in (("name", "description"), ("property", "og:title"), ("property", "og:description"), ("name", "twitter:title"), ("name", "twitter:description")):
        m = re.search(r'<meta\s+%s="%s"\s+content="([^"]*)"' % (attr, re.escape(key)), t)
        if m:
            e = look(H.unescape(m.group(1)).strip())
            if e: t = set_meta(t, attr, key, e)
    body, unk = translate(t, look)
    t = body
    # 言語・URL
    t = t.replace('<html lang="ja"', '<html lang="en" data-static-en="1"', 1)
    ja_url = "https://%s%s" % (HOST, JA_PATH(n)); en_url = "https://%s%s" % (HOST, EN_PATH(n))
    t = t.replace('<link rel="canonical" href="%s">' % ja_url, '<link rel="canonical" href="%s">' % en_url)
    t = t.replace('<meta property="og:url" content="%s">' % ja_url, '<meta property="og:url" content="%s">' % en_url)
    t = re.sub(r'(<link rel="alternate" hreflang="(?:ja|en|x-default)"[^>]*>\s*)+', "", t)
    alt = ('<link rel="alternate" hreflang="ja" href="%s">\n<link rel="alternate" hreflang="en" href="%s">\n<link rel="alternate" hreflang="x-default" href="%s">\n') % (ja_url, en_url, ja_url)
    t = t.replace('<link rel="canonical"', alt + '<link rel="canonical"', 1)
    t = t.replace('property="og:locale" content="ja_JP"', 'property="og:locale" content="en_US"')
    # JSON-LD: 名前・説明を辞書で引き、URLを英語側に
    def jl(m):
        try:
            data = json.loads(m.group(2))
        except Exception:
            return m.group(0)
        def walk(o):
            if isinstance(o, dict):
                for k, v in list(o.items()):
                    if isinstance(v, str):
                        if k in ("name", "description", "text", "headline"):
                            e = look(v.strip())
                            if e: o[k] = e
                        if k in ("url", "item", "@id") and v.startswith(ja_url): o[k] = v.replace(ja_url, en_url)
                        if k == "inLanguage": o[k] = "en"
                    else: walk(v)
            elif isinstance(o, list):
                for x in o: walk(x)
        walk(data)
        return m.group(1) + json.dumps(data, ensure_ascii=False) + m.group(3)
    t = re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)', jl, t, flags=re.S)
    # 内部リンクを英語側へ
    def hl(m):
        u = m.group(2); base, sep, rest = u.partition("#")
        if base in EN_SET: return m.group(1) + EN_SET[base] + (sep + rest if sep else "") + m.group(3)
        return m.group(0)
    t = re.sub(r'(<a\b[^>]*?href=")(/[^"?#]*(?:#[^"]*)?)(")', hl, t)
    # EN/JP 切替: JP へ戻るリンクに(選択を記憶)
    t = re.sub(r'<a href="\?lang=en"[^>]*id="toEN"[^>]*>EN</a>',
               '<a href="%s" class="lang" id="toEN" lang="ja" hreflang="ja" translate="no" title="日本語に戻す" onclick="try{localStorage.setItem(\'nami-lang\',\'ja\')}catch(e){}">JP</a>' % JA_PATH(n), t)
    t = re.sub(r'<a href="/en/tools/(?:[a-z0-9]+/)?"[^>]*id="toEN"[^>]*>EN</a>', '<a href="%s" class="lang" id="toEN" lang="ja" hreflang="ja" translate="no" title="日本語に戻す" onclick="try{localStorage.setItem(\'nami-lang\',\'ja\')}catch(e){}">JP</a>' % JA_PATH(n), t)
    dest = os.path.join(out, EN_PATH(n).strip("/"), "index.html")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, "w", encoding="utf8").write(t)
    sitemap_add.append(en_url)
    report[n] = sorted(set(unk))
    print("en-tools: %-9s残りの日本語 %d 文" % (n, len(report[n])))

# 日本語側にもhreflangを入れ直した上で、サイトマップにEN側を足す
sm = os.path.join(out, "sitemap-pages.xml")
if os.path.exists(sm):
    s = open(sm, encoding="utf8").read()
    add = "".join("  <url><loc>%s</loc></url>\n" % u for u in sitemap_add if u not in s)
    open(sm, "w", encoding="utf8").write(s.replace("</urlset>", add + "</urlset>"))
json.dump(report, open(os.path.join(out, "..", "en-tools-unknown.json") if os.environ.get("EN_REPORT") else os.devnull, "w"), ensure_ascii=False, indent=1)
