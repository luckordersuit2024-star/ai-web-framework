#!/usr/bin/env python3
"""
generate_assets.py — favicon一式 + OGP画像の自動生成
使い方:
  # ロゴ画像から生成(推奨)
  python generate_assets.py --logo path/to/logo.png --out site/ --title "サイト名" --bg "#0e0e12" --accent "#e8ff47"
  # ロゴなし(頭文字/タイトル文字で生成)
  python generate_assets.py --out site/ --title "サイト名" --bg "#0e0e12" --fg "#ffffff" --accent "#e8ff47"

生成物:
  site/favicon.ico (32px, マルチサイズ)
  site/assets/img/common/apple-touch-icon.png (180px)
  site/assets/img/common/icon-192.png / icon-512.png (PWA/Android用)
  site/assets/img/common/ogp.png (1200x630)
要: Pillow。日本語はNoto Sans CJK(環境に無ければ英字のみ)。
生成後、HTMLへのlinkタグ例を出力する。
"""
import argparse
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Pillow が必要です: pip install Pillow --break-system-packages")
    sys.exit(2)

FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def load_font(size):
    for f in FONT_CANDIDATES:
        if Path(f).exists():
            try:
                return ImageFont.truetype(f, size)
            except Exception:
                continue
    return ImageFont.load_default()


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def make_icon_base(size, args, logo):
    """正方形アイコン画像を1枚作る"""
    im = Image.new("RGB", (size, size), hex_rgb(args.bg))
    if logo:
        lg = logo.copy()
        lg.thumbnail((int(size * 0.72), int(size * 0.72)), Image.LANCZOS)
        pos = ((size - lg.width) // 2, (size - lg.height) // 2)
        im.paste(lg, pos, lg if lg.mode == "RGBA" else None)
    else:
        d = ImageDraw.Draw(im)
        ch = (args.title or "S")[0]
        font = load_font(int(size * 0.6))
        bb = d.textbbox((0, 0), ch, font=font)
        d.text(((size - bb[2] + bb[0]) / 2 - bb[0], (size - bb[3] + bb[1]) / 2 - bb[1]),
               ch, font=font, fill=hex_rgb(args.accent))
    return im


def make_ogp(args, logo):
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), hex_rgb(args.bg))
    d = ImageDraw.Draw(im)
    # 上下にアクセントの細ライン(単色ベタのAI感を薄める最小の装飾)
    d.rectangle([0, 0, W, 8], fill=hex_rgb(args.accent))
    d.rectangle([0, H - 8, W, H], fill=hex_rgb(args.accent))
    y = H // 2
    if logo:
        lg = logo.copy()
        lg.thumbnail((520, 220), Image.LANCZOS)
        im.paste(lg, ((W - lg.width) // 2, H // 2 - lg.height - 10), lg if lg.mode == "RGBA" else None)
        y = H // 2 + 30
    title = args.title or "SITE"
    font = load_font(64 if len(title) <= 14 else 48)
    bb = d.textbbox((0, 0), title, font=font)
    d.text(((W - bb[2] + bb[0]) / 2, y if logo else (H - bb[3] + bb[1]) / 2),
           title, font=font, fill=hex_rgb(args.fg))
    if args.tagline:
        f2 = load_font(28)
        bb2 = d.textbbox((0, 0), args.tagline, font=f2)
        d.text(((W - bb2[2] + bb2[0]) / 2, (y if logo else (H + bb[3]) / 2) + 90),
               args.tagline, font=f2, fill=hex_rgb(args.fg))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="サイトのルートディレクトリ")
    ap.add_argument("--logo", help="ロゴ画像(PNG推奨・透過可)。原本は変更しない")
    ap.add_argument("--title", default="", help="サイト名(OGP・頭文字に使用)")
    ap.add_argument("--tagline", default="", help="OGPに入れる一言(任意)")
    ap.add_argument("--bg", default="#111111", help="背景色 hex")
    ap.add_argument("--fg", default="#ffffff", help="文字色 hex")
    ap.add_argument("--accent", default="#ffffff", help="アクセント色 hex")
    args = ap.parse_args()

    root = Path(args.out)
    common = root / "assets/img/common"
    common.mkdir(parents=True, exist_ok=True)
    logo = Image.open(args.logo).convert("RGBA") if args.logo else None

    # favicon.ico(16/32/48をマルチサイズで格納)
    base = make_icon_base(48, args, logo)
    base.save(root / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    make_icon_base(180, args, logo).save(common / "apple-touch-icon.png")
    make_icon_base(192, args, logo).save(common / "icon-192.png")
    make_icon_base(512, args, logo).save(common / "icon-512.png")
    make_ogp(args, logo).save(common / "ogp.png")

    print("生成完了:")
    for p in ["favicon.ico", "assets/img/common/apple-touch-icon.png",
              "assets/img/common/icon-192.png", "assets/img/common/icon-512.png",
              "assets/img/common/ogp.png"]:
        print(f"  {root / p}")
    print("""
<head>に入れるタグ(パス方式は案件に合わせて調整):
  <link rel="icon" href="/favicon.ico">
  <link rel="apple-touch-icon" href="/assets/img/common/apple-touch-icon.png">
  <meta property="og:image" content="https://example.com/assets/img/common/ogp.png">
※ ogp.pngは仮デザイン。本番前にデザインに合わせた画像への差し替えを検討(READMEに記載)。""")


if __name__ == "__main__":
    main()
