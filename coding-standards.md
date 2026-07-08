# コーディング基準

## HTML雛形(全ページ共通で満たすこと)

```html
<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>ページ名 | サイト名(全ページ固有・30文字前後)</title>
  <meta name="description" content="ページ固有の説明。80〜120文字。">
  <!-- OGP -->
  <meta property="og:type" content="website">
  <meta property="og:title" content="ページ名 | サイト名">
  <meta property="og:description" content="descriptionと同等">
  <meta property="og:url" content="https://example.com/">
  <meta property="og:image" content="https://example.com/assets/img/ogp.jpg">
  <meta property="og:site_name" content="サイト名">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="/favicon.ico">
  <link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">
  <link rel="stylesheet" href="/assets/css/style.css">
</head>
<body>
  <header class="site-header">…</header>
  <main>…</main>
  <footer class="site-footer">…</footer>
  <script src="/assets/js/main.js" defer></script>
</body>
</html>
```

- `meta charset` は `<head>` の最初の要素に置く。全ファイルUTF-8(BOMなし)。日本語Webフォント読込を含め、詳細は `encoding-and-quality.md`
- OGP画像は 1200×630。仮でもプレースホルダを用意し、READMEに差し替え箇所を書く
- 相対パスかルートパスかは納品環境で決める(サブディレクトリ公開なら相対パス)。**方式は全ページ統一**(下層がある場合は `multipage-guide.md` 参照)

## CSS設計

```css
:root {
  /* Step 1で決めたトークンをここに置く。色を直書きしない */
  --color-bg: #hex;
  --color-text: #hex;
  --color-accent: #hex;
  --font-display: "...", serif;
  --font-body: "...", sans-serif;
  --space-unit: 8px;
  --container: 1120px;
}
```

- 命名はBEM風: `block__element--modifier`。ページ固有調整は `.p-home .hero` のようにページクラスで包む
- ブレークポイント: `min-width: 768px`(タブレット)、`min-width: 1024px`(PC)。モバイルファーストで書く
- `clamp()` でフォントサイズを流動化: `font-size: clamp(2rem, 5vw, 3.5rem);`
- z-index は 10刻みで管理(header:100, modal:1000 など)し、その場しのぎの 9999 を作らない

## 画像

詳細ルールは `encoding-and-quality.md` を必読(原本保全・再エンコード禁止・srcset・プレースホルダの作法)。要点:

- **原本を上書き・再エンコードしない**。書き出しは常に原本から、表示サイズの2倍の実寸で(拡大表示は禁止)
- 写真はJPG/WebP(quality 80〜85)、ロゴ・アイコンはSVG
- 1ファイル 300KB 超は圧縮を検討、500KB 超は原則NG
- `<img>` には `width` `height` `alt` を必ず。装飾画像は `alt=""`。大きな写真は `srcset` で2サイズ以上
- ファーストビュー以外は `loading="lazy"`

## アクセシビリティの床

- キーボードだけで主要導線(ナビ・CTA・フォーム)を操作できる
- `:focus-visible` の見えるスタイルを消さない
- ハンバーガーメニュー等のボタンは `<button>` + `aria-expanded` + `aria-label`
- 文字と背景のコントラストは本文 4.5:1 を目安

## ファイル・案件命名規則

```
clients/
└── {client}/                     例: tanaka-dental
    └── {YYMM}_{project}/         例: 2607_corporate-site
        ├── 01_docs/       要件・ヒアリング・提案・見積
        ├── 02_design/     デザイン案・素材原本(元画像はここに保全)
        ├── 03_dev/        作業中コード
        ├── 04_delivery/   納品物(zip・手順書)。納品したら触らない
        └── 05_feedback/   修正依頼の記録
```

- ファイル名は `YYMMDD_内容_v1` 形式(例: `260702_toppage-design_v2.fig`)。「最新」「final」「fix2」を禁止
- 納品物は `04_delivery/YYMMDD_納品/` に固め、以後の修正は新しい日付フォルダで
- 再利用したいコード片は `snippets/` を案件外に持ち、案件名+用途でファイル名を付けて貯める
