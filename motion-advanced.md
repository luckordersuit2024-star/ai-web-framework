# ショーケース級モーションパターン集

animation-patterns.md(基本)の上位版。受賞サイト級の「すごい」を作るときに使う。
すべて実案件で動作検証済み。**先に references/pitfalls.md を読むこと**(文字消え・改行崩壊を防ぐ)。

## 目次
1. 文字点灯(スクロールで1文字ずつ読ませる)
2. スライスタイポ(短冊が組み上がる)
3. フォーカスプル遷移(シーン間のボケ)
4. 蛍光マーカー(キーワードが塗られる)
5. 浮遊チップ(速度差パララックス)
6. スクロール速度スキュー
7. カスタムカーソル+マグネティックボタン
8. 回転バッジ / 回転テキストリング
9. フィルムグレイン
10. ローディング演出
11. モーション停止ボタン(必須ポリシー)

---

## 1. 文字点灯(Dylan Brouwer / 日産型)

ブランド宣言文をスクロールに同期して1文字ずつ白く点灯。**読む速度とスクロールが同期**するのでコピーを確実に読ませられる。セクション高さ 250〜300svh + sticky。

```html
<p class="story__text" data-illuminate>一文目。<br>二文目。<br>三文目。</p>
```

```js
// 文単位の行ボックスに分けてから1文字ずつspan化(禁則処理を守る。pitfalls.md参照)
var ill = document.querySelector('[data-illuminate]');
ill.innerHTML.split(/<br[^>]*>/i).forEach(function (sentence) {
  var clean = sentence.replace(/<[^>]*>/g, '').trim();
  if (!clean) return;
  var line = document.createElement('span');
  line.className = 'story__line';
  clean.split('').forEach(function (c) {
    var sp = document.createElement('span');
    sp.className = 'ch'; sp.textContent = c;
    line.appendChild(sp);
  });
  ill.appendChild(line);
});
// ※分割前に ill.innerHTML = '' を挟むこと
gsap.to('.story__text .ch', { opacity: 1, ease: 'none', stagger: 1,
  scrollTrigger: { trigger: '.story', start: 'top 45%', end: 'bottom 95%', scrub: true } });
```

```css
.story { height: 300svh; }
.story__sticky { position: sticky; top: 0; height: 100svh; display: flex; align-items: center; justify-content: center; }
.story__text { max-width: min(23em, 86vw); text-align: center; line-break: strict; }
.story__line { display: block; text-wrap: balance; margin-bottom: .5em; }
.story__text .ch { opacity: .14; display: inline; }
```

## 2. スライスタイポ(Billboard Live型)

見出しを水平3枚の短冊に複製し、左右にズレた状態からスクロールで1つに合体。行ごとに逆方向から合体させると芸が細かい。

```js
document.querySelectorAll('.title-line').forEach(function (line, li) {
  var txt = line.textContent; line.textContent = '';
  var ghost = document.createElement('span');
  ghost.className = 'slice-ghost'; ghost.textContent = txt; line.appendChild(ghost);
  [[0,66],[34,33],[67,0]].forEach(function (c, i) {
    var s = document.createElement('span');
    s.className = 'slice'; s.textContent = txt; s.setAttribute('aria-hidden','true');
    s.style.clipPath = 'inset(' + c[0] + '% 0 ' + c[1] + '% 0)';
    line.appendChild(s);
    gsap.fromTo(s, { x: [-72,48,-32][i] * (li === 1 ? -1 : 1), opacity: .85 },
      { x: 0, opacity: 1, ease: 'none',
        scrollTrigger: { trigger: line.closest('section'), start: 'top 80%', end: 'top 25%', scrub: true } });
  });
});
```

```css
.title-line { position: relative; }
.slice-ghost { color: transparent; } /* レイアウト維持用 */
.slice { position: absolute; inset: 0; will-change: transform; }
```

## 3. フォーカスプル遷移(TriOrb型)

シーンの継ぎ目で背面のWebGLキャンバス(や画像)がボケ→次のシーンでピントが合う、映画のカット割り。

