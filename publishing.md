# 公開(デプロイ)ガイド

原則: **この環境から本番への直接デプロイはしない**。ユーザーが自分で1〜2分で実行できる手順を
納品物(DEPLOY.md)として同梱し、チャットでも案内する。

## 共有・公開の3形態

| 形態 | 作るもの | 用途 |
|---|---|---|
| 1ファイル共有版 | `scripts/build_singlefile.py` で生成したHTML 1枚 | メール/Slack/LINEで送る。相手はダブルクリックで開ける |
| Netlify Drop | サイト一式のフォルダ | URLで公開したい(最速・無料) |
| GitHub Pages | Gitリポジトリ | Git管理・継続更新したい |

## 1ファイル共有版

```bash
python <このスキルのパス>/scripts/build_singlefile.py <サイトのルート> <出力パス.html>
```

CSS/JSをインライン化し、faviconをdata URI化、ローカル画像参照のlinkを除去する。
CDN読み込み(Three.js等)は残るため**オンライン必須**であることを相手に伝える。

## Netlify Drop 手順(DEPLOY.mdに書く内容)

1. https://app.netlify.com/drop を開く
2. サイトのフォルダをドラッグ&ドロップ
3. 発行されたURL(xxxx.netlify.app)を共有。アカウント登録するとURL永続化・名前変更可

## GitHub Pages 手順

1. リポジトリを作り、サイト一式をルートにpush
2. Settings → Pages → Branch: main / root → Save
3. `https://{user}.github.io/{repo}/`

## 公開前チェック(必ず案内)

- [ ] `og:url` / `og:image` を本番URLに差し替え
- [ ] ダミーリンク(`href="#"` のCTA等)の扱いを決めた
- [ ] 架空ブランド/デモの場合、その旨の表記が入っている
- [ ] qa_check.py がFAIL 0
