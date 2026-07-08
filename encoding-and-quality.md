# 文字化け・画像品質・AI感の排除ガイド

過去に他ツールで頻発した失敗(文字化け、画像の画質劣化、AIっぽい仕上がり)を構造的に防ぐためのルール。
**日本語サイトを作るときは実装前に必ず読む。**

## 1. 文字化けを起こさないルール

文字化けの原因はほぼ「エンコーディングの宣言・保存・配信の不一致」。以下を全て満たせば発生しない。

### ファイル保存
- 全ファイル(HTML/CSS/JS)を **UTF-8・BOMなし** で保存する。この環境で普通にファイルを書けばUTF-8になるが、既存ファイルを編集する案件では最初に確認する:
  ```bash
  file --mime-encoding site/**/*.html   # us-ascii か utf-8 ならOK。iso-8859等はNG
  head -c 3 file.html | xxd             # EF BB BF が出たらBOM付き → 除去
  ```
- ユーザーから支給された既存HTMLが **Shift_JIS / EUC-JP** の場合は、UTF-8へ変換してから作業する(`iconv -f SHIFT_JIS -t UTF-8`)。変換後に日本語が正しく読めることを目視確認

### HTML宣言
- `<meta charset="UTF-8">` を **`<head>` の先頭(最初の要素)** に置く。ブラウザは先頭1024バイト以内でcharsetを探すため、他のmetaやコメントより前
- `<html lang="ja">` を必ず付ける(翻訳提案・フォント選択・読み上げに影響)

### CSS/JSでの日本語
- CSS内に日本語を書く場合(`content: "..."` 等)、ファイル先頭に `@charset "UTF-8";` を置く
- JSで日本語文字列を扱うのは問題ないが、**Unicodeエスケープ(\u30xx)での書き出しをしない**。可読性が落ち、編集時の事故原因になる

### フォント(「化けてないのに読めない・ダサい」対策)
- 日本語Webフォントを明示的に読み込む。既定は Google Fonts の **Noto Sans JP / Noto Serif JP**(案件トーンに合わせ Zen Kaku Gothic New、Shippori Mincho 等も可):
  ```html
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;700&display=swap" rel="stylesheet">
  ```
- font-familyのフォールバックに日本語フォントを必ず含める:
  `font-family: "Noto Sans JP", "Hiragino Kaku Gothic ProN", "Yu Gothic", sans-serif;`
- 英字見出し用フォントだけ指定して日本語がデバイス依存になる事故に注意。**見出しに日本語が入るなら見出しスタックにも日本語フォントを入れる**
- 機種依存文字(丸数字・㈱等)は使わない。©や→などはそのままUTF-8で書いてよい(数値参照にしない)

### 配信
- 納品手順書に「サーバーが `Content-Type: text/html; charset=UTF-8` を返すこと」の確認を含める。古いレンタルサーバーで独自ヘッダーが付くと、meta宣言より優先されて化けることがある
- `.htaccess` を同梱する場合: `AddDefaultCharset UTF-8`

## 2. 画像の画質を落とさないルール

### 原本の扱い
- **支給された画像は絶対に上書き・再エンコードしない。** 原本は `02_design/`(または `assets/img/_original/`)に保全し、書き出しは常に原本から行う
- JPEGの再保存を繰り返さない(劣化が蓄積する)。加工が必要なら原本→1回の書き出しで完結させる

### 書き出し基準
- 表示サイズの **2倍の実寸** で書き出す(Retina対応)。例: 表示560px幅 → 1120pxで書き出し
- 逆に、表示サイズより小さい画像を拡大表示しない(ぼやける最大の原因)。素材が小さい場合は、表示サイズを素材に合わせるか、別素材を提案する
- 品質設定: JPEG/WebPは quality 80〜85 を既定とする。それ以下は圧縮ノイズ、以上はサイズ過大
- 変換コマンド例(この環境で使える):
  ```bash
  # リサイズ+WebP変換(原本は残す)
  python3 -c "
  from PIL import Image
  im = Image.open('02_design/hero_original.jpg')
  im.thumbnail((2400, 2400))  # 長辺2400px上限
  im.save('site/assets/img/home/hero.webp', 'WEBP', quality=85)
  "
  ```
- ロゴ・アイコン・図版は **SVG** にする(拡大しても劣化しない)。ラスタ化しない

### HTML側
- `<img>` に実寸の `width` / `height` を必ず書く(CLS防止)。CSS側は `max-width: 100%; height: auto;`
- 大きな写真は `srcset` で2サイズ以上用意する:
  ```html
  <img src="/assets/img/home/hero-1200.webp"
       srcset="/assets/img/home/hero-1200.webp 1200w, /assets/img/home/hero-2400.webp 2400w"
       sizes="100vw" width="2400" height="1350" alt="...">
  ```
- 背景画像をCSSで縮小表示する場合も、表示領域の2倍程度の素材を使う

### プレースホルダ(素材が未支給のとき)
- **低解像度の適当な画像を置かない。** プレースホルダは自作のSVG(サイトのトークンカラーを使ったグラデーション+ラベル文字)で作る。画質劣化ゼロで、差し替え箇所も一目で分かる
- READMEに「差し替え画像一覧(パス・推奨サイズ・用途)」を表で書く

## 3. AI感を消すチェック(実装後の自己検査)

frontend-designスキルの原則に加え、日本語サイト特有のAI感ポイント:

- **紫〜青のグラデーション、絵文字入り見出し、カード3枚横並び+角丸+薄い影**の組み合わせは典型的なAI感。1つでも該当したら題材由来のデザインに引き直す
- 日本語コピーが「〜を実現します」「最適なソリューション」等の汎用文になっていないか。**題材の固有名詞・数字・土地の言葉**を入れる
- 見出しの英字装飾(SERVICE等)を全セクションで同じパターンにしない
- 余白・ジャンプ率が全セクション均等だと生成物っぽくなる。**見せ場に非対称・過剰を1箇所**作る
- 写真とイラストのトーン混在(実写+フラットイラスト+3Dアイコン)を避ける。素材の世界観を1本に揃える
