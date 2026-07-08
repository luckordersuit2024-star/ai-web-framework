#!/usr/bin/env python3
"""
build_singlefile.py — サイト一式から共有用の1ファイルHTMLを生成する
使い方: python build_singlefile.py <サイトのルートディレクトリ> <出力パス.html>

やること:
  - <link rel="stylesheet" href="ローカルcss"> をインライン<style>化
  - <script src="ローカルjs"> をインライン<script>化(CDNはそのまま残す)
  - ローカルfavicon(svg)をdata URI化、apple-touch-icon等のローカルlinkを除去
標準ライブラリのみ。
"""
import base64
import re
import sys
from pathlib import Path


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    root = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2]).resolve()
    index = root / "index.html"
    if not index.exists():
        print(f"エラー: {index} がありません")
        sys.exit(2)
    html = index.read_text(encoding="utf-8")

    # ローカルCSSのインライン化
    for m in re.finditer(r'<link[^>]+rel="stylesheet"[^>]+href="([^"]+)"[^>]*>', html):
        href = m.group(1)
        if href.startswith(("http:", "https:", "//")):
            continue
        p = root / href.lstrip("./")
        if p.exists():
            html = html.replace(m.group(0), "<style>\n" + p.read_text(encoding="utf-8") + "\n</style>")

    # ローカルJSのインライン化
    for m in re.finditer(r'<script[^>]+src="([^"]+)"[^>]*></script>', html):
        src = m.group(1)
        if src.startswith(("http:", "https:", "//")):
            continue
        p = root / src.lstrip("./")
        if p.exists():
            html = html.replace(m.group(0), "<script>\n" + p.read_text(encoding="utf-8") + "\n</script>")

    # SVG faviconのdata URI化
    for m in re.finditer(r'<link[^>]+rel="icon"[^>]+href="([^"]+\.svg)"[^>]*>', html):
        p = root / m.group(1).lstrip("./")
        if p.exists():
            b64 = base64.b64encode(p.read_bytes()).decode()
            html = html.replace(
                m.group(0),
                f'<link rel="icon" href="data:image/svg+xml;base64,{b64}" type="image/svg+xml">',
            )

    # 残るローカル参照のlink(apple-touch-icon等)を除去
    html = re.sub(
        r'[ \t]*<link[^>]+href="(?!https?:|//|data:)[^"]+\.(png|ico|jpg|webp)"[^>]*>\n?',
        "",
        html,
    )

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"生成: {out} ({len(html)} bytes)")
    print("※ CDN読み込みが残っているため、開くにはオンライン環境が必要です")


if __name__ == "__main__":
    main()