```js
var el = document.getElementById('gl'); // 背面キャンバス等
var zones = { a: 0, b: 0 };
function apply(){ var v = Math.max(zones.a, zones.b);
  el.style.filter = v > .4 ? 'blur(' + v.toFixed(1) + 'px)' : ''; }
ScrollTrigger.create({ trigger: '.transition-strip', start: 'top bottom', end: 'bottom top', scrub: true,
  onUpdate: function (s) { zones.a = Math.sin(s.progress * Math.PI) * 12; apply(); } });
```

CSSに `will-change: filter`。**モバイルでは負荷が高いのでスキップ推奨**(`if (isMobile) return;`)。

## 4. 蛍光マーカー(mount inc.型)

```css
.marker { background: linear-gradient(rgba(91,140,255,.34), rgba(91,140,255,.34)) no-repeat left 62% / 0% 58%;
          border-radius: 4px; padding: 0 .14em;
          transition: background-size .9s cubic-bezier(.16,1,.3,1) .25s; }
.marker.is-marked { background-size: 100% 58%; }
```

IntersectionObserver(threshold 0.7)で `.is-marked` を付与。

## 5. 浮遊チップ(日産型)

中央テキストの周囲にスペック/写真チップを絶対配置し、CSSでゆらゆら+スクロールで速度差パララックス。

```js
gsap.utils.toArray('.chip').forEach(function (chip) {
  var sp = parseFloat(chip.dataset.float) || 1;
  gsap.to(chip, { y: -160 * sp, ease: 'none',
    scrollTrigger: { trigger: '.story', start: 'top bottom', end: 'bottom top', scrub: true } });
});
```

チップは `data-float="0.5〜1.5"` で速度を散らす。モバイルでは数を減らす。

## 6. スクロール速度スキュー(Lenis併用)

```js
var setters = [];
document.querySelectorAll('.hero, .sticky-inner, .cta').forEach(function (el) {
  setters.push(gsap.quickSetter(el, 'skewY', 'deg'));
});
var skew = 0;
gsap.ticker.add(function () {
  var t = Math.max(-2.4, Math.min(2.4, (lenis.velocity || 0) * .045));
  skew += (t - skew) * .12;
  setters.forEach(function (s) { s(skew); });
});
```

**重要**: ScrollTriggerでpinしている要素の祖先に適用しない(pitfalls.md参照)。対象はsticky要素自身や非pinセクションに限定。

## 7. カスタムカーソル+マグネティックボタン

- カーソル: dot(即追従)+ring(lerp 0.16で遅延追従)。`[data-cursor]`ホバーでring拡大。`@media (hover:hover) and (pointer:fine)` でのみ有効化し `body { cursor: none; }`
- マグネティック: `pointermove`で中心からの差分×0.35をgsapで追従、`pointerleave`で `elastic.out(1,0.4)` で戻す

## 8. 回転バッジ / 回転テキストリング(Neue Montreal型)

SVGの円形 `textPath` に文言を流し、`animation: spin 18s linear infinite`。ヒーロー隅のスタンプ、CTAボタンの外周リングに。中心にパルスするドットを置くと締まる。

## 9. フィルムグレイン

256pxのノイズタイルをオフスクリーンで3〜4枚事前生成し、フルスクリーンcanvasに30fpsでランダムオフセット描画。`mix-blend-mode: screen`、通常時 globalAlpha 0.05。**ノイズキャンセリング等の「消える」演出**では、スクロール進行で 0.5→0.02 に振ると機能を体感させられる。

## 10. ローディング演出

イコライザーバー等の題材モチーフ+パーセントカウンター(fake progress: 120ms毎に+3〜12%、92%で待機)→ `window.load` で100%→350ms後に `translateY(-100%)` で開演、`body.is-loaded` 付与でヒーローシーケンス開始。**5秒のタイムアウトで必ず開演させる**(フォント読込失敗で開かない事故を防ぐ)。

## 11. モーション停止ボタン(必須)

方針: デフォルト全員フル演出。reduced-motion環境にだけ停止ボタンを出す。実装コードは pitfalls.md「reduced-motion方針」節を参照。
