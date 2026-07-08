# WordPressテーマ化ガイド(静的HTML → クラシックテーマ)

前提: **静的サイトを完成させ、QAを通してから**テーマ化する。デザイン調整とPHP化を同時にやると倍疲れる。
納品形態: テーマzip + インストール手順。この環境から本番WPには接続しない。動作検証はユーザーのLocal WP(https://localwp.com)等で行う前提で手順を書く。

## 最小テーマ構成

```
theme-name/
├── style.css            ← テーマ情報ヘッダ必須(下記)
├── functions.php
├── header.php
├── footer.php
├── front-page.php       ← トップページ
├── page.php             ← 固定ページ汎用
├── single.php           ← 投稿詳細(お知らせ等)
├── archive.php          ← 投稿一覧
├── 404.php
├── screenshot.png       ← 1200×900 テーマ選択画面用
└── assets/(css/js/img は静的版をそのまま移設)
```

`style.css` 先頭:

```css
/*
Theme Name: {クライアント名} Theme
Author: {制作者}
Version: 1.0.0
*/
```

## 変換手順

1. **共通部分の分離**: 静的HTMLの `<header>` までを `header.php`、`<footer>` 以降を `footer.php` に。各テンプレートは `get_header(); … get_footer();` で挟む
2. **head内の置換**: `<title>`/meta は削除して `wp_head()` に任せる(SEOはSEOプラグイン or `add_theme_support('title-tag')`)。`</body>` 直前に `wp_footer()` 必須
3. **アセット読み込み**: HTMLの `<link>`/`<script>` 直書きをやめ、`functions.php` で enqueue:

```php
<?php
function theme_assets() {
  $v = wp_get_theme()->get('Version');
  wp_enqueue_style('main', get_template_directory_uri() . '/assets/css/style.css', [], $v);
  wp_enqueue_script('main', get_template_directory_uri() . '/assets/js/main.js', [], $v, true);
  // GSAP等CDNもここで enqueue する
}
add_action('wp_enqueue_scripts', 'theme_assets');

function theme_setup() {
  add_theme_support('title-tag');
  add_theme_support('post-thumbnails');
  add_theme_support('html5', ['search-form','gallery','caption']);
  register_nav_menus(['primary' => 'メインナビゲーション']);
}
add_action('after_setup_theme', 'theme_setup');
```

4. **パス置換**: `assets/img/...` → `<?php echo get_template_directory_uri(); ?>/assets/img/...`
5. **動的化する箇所を選ぶ**: 全部を動的にしない。クライアントが更新する場所だけWP化するのが実務的
   - お知らせ/ブログ → 標準投稿(`single.php`/`archive.php` + `WP_Query` ループ)
   - 実績・施工例・メニュー等 → カスタム投稿タイプ(`register_post_type`)+ 必要ならACF前提の設計をREADMEに明記
   - ほぼ更新しない会社概要等 → テンプレート直書きでよい
6. **ナビ**: 直書きでも可(更新頻度低なら)。クライアントが編集するなら `wp_nav_menu(['theme_location'=>'primary'])`

## 投稿ループの基本形

```php
<?php if (have_posts()) : while (have_posts()) : the_post(); ?>
  <article class="news__item">
    <a href="<?php the_permalink(); ?>">
      <time datetime="<?php echo get_the_date('Y-m-d'); ?>"><?php echo get_the_date('Y.m.d'); ?></time>
      <h2><?php the_title(); ?></h2>
    </a>
  </article>
<?php endwhile; endif; ?>
```

## セキュリティ・実務の注意

- 出力は必ずエスケープ: `esc_html()`, `esc_url()`, `esc_attr()`
- `functions.php` に閉じタグ `?>` を書かない(末尾空白事故防止)
- フォームは Contact Form 7 等プラグイン前提にし、自作POST処理を書かない
- テーマ内にAPIキーや認証情報をハードコードしない

## 納品物

1. `theme-name.zip`(テーマ一式)
2. インストール手順書: 外観→テーマ→新規追加→zipアップロード→有効化、固定ページ作成とフロントページ設定(設定→表示設定)、メニュー設定、推奨プラグイン
3. 検証手順: Local WPで新規サイト→テーマ適用→全ページ表示・投稿作成・レスポンシブ確認
4. 更新マニュアル: 「お知らせを追加するには」等、クライアントが触る操作だけをスクリーンショット前提の文章で
