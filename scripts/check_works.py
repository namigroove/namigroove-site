"""data/works.json の中身を確かめる。問題があれば一覧を出して exit 1。

使い方: python3 scripts/check_works.py [data/works.json のパス]
"""
import datetime
import json
import re
import sys
from pathlib import Path

PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "data" / "works.json"
TYPES = {"original", "provide", "perform", "remix", "join"}
REQUIRED = ("title", "type", "year", "url")  # "by" は空でもよい(リミックスなど)
YT_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")

errors = []
text = PATH.read_text(encoding="utf-8")

try:
    data = json.loads(text)
except json.JSONDecodeError as e:
    sys.exit(f"works.json がJSONとして読めません: {e.lineno}行目 {e.msg}")

if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(data.get("updated", ""))):
    errors.append('"updated" は YYYY-MM-DD の形にしてください')

works = data.get("works")
if not isinstance(works, list) or not works:
    sys.exit('"works" が空か、リストになっていません')

# 1作品=1行のルール(sync-youtube.mjs もこの形で書き出す)
lines = [l for l in text.splitlines() if l.startswith("  {")]
if len(lines) != len(works):
    errors.append(f"1作品を1行で書いてください(作品 {len(works)} 件に対し、作品の行が {len(lines)} 行)")

this_year = datetime.date.today().year
seen_yt = {}
for i, w in enumerate(works, 1):
    name = f'{i}件目「{w.get("title", "?")}」'
    for key in REQUIRED:
        if w.get(key) in (None, ""):
            errors.append(f'{name}: "{key}" がありません')
    if not isinstance(w.get("by"), str):
        errors.append(f'{name}: "by" は文字列にしてください(空でもよい)')
    if w.get("type") not in TYPES:
        errors.append(f'{name}: "type" は {sorted(TYPES)} のどれかにしてください(今: {w.get("type")!r})')
    year = w.get("year")
    if not isinstance(year, int) or not 2000 <= year <= this_year + 1:
        errors.append(f'{name}: "year" は数字の年にしてください(今: {year!r})')
    for key in ("url", "img"):
        if key in w and not str(w[key]).startswith("https://"):
            errors.append(f'{name}: "{key}" は https:// で始めてください')
    yt = w.get("yt")
    if yt is not None:
        if not YT_ID.match(str(yt)):
            errors.append(f'{name}: "yt" はYouTubeの動画ID(11文字)にしてください(今: {yt!r})')
        elif yt in seen_yt:
            errors.append(f'{name}: 同じ動画({yt})が {seen_yt[yt]}件目にもあります')
        else:
            seen_yt[yt] = i

if errors:
    print("works.json の確認で問題が見つかりました:")
    print("\n".join(f"- {e}" for e in errors))
    sys.exit(1)
print(f"works.json OK({len(works)}件)")
