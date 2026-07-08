# スターターテンプレート使用ガイド

**新規サイトはゼロから書かず、必ずこの `assets/starter/` を丸ごとコピーして改変する。**
ここには文字化け対策・アクセシビリティ・フォーム・モーション基盤・下層ページ構造が検証済みの状態で入っている。生成し直すと品質が下がる。

```bash
cp -r <このスキル>/assets/starter/ 作業ディレクトリ/site/
```

## 必ず変えるもの(変えないとテンプレ感・AI感が出る)

0. **見た目の方向**: このスターターの見た目(明朝×生成りのエディトリアル調)は8方向の1つにすぎない。`references/design-directions.md` で方向を選んでから、以下を全て方向の言葉で引き直す
1. **トークン**(css/style.css の `:root`): 色・フォントペア・角丸/線の質感を、選んだ方向×題材から引き直す。プレースホルダ配色のまま納品するのは禁止
2. **フォントペア**: Google Fontsの読み込み(HTML head)とCSS変数の両方を変える。見出し=個性、本文=可読で選ぶ
3. **シグネチャー**: テンプレの見出し装飾(英字ラベル+番号)は仮。案件固有の「記憶される1要素」に差し替える(frontend-designスキル/SKILL.md Step 1)
4. **セクション構成**: index.htmlのセクションは最小の構造サンプル。`references/layout-patterns.md` のヒーロー7型・セクション装置から幕割りに合わせて組む。**全セクション同じリズムにしない**(破調1箇所)
5. 全てのダミーテキスト(`data-dummy` 属性付き)を実コピーに差し替える。qa_check.pyが残存を検出する

## 変えてよいが、壊してはいけないもの

- HTML headの**順序**(charsetが最初 / preconnect→フォント)— encoding-and-quality.md の根拠を読んでから触る
- ナビの `aria-current` / ハンバーガーの `aria-expanded` / フォームの `label` 紐付けと `aria-describedby`
- フォームの**ハニーポット**(`.form__hp`)と送信中disabled処理
- `<img>` の width/height 属性運用
- モーション停止ボタンの仕組み(reduced-motion環境のみ表示。SKILL.mdのポリシー)
- reveal系は `.js-reveal` クラスの付け外しで制御する設計。**インラインstyleでアニメーションを書かない**

## 構成

```
starter/
├── index.html                 トップ(ヒーロー/導入/実績/CTAの構造サンプル)
├── page-template/index.html   下層ページ雛形(page-header・パンくず付き)。複製して使う
├── contact/index.html         フォーム(バリデーション・ハニーポット実装済み)
├── contact/thanks/index.html  サンクスページ(noindex済み・CV計測地点)
└── assets/
    ├── css/style.css          トークン→ベース→レイアウト→コンポーネント→モーションの順
    └── js/main.js             reveal / ヘッダー状態 / ハンバーガー / フォーム / 停止ボタン
```

## 改変の手順(推奨順)

1. トークン(:root)とフォント読み込みを案件用に差し替え、**この時点で一度ブラウザ確認**(配色の当たりを見る)
2. index.htmlをサイトマップに合わせて再構成(セクション増減、ナビ差し替え)
3. page-template/ を複製して下層を量産(multipage-guide.md のURL・共通パーツ規則に従う)
4. モーションの見せ場を追加(animation-patterns.md 以降)。基盤のrevealはそのまま使える
5. フォームの送信手段を forms.md で決めて action を実装
6. QA一式(qa_check.py → visual_qa.py → self-review.md)

## してはいけないこと

- style.cssを捨てて書き直す(トークン層とベース層には事故対策が入っている)
- 「シンプルな案件だから」とセクションを1種類のカードグリッドで埋める(最もAI感が出るパターン)
- テンプレの構造をそのまま流用して**文言だけ変えた別案件**を納品する(2案件目からはトークン+シグネチャー+構成を必ず引き直す)
