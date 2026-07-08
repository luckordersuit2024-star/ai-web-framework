# SEO技術実装・計測(GA4/GTM)ガイド

metaタグ(coding-standards.md)の先にある技術実装。**公開する案件では必ず適用**。デモ・架空題材では構造化データと計測はスキップしてよい(sitemapとrobotsは入れる)。

## 1. 構造化データ(JSON-LD)

`<head>` 内に `<script type="application/ld+json">` で記述。入れるのは以下の組み合わせ:

- **全サイト共通**: `Organization`(またはLocalBusiness系サブタイプ)をトップページに
- **店舗・クリニック**: `LocalBusiness` / `Dentist` / `Restaurant` 等 + 営業時間・住所・電話(NAP)。**サイト表記と完全一致させる**
- **下層ページ**: `BreadcrumbList`(multipage-guide.mdのパンくずと一致させる)
- **FAQがあるページ**: `FAQPage`(ページに実際に見えている質問と同一内容のみ)
- **記事・ニュース詳細**: `Article`(headline / datePublished / image)

```html
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "LocalBusiness",
  "name": "サイト表記と同じ屋号",
  "url": "https://example.com/",
  "telephone": "+81-3-0000-0000",
  "address": {"@type": "PostalAddress", "addressRegion": "東京都", "addressLocality": "…", "streetAddress": "…", "postalCode": "000-0000"}
}
</script>
```

検証: 公開前に [リッチリザルトテスト] での確認を納品手順書に書く。この環境では `python3 -c "import json,sys; json.load(open(...))"` 相当でJSON-LD部分の構文チェックだけでも行う(qa_check.pyが構文エラーを検出する)。

## 2. sitemap.xml / robots.txt / canonical

- `scripts/generate_sitemap.py <サイトのディレクトリ> <本番URL>` で sitemap.xml と robots.txt を自動生成できる(全HTMLを走査)
- canonical は全ページに自己参照で入れる: `<link rel="canonical" href="https://example.com/about/">`。URL末尾のスラッシュ有無を全ページで統一
- 本番URLが未確定の段階では `https://example.com/` 仮置きでよいが、**READMEの「公開前チェック」に差し替えを必ず記載**(OGP URLと同時に一括置換する手順を書く)
- noindexにすべきページ: サンクスページ、404、テスト用ページ

## 3. 計測(GA4 / GTM)

- 原則 **GTM(Googleタグマネージャー)のスニペットだけを全ページに設置**し、GA4はGTM経由で入れる構成を推奨(後からタグ追加がコード修正なしで済む)。小規模でGTM不要ならGA4のgtag.jsを直接でも可
- コンテナID/測定IDは**ユーザーのアカウントで発行してもらう**(こちらでアカウント作成・ログインはしない)。未発行の間は `GTM-XXXXXXX` のプレースホルダで実装し、READMEに差し替え箇所を明記
- スニペットの位置: GTMは `<head>` のなるべく上 + `<body>` 直後のnoscript。**全ページに同一で入っていること**(grepで機械確認)
- コンバージョン設計をヒアリングで確認: 何をCVとするか(フォーム送信=サンクスページ到達 / 電話タップ / 外部予約遷移)。サンクスページ方式が最も確実
- 電話タップ計測: `<a href="tel:...">` にクラスを付けGTMのクリックトリガーで拾う、と手順書に書く
- プライバシーポリシーに「アクセス解析ツールの使用」の記載が必要になることをユーザーに伝える

## 4. 公開後の検証手順(納品手順書に含める)

1. 本番URLで GA4 のリアルタイムに自分のアクセスが出るか
2. フォームをテスト送信し、CVイベントが記録されるか
3. OGP: X(Twitter)のCard Validator相当・Facebookシェアデバッガーでの表示確認
4. Google Search Console にサイト登録し sitemap.xml を送信(手順を画面ベースで書く)
