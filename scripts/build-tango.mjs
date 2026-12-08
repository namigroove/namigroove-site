// 単語ガチャの辞書(CSV: 単語,レベル,除外)を、お題ガチャ用の data/tango-words.json に変換する
// 使い方: node scripts/build-tango.mjs words.csv
import { readFileSync, writeFileSync } from "node:fs";
const text = readFileSync(process.argv[2], "utf8").replace(/^﻿/, "");
function cells(line) {
  const out = []; let i = 0;
  for (;;) {
    if (line[i] === '"') {
      let s = ""; i++;
      while (i < line.length) { if (line[i] === '"') { if (line[i + 1] === '"') { s += '"'; i += 2; continue; } i++; break; } s += line[i++]; }
      out.push(s); const j = line.indexOf(",", i); if (j === -1) return out; i = j + 1;
    } else {
      const j = line.indexOf(",", i); if (j === -1) { out.push(line.slice(i)); return out; }
      out.push(line.slice(i, j)); i = j + 1;
    }
  }
}
const words = { 1: [], 2: [], 3: [], 4: [], 5: [] }, seen = new Set();
for (const line of text.split(/\r?\n/)) {
  if (!line) continue;
  const [w = "", lv = "", ex = ""] = cells(line).map((x) => x.trim());
  if (!w || ex === "1" || !words[lv] || seen.has(w)) continue;
  seen.add(w); words[lv].push(w);
}
const updated = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
writeFileSync(new URL("../data/tango-words.json", import.meta.url),
  `{"updated":"${updated}","note":"ランダム単語ガチャ(tango-gacha.com)の辞書。Lv1=基礎語〜Lv5=高度語",\n"words":{\n` +
  Object.entries(words).map(([k, v]) => `"${k}":${JSON.stringify(v)}`).join(",\n") + "\n}}\n");
console.log(Object.entries(words).map(([k, v]) => `Lv${k}: ${v.length}`).join(" / "), "合計", seen.size);
