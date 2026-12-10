#!/usr/bin/env python3
"""謎解き(yummymystery.html)の判定用ハッシュを作る。

答えの平文リストは、このリポジトリに置かない。手元の scripts/yummy_variants.local.json
(.gitignore 済み)に次の形で書いて、実行する。

  {"correct": ["...", ...], "close": ["...", ...], "dest": "④のスラッグ(12文字)"}

  python3 scripts/yummy_hashes.py            # scripts/yummy_hashes.out.js に書き出す(これも .gitignore 済み)

各語は「正規化後」の形で書く(NFKC → ひらがなをカタカナに → 空白除去 → 小文字。yummymystery.html の norm() と同じ)。
出てきた const を yummymystery.html の <script> の先頭に貼る。ソルトは初回に作って local.json に保存し、以後は使い回す。
"""
import hashlib, json, os, secrets, sys, unicodedata

here = os.path.dirname(os.path.abspath(__file__))
src = os.path.join(here, "yummy_variants.local.json")
cfg = json.load(open(src, encoding="utf8"))

def norm(s):
    s = unicodedata.normalize("NFKC", s)
    s = "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in s)
    return "".join(s.split()).lower()

if "salt" not in cfg:
    cfg["salt"] = secrets.token_hex(8)
    cfg["salt3"] = secrets.token_hex(8)
    json.dump(cfg, open(src, "w", encoding="utf8"), ensure_ascii=False, indent=1)

def sha(s):
    return hashlib.sha256(s.encode("utf8")).hexdigest()

correct = sorted({norm(v) for v in cfg["correct"]})
close = sorted({norm(v) for v in cfg["close"]})
dest = cfg["dest"].encode()
assert len(dest) == 12

def enc(v):
    k = bytes.fromhex(sha(cfg["salt3"] + v))
    return bytes(a ^ b for a, b in zip(dest, k)).hex()

C = [{"h": sha(cfg["salt"] + v), "c": enc(v)} for v in correct]
X = [sha(cfg["salt"] + v) for v in close]
L = [len(v) for v in correct + close]
out = ("const S1=%s,S3=%s,MINL=%d,MAXL=%d;\nconst OK=%s;\nconst NEAR=%s;\n" % (
    json.dumps(cfg["salt"]), json.dumps(cfg["salt3"]), min(L), max(L),
    json.dumps(C, separators=(",", ":")), json.dumps(X, separators=(",", ":"))))
open(os.path.join(here, "yummy_hashes.out.js"), "w", encoding="utf8").write(out)
print(out)
