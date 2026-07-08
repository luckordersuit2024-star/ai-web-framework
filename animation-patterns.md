# アニメーションパターン集

コピペ+調整で使える実務パターン。**必ず最後の「reduced-motion」と「パフォーマンス原則」を適用すること。**

## 目次
1. 基盤セットアップ(CSS変数・イージング)
2. スクロール連動リビール(バニラJS / IntersectionObserver)
3. ヒーローのロードシーケンス
4. ホバー・マイクロインタラクション
5. GSAP + ScrollTrigger 構成
6. マーキー(無限流れ)
7. reduced-motion 対応(必須)
8. パフォーマンス原則

---

## 1. 基盤セットアップ

```css
:root {
  --ease-out-expo: cubic-bezier(0.16, 1, 0.3, 1);
  --ease-in-out-quart: cubic-bezier(0.76, 0, 0.24, 1);
  --duration-fast: 0.3s;
  --duration-base: 0.7s;
  --duration-slow: 1.2s;
}
```

イージングはデフォルトの `ease` を使わない。`--ease-out-expo` 系が「高級感のある減速」を作る。

## 2. スクロール連動リビール(依存ライブラリなし)

HTML側: 動かしたい要素に `data-reveal` を付ける。`data-reveal-delay="0.2"` で遅延指定可。

```css
[data-reveal] {
  opacity: 0;
  transform: translateY(32px);
  transition: opacity var(--duration-base) var(--ease-out-expo),
              transform var(--duration-base) var(--ease-out-expo);
  transition-delay: var(--reveal-delay, 0s);
}
[data-reveal].is-visible { opacity: 1; transform: none; }
```

```js
const io = new IntersectionObserver((entries) => {
  entries.forEach((e) => {
    if (e.isIntersecting) {
      e.target.classList.add('is-visible');
      io.unobserve(e.target); // 1回だけ発火
    }
  });
}, { threshold: 0.15, rootMargin: '0px 0px -10% 0px' });

document.querySelectorAll('[data-reveal]').forEach((el) => {
  const d = el.dataset.revealDelay;
  if (d) el.style.setProperty('--reveal-delay', `${d}s`);
  io.observe(el);
});
```

バリエーション: `translateY` を `translateX(-32px)`(左から)、`scale(0.96)`(ズーム)、`clip-path: inset(0 0 100% 0)` → `inset(0)`(ワイプ)に差し替え。

## 3. ヒーローのロードシーケンス

ページを開いた瞬間の1〜2秒が第一印象を決める。要素を**順番に**出す(全部同時はNG)。

```css
.hero__title, .hero__lead, .hero__cta, .hero__visual { opacity: 0; }
.is-loaded .hero__title  { animation: heroUp 0.9s var(--ease-out-expo) 0.1s forwards; }
.is-loaded .hero__lead   { animation: heroUp 0.9s var(--ease-out-expo) 0.3s forwards; }
.is-loaded .hero__cta    { animation: heroUp 0.9s var(--ease-out-expo) 0.5s forwards; }
.is-loaded .hero__visual { animation: heroFade 1.4s var(--ease-out-expo) 0.4s forwards; }

@keyframes heroUp   { from { opacity:0; transform:translateY(28px); } to { opacity:1; transform:none; } }
@keyframes heroFade { from { opacity:0; transform:scale(1.03);     } to { opacity:1; transform:none; } }
```

```js
window.addEventListener('load', () => document.body.classList.add('is-loaded'));
```

タイトルを一文字/一行ずつ出す場合: テキストを `<span>` で分割し、`transition-delay` を index × 0.04s で振る。行分割は `overflow: hidden` の親 + `translateY(100%)` からのスライドが定番で崩れにくい。

## 4. ホバー・マイクロインタラクション

