# パフォーマンス最適化ガイド

リッチ演出と高速表示は両立できる。**「重いのは演出のせい」で片付けない**。目標値と、効く順の施策。

## 目標(公開案件の床)

- Lighthouse(モバイル): Performance 80+ / Accessibility 90+ / SEO 90+。ショーケース案件はPerformance 70+まで許容(理由をREADMEに書く)
- LCP 2.5s以内 / CLS 0.1以内。CLSは画像のwidth/height指定(encoding-and-quality.md)でほぼ解決する

## 効く順の施策

### 1. 画像(最大要因)
encoding-and-quality.md のルールが土台。加えて:
- LCP要素(ヒーロー画像)は `loading="lazy"` を**付けず**、`fetchpriority="high"` + `<link rel="preload" as="image">` を検討
- スクロール後の画像は全て `loading="lazy" decoding="async"`

### 2. 日本語Webフォント(第2の要因)
- Google Fonts利用時は読み込むweightを使う分だけに絞る(400/700の2つ等)。`display=swap` 必須
- `<link rel="preconnect">` を fonts.googleapis.com / fonts.gstatic.com に(coding雛形参照)
- 見出しだけWebフォント・本文はシステムフォント、という割り切りも提案できる(本文のNoto Sans JPは重い)
- さらに詰める場合はサブセット化を提案: 使用文字を洗い出して `pyftsubset`(fonttools)でwoff2生成、セルフホスト。更新頻度が高いサイトには不向き(新しい字が出るたび再生成)なので運用と相談

### 3. JS/CSS
- GSAP/Three.js等のCDNライブラリは `defer`。Three.jsは**本当に使うページだけ**で読み込む(全ページ共通jsに入れない)
- 自作JSも `defer`。`document.write` 禁止
- CSSは1本にまとめて十分小さければそれで良い(数十KBでcritical CSS分割はやりすぎ)。100KB超なら分割を検討
- 未使用のライブラリ・コメントアウトの塊を納品物に残さない

### 4. 動画を使う場合
- ヒーロー背景動画は 10秒以内ループ / 1080p以下 / H.264 mp4 + 可能ならWebM / `muted autoplay playsinline loop`。音声トラックは削除
- 5MB超の動画は品質を落とすか、静止画+演出への変更を提案
- `poster` 属性で読み込み中の見た目を担保

## 計測方法(この環境)

- ブラウザ(Claude in Chrome)が使えるなら DevTools の Lighthouse で実測し、スコアを報告に含める
- 使えない場合の簡易チェック: 総転送量の概算(`du -sh site/` と主要ページの画像合計)、`scripts/qa_check.py` の画像サイズFAIL/WARNゼロ、フォントweight数、deferの有無。実測はユーザーに手順(PageSpeed Insights)を渡す

## アンチパターン

- 演出のために本文テキストを画像化する(重い・検索不可・化けないが直せない)
- スクロールごとに毎フレームDOM書き換え(transform/opacity以外を動かさない — animation-patterns.md参照)
- 「とりあえず全部preload」(preloadは1〜2点に絞るから効く)
