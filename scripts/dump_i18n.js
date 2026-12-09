// nami-i18n.js の共通辞書と、i18n/<page>.js のページ別辞書を、JSONにまとめて標準出力へ出す
// 使い方: node scripts/dump_i18n.js <src> page1 page2 ...
const fs = require("fs"), path = require("path"), vm = require("vm");
const src = process.argv[2], pages = process.argv.slice(3);
const main = fs.readFileSync(path.join(src, "nami-i18n.js"), "utf8");
const a = main.indexOf("const EN={"), b = main.indexOf("\n};", a);
const common = vm.runInNewContext("(" + main.slice(a + "const EN=".length, b + 3).replace(/;$/, "") + ")");
const out = { _common: common };
for (const p of pages) {
  const f = path.join(src, "i18n", p + ".js");
  if (!fs.existsSync(f)) { out[p] = {}; continue; }
  let d = {};
  vm.runInNewContext(fs.readFileSync(f, "utf8"), { NamiI18n: { add: o => Object.assign(d, o) } });
  out[p] = d;
}
console.log(JSON.stringify(out));
