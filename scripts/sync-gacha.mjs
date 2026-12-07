// 動画ガチャ(data/videos.json)を、YouTubeのフィードで更新するスクリプト
//  - 新しい動画を足す(ショートかどうかはリンクの /shorts/ で見分ける)
//  - フィードに載っている動画(新しい順に約15本)の再生数を最新にする
// 使い方: node scripts/sync-gacha.mjs            (YouTubeから取得)
//         node scripts/sync-gacha.mjs feed.xml   (保存済みフィードで試す)
// フィードに出ない古い動画の再生数は、手で data/videos.json を直すと反映されます。
import { readFileSync, writeFileSync } from "node:fs";

const CHANNEL_ID = "UCggV1GgBVYxT4NGpt2VYyMQ"; // @namigroove
const FEED_URL = `https://www.youtube.com/feeds/videos.xml?channel_id=${CHANNEL_ID}`;
const PATH = new URL("../data/videos.json", import.meta.url);

const xml = process.argv[2] ? readFileSync(process.argv[2], "utf8") : await fetchFeed();

async function fetchFeed() {
  for (let i = 0; i < 3; i++) {
    const r = await fetch(FEED_URL).catch(() => null);
    if (r && r.ok) return r.text();
    console.log(`YouTubeフィードの取得に失敗 (${r ? r.status : "通信エラー"})、再試行します`);
    await new Promise((ok) => setTimeout(ok, 5000));
  }
  console.log("YouTubeフィードを取得できなかったので、今回はスキップします");
  process.exit(0);
}

const decode = (s) => s.replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'");
const pick = (b, re) => (b.match(re) || [])[1];
// タイトル末尾のハッシュタグは外す(表示用)
const clean = (t) => t.replace(/\s+#\S+/g, "").replace(/\s+/g, " ").trim();

const feed = [...xml.matchAll(/<entry>([\s\S]*?)<\/entry>/g)].map(([, e]) => ({
  id: pick(e, /<yt:videoId>([^<]+)<\/yt:videoId>/),
  t: clean(decode(pick(e, /<title>([^<]*)<\/title>/) || "")),
  d: (pick(e, /<published>([^<]+)<\/published>/) || "").slice(0, 10),
  v: +(pick(e, /<media:statistics views="(\d+)"/) || 0),
  sh: /\/shorts\//.test(pick(e, /<link rel="alternate" href="([^"]+)"/) || "") ? 1 : 0,
})).filter((x) => x.id);

const data = JSON.parse(readFileSync(PATH, "utf8"));
const byId = new Map(data.videos.map((v) => [v.id, v]));
let added = 0, updated = 0;
for (const f of feed) {
  const v = byId.get(f.id);
  if (!v) {
    if (!f.t) continue;
    const nv = { id: f.id, t: f.t, v: f.v, d: f.d, s: 0, sh: f.sh };
    data.videos.push(nv); byId.set(f.id, nv); added++;
    console.log("追加:", f.t);
  } else if (f.v && f.v !== v.v) { v.v = f.v; updated++; }
}
if (!added && !updated) { console.log("変更なし"); process.exit(0); }
data.videos.sort((a, b) => (b.d > a.d ? 1 : b.d < a.d ? -1 : 0));
data.updated = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
const out = `{"updated":"${data.updated}",\n"note":${JSON.stringify(data.note)},\n"videos":[\n` +
  data.videos.map((v) => JSON.stringify(v)).join(",\n") + "\n]}\n";
writeFileSync(PATH, out);
console.log(`動画ガチャ: 追加 ${added} 本 / 再生数を更新 ${updated} 本`);