```css
/* カード: 浮き + 影。transformのみで実装 */
.card { transition: transform var(--duration-fast) var(--ease-out-expo),
                    box-shadow var(--duration-fast) var(--ease-out-expo); }
.card:hover { transform: translateY(-6px); box-shadow: 0 16px 40px rgba(0,0,0,.12); }

/* ボタン: 背景がスライドで塗り替わる */
.btn { position: relative; overflow: hidden; z-index: 0; }
.btn::before {
  content: ''; position: absolute; inset: 0; z-index: -1;
  background: var(--color-accent);
  transform: scaleX(0); transform-origin: left;
  transition: transform 0.4s var(--ease-out-expo);
}
.btn:hover::before { transform: scaleX(1); }

/* 画像: ズーム(親でクリップ) */
.thumb { overflow: hidden; }
.thumb img { transition: transform 0.8s var(--ease-out-expo); }
.thumb:hover img { transform: scale(1.06); }

/* リンク下線: 左から引かれる */
.link { background: linear-gradient(currentColor, currentColor) no-repeat left bottom / 0 1px;
        transition: background-size 0.4s var(--ease-out-expo); }
.link:hover { background-size: 100% 1px; }
```

ホバーは `pointer: fine` の環境だけで十分なら `@media (hover: hover)` で包む(タッチ端末での引っかかり防止)。

## 5. GSAP + ScrollTrigger 構成

CDN読み込み(納品先がCDN不可なら §2 のバニラ実装に切り替える):

```html
<script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/ScrollTrigger.min.js"></script>
```

```js
gsap.registerPlugin(ScrollTrigger);

// スタッガー付きリビール
gsap.utils.toArray('.feature').forEach((sec) => {
  gsap.from(sec.querySelectorAll('.feature__item'), {
    y: 40, opacity: 0, duration: 0.8, ease: 'expo.out', stagger: 0.12,
    scrollTrigger: { trigger: sec, start: 'top 75%' },
  });
});

// パララックス(控えめに。yPercent 10前後まで)
gsap.to('.hero__bg', {
  yPercent: 12, ease: 'none',
  scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true },
});

// 横スクロールセクション(見せ場を1箇所だけ作る用)
const track = document.querySelector('.hscroll__track');
if (track) {
  gsap.to(track, {
    x: () => -(track.scrollWidth - innerWidth), ease: 'none',
    scrollTrigger: { trigger: '.hscroll', pin: true, scrub: 1,
                     end: () => `+=${track.scrollWidth - innerWidth}` },
  });
}
```

使い分け: 単純なリビールだけならGSAP不要(§2で足りる)。pin・scrub・タイムライン同期・横スクロールが必要ならGSAP。

## 6. マーキー(ロゴ・キーワードの無限流れ)

```css
.marquee { overflow: hidden; white-space: nowrap; }
.marquee__inner { display: inline-flex; gap: 3rem; padding-right: 3rem;
                  animation: marquee 24s linear infinite; }
@keyframes marquee { to { transform: translateX(-100%); } }
```

中身を2回複製して並べる(`.marquee__inner` を2つ)と切れ目なくループする。

## 7. reduced-motion 方針(必須・全案件)

**推奨(ショーケース/デモ)**: デフォルト全員フル演出+reduced環境にのみ停止ボタン。実装は `pitfalls.md` の「reduced-motion方針」節に従う(CSSは `html:not(.force-motion)` でスコープ)。
**アクセシビリティ最優先案件**: 従来の自動対応:

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
  [data-reveal] { opacity: 1; transform: none; }
}
```

GSAP側: `if (prefersReduced) return;` を初期化の先頭に入れる。どちらの方針でも**静的表示時にレイアウトが崩れない**逃げ道(sticky解除・全要素表示)を用意すること。

## 8. パフォーマンス原則

- アニメーションは **transform と opacity のみ**。`top/left/width/height/margin` を動かさない(レイアウト再計算でカクつく)
- `will-change` は本当に重い要素1〜2個だけ。全要素に付けない
- スクロールイベント直書き禁止。IntersectionObserver か ScrollTrigger を使う
- 演出は減らすほど効く。**見せ場は1ページに1つ**、残りは §2 の静かなリビールと §4 のホバーで十分
