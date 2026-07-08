# 罠と回避策(実案件で踏んだものだけ)

モーション実装の前に必ず読む。ここにあるバグは全部一度本当に起きた。

## 1. `background-clip: text` × 文字単位アニメ = 文字が消える

タイトル全体にグラデーションを敷いて `background-clip: text` + `text-fill-color: transparent` で切り抜く手法は、
**子要素(1文字ずつのspan)にtransform/opacityアニメがあるとブラウザによって文字が描画されなくなる**。

回避: グラデ切り抜きと文字分割アニメを併用しない。光らせたいなら**文字単位のcolor/text-shadowアニメ**で光を走らせる:

```css
@keyframes charSheen {
  0%, 84%, 100% { color: var(--color-text); text-shadow: none; }
  90% { color: var(--color-glow); text-shadow: 0 0 28px rgba(159,208,255,.9); }
}
/* animation-delay: calc(1.8s + var(--char-i) * .085s) で波にする */
```

## 2. 文字分割(span化)すると改行・禁則が壊れる

- span を `display: inline-block` にすると**任意の文字間で折り返し可能**になり、英単語の途中で1文字だけ落ちる(「REDESIGNED.」の D だけ次行、等)
- 日本語では「、」「。」が行頭に来る禁則違反が起きる

回避(2段構え):
1. **見出し(折り返したくない)**: 行ごとに `display:block; white-space:nowrap;` の行ボックスで包み、その中に文字spanを入れる。フォントサイズはnowrapでも収まるclampに調整
2. **本文(自然に折り返したい)**: 文字spanは `display:inline` のまま、文単位の行ボックス(`display:block`)に分け、親に `line-break: strict;`(禁則厳格化)+行ボックスに `text-wrap: balance;`(折返し2行の長さを均等化)。ボックスの `max-width` は `min(23em, 86vw)` のように文字数基準で決める

## 3. prefers-reduced-motion 自動対応 = 「環境で見え方が変わる」クレーム

macOSの「視差効果を減らす」がONのユーザーは少なくない。素直に全演出を止めると
「アニメーションが実装されてない」「レイアウトが崩れてる」と受け取られる(実体験)。

**推奨方針(ショーケース/デモ用途)**: デフォルト全員フル演出。reduced環境にだけ停止ボタンを出す。

```js
var motionStopped = false;
try { motionStopped = sessionStorage.getItem('site-motion') === 'off'; } catch (e) {}
var mediaReduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
var prefersReduced = mediaReduced && motionStopped;      // 止めた人だけ静的
if (!prefersReduced) document.documentElement.classList.add('force-motion');
if (mediaReduced) { /* 「■ アニメーションを停止する」固定ボタンを生成、クリックでsessionStorage切替+reload */ }
```

CSSの reduced ブロックは全セレクタを `html:not(.force-motion)` でスコープしておく:

```css
@media (prefers-reduced-motion: reduce) {
  html:not(.force-motion) .loader { display: none; }
  /* ... */
}
```

公共系などアクセシビリティ最優先の案件では従来の自動対応(ボタンなし)に切り替えること。
なお静的モードでもレイアウトが破綻しないよう、sticky/absoluteの解除ルールを必ず用意する(全ステップ縦積み表示など)。

## 4. ScrollTriggerのpin × 祖先のtransform = ピン留めが壊れる

pinは `position: fixed` を使うため、**祖先にtransform(スキュー演出等)があると固定基準が祖先になり破綻**する。
速度スキューは `<main>` 丸ごとではなく、pinされない要素(sticky要素自身・通常セクション)だけに適用する。

## 5. fixedの全画面canvasにCSS blurは重い

フォーカスプル遷移は効くが、モバイルではフレーム落ちする。`isMobile` ならblur自体をスキップ。
PC側も最大12px程度、`will-change: filter` を付け、値が0.4未満ならfilterを外す。

## 6. ローディングが開かない事故

`window.load` 頼みだと、フォントや外部リソースが詰まった時に永遠に開演しない。
**必ず `setTimeout(finishLoader, 5000)` の保険を入れる**。

## 7. 重い参考サイトはスクリーンショットが撮れない(リサーチ時)

WebGL常時描画のサイトはCDPのスクリーンショットがタイムアウトする。research-guide.md の「rAF一時停止」で回避。

## 8. CDN依存の告知漏れ

Three.js/GSAP/Lenis/Google FontsをCDNで読む構成は**オフラインで動かない**。READMEと納品説明に必ず明記する。
納品先がCDN不可の場合はローカル同梱かバニラJSフォールバックに切り替える。

## 9. OGP画像・favicon忘れ

QAで引っかかる前に、制作の最初にプレースホルダを生成しておく(PILで1200×630のPNG、SVG favicon、apple-touch-icon 180×180)。
公開時に `og:url` / `og:image` のドメイン差し替えが必要なことをREADMEに書く。
