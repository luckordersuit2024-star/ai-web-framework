#!/usr/bin/env python3
"""
generate_sitemap.py — sitemap.xml と robots.txt の自動生成
使い方: python generate_sitemap.py <サイトのルートディレクトリ> <本番URL>
例:     python generate_sitemap.py site/ https://example.com

- 全 .html を走査してURL化(index.html はディレクトリURLに正規化)
- noindex指定ページ・404・_template等は除外
- 既存の robots.txt があれば Sitemap行だけ追記(壊さない)
外部依存なし。
"""
import re
import sys
from datetime import date
from pathlib import Path

EXCLUDE_NAME = re.compile(r"(^_|^404|thanks)", re.IGNORECASE)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    root = Path(sys.argv[1]).resolve()
    base = sys.argv[2].rstrip("/")
    if not root.is_dir():
        print(f"エラー: ディレクトリが見つかりません: {root}")
        sys.exit(2)

    urls, skipped = [], []
    for f in sorted(root.rglob("*.html")):
        rel = f.relative_to(root)
        html = f.read_text(encoding="utf-8", errors="replace")
        if re.search(r'<meta[^>]+name=["\']robots["\'][^>]+noindex', html, re.IGNORECASE):
            skipped.append(f"{rel} (noindex)")
            continue
        if any(EXCLUDE_NAME.search(part) for part in rel.parts):
            skipped.append(f"{rel} (除外パターン)")
            continue
        if rel.name == "index.html":
            path = "/" + str(rel.parent).replace("\\", "/").rstrip(".") if str(rel.parent) != "." else ""
            url = f"{base}{path}/" if path else f"{base}/"
        else:
            url = f"{base}/" + str(rel).replace("\\", "/")
        urls.append(url)

    today = date.today().isoformat()
    body = "\n".join(
        f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>" for u in urls)
    (root / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{body}\n</urlset>\n", encoding="utf-8")

    robots = root / "robots.txt"
    sitemap_line = f"Sitemap: {base}/sitemap.xml"
    if robots.exists():
        txt = robots.read_text(encoding="utf-8", errors="replace")
        if "Sitemap:" not in txt:
            robots.write_text(txt.rstrip() + "\n" + sitemap_line + "\n", encoding="utf-8")
    else:
        robots.write_text(f"User-agent: *\nAllow: /\n{sitemap_line}\n", encoding="utf-8")

    print(f"sitemap.xml: {len(urls)} URL")
    for u in urls:
        print(f"  {u}")
    if skipped:
        print("除外:")
        for s in skipped:
            print(f"  {s}")
    print(f"robots.txt: {robots}")
    print("※ 本番URLが仮の場合、公開前チェックで差し替えること")


if __name__ == "__main__":
    main()
