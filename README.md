# namigroove-site

なみぐる！公式サイト(namigroove.com)の新トップまわりのファイル。

- `index.html` トップ
- `works.html` Works(代表作・Discography・年表・お取引先・出演・ボカコレ)※namigroove.com/works/ で表示
- `profile.html` 旧ファイル名。works.html へ転送するだけ
- `tools.html` チューナー&メトロノーム(マイク・Web Audio。サーバー不要)※namigroove.com/tools/ で表示予定
- `about.html` 「#namigroovetools を作った理由」※namigroove.com/tools/about/ で表示
- `bpmms.html` BPMmsCalculator(元は namigroove/BPMmsCalculator)※namigroove.com/tools/bpmms/ で表示
- `brass.html` / `brass-fingering.js` 金管楽器運指表(トランペット・ホルン・トロンボーン・ユーフォニアム・チューバ)※namigroove.com/tools/brass/
- `cooltext.html` おしゃれ文字ジェネレーター(80種類以上の文字変換・取り消し線などの線づけ・記号選択。1ファイル完結)※namigroove.com/tools/cooltext/ で表示(多言語はGoogle翻訳方式)
- `gacha.html` / `gacha-words.js` お題ガチャ(言葉のリストは gacha-words.js。すべてオリジナル)※namigroove.com/tools/gacha/
- `voicevox-pitch.html` VOICEVOXトーク音程エディタ(VOICEVOXエンジンにつないで、モーラごとの音程・長さをピアノロールで編集して合成。1ファイル完結)※namigroove.com/tools/voicevox-pitch/ で表示(tools.html に掲載済み。多言語化はこれから)
- `chimera/` CHIMERA歌声レンダラー(ビルド用の build.sh と overlay。Actions で /tools/chimera/ にビルド)※namigroove.com/tools/chimera/
- `contact.html` 制作依頼ページの試作(本番の問い合わせフォームは Tally を /contact/ に埋め込んで運用)
- `data/works.json` 作品一覧。1作品=1行。手で足すときもこのファイルに1行追加
- `scripts/sync-youtube.mjs` YouTube の新着を works.json に追加するスクリプト
- `.github/workflows/sync-youtube.yml` 毎朝6時ごろに上のスクリプトを自動実行

フォント:マルミーニャM(x12y12pxMaruMinyaM / 作者:患者長ひっく)
