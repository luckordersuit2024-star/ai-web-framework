#!/usr/bin/env python3
"""
qa_check.py — 静的サイト納品前QAチェッカー
使い方: python qa_check.py <サイトのルートディレクトリ>

チェック内容:
  [FAIL] 修正必須 / [WARN] 要判断 / [INFO] 参考情報
  メタ情報 / 見出し / 画像 / リンク切れ / ダミーテキスト
  文字化け対策(BOM・meta charset・化け文字) / 孤立ページ(どこからもリンクされていない)
外部依存なし(Python標準ライブラリのみ)。
"""
import os
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

SKIP_PREFIX = ("http://", "https://", "//", "mailto:", "tel:", "#", "data:", "javascript:")
DUMMY_PAT = re.compile(r"lorem ipsum|ダミー|dummy text|TODO|FIXME|XXX:", re.IGNORECASE)
IMG_WARN_KB, IMG_FAIL_KB = 300, 500


class Issue:
    def __init__(self, level, file, msg):
        self.level, self.file, self.msg = level, file, msg


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.title = ""
        self.in_title = False
        self.metas = []          # list of dict(attrs)
        self.links = []          # (tag, attr, value)
        self.imgs = []           # dict(attrs)
        self.headings = []       # 'h1'..'h6'
        self.has_favicon = False
        self.buttons_no_label = 0
        self.text_chunks = []
        self._skip_text = 0      # inside script/style

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html" and "lang" in a:
            self.lang = a.get("lang")
        elif tag == "title":
            self.in_title = True
        elif tag == "meta":
            self.metas.append(a)
        elif tag == "link":
            rel = (a.get("rel") or "").lower()
            if "icon" in rel:
                self.has_favicon = True
            if a.get("href"):
                self.links.append(("link", "href", a["href"]))
        elif tag == "a" and a.get("href"):
            self.links.append(("a", "href", a["href"]))
        elif tag == "script" and a.get("src"):
            self.links.append(("script", "src", a["src"]))
            self._skip_text += 0
        elif tag == "img":
            self.imgs.append(a)
            if a.get("src"):
                self.links.append(("img", "src", a["src"]))
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append(tag)
        elif tag == "button":
            # テキストなし・aria-labelなしボタンの簡易検出は後段では困難なため属性のみ
            pass
        if tag in ("script", "style"):
            self._skip_text += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag in ("script", "style") and self._skip_text > 0:
            self._skip_text -= 1

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif self._skip_text == 0:
            self.text_chunks.append(data)


def meta_get(metas, key, value):
    for m in metas:
        if (m.get(key) or "").lower() == value:
            return m.get("content", "")
    return None


def check_html(path: Path, root: Path, issues: list, linked_pages: set, noindex_pages: set):
    rel = str(path.relative_to(root))
    try:
        raw = path.read_bytes()
    except Exception as e:
        issues.append(Issue("FAIL", rel, f"読み込み失敗: {e}"))
        return

    # --- エンコーディング(文字化け対策) ---
    if raw.startswith(b"\xef\xbb\xbf"):
        issues.append(Issue("FAIL", rel, "UTF-8 BOM付きで保存されている(BOMなしで保存し直す)"))
        raw = raw[3:]
    try:
        html = raw.decode("utf-8")
    except UnicodeDecodeError:
        issues.append(Issue("FAIL", rel, "UTF-8として読めない(Shift_JIS等の可能性。UTF-8に変換必須)"))
        html = raw.decode("utf-8", errors="replace")
    if "\ufffd" in html:
        issues.append(Issue("FAIL", rel, "化け文字(U+FFFD '\ufffd')が含まれている(エンコーディング事故の痕跡)"))
    head_1k = html[:1024].lower()
    m_cs = re.search(r'<meta\s+charset\s*=\s*["\']?([\w-]+)', html, re.IGNORECASE)
    if not m_cs:
        issues.append(Issue("FAIL", rel, '<meta charset="UTF-8"> がない(文字化けの原因)'))
    else:
        if m_cs.group(1).lower() not in ("utf-8", "utf8"):
            issues.append(Issue("FAIL", rel, f"charsetがUTF-8でない: {m_cs.group(1)}"))
        if "charset" not in head_1k:
            issues.append(Issue("WARN", rel, "meta charset が先頭1024バイト内にない(<head>の先頭に移動する)"))
    p = PageParser()
    try:
        p.feed(html)
    except Exception as e:
        issues.append(Issue("WARN", rel, f"HTML解析エラー(構文を確認): {e}"))

    # --- 基本メタ ---
    title = p.title.strip()
    if not title:
        issues.append(Issue("FAIL", rel, "<title> がない/空"))
    elif len(title) > 60:
        issues.append(Issue("WARN", rel, f"<title> が長い({len(title)}文字): 60文字以内推奨"))
    if not p.lang:
        issues.append(Issue("FAIL", rel, '<html> に lang 属性がない(lang="ja")'))
    if meta_get(p.metas, "name", "viewport") is None:
        issues.append(Issue("FAIL", rel, "viewport メタタグがない(スマホ表示が壊れる)"))
    desc = meta_get(p.metas, "name", "description")
    if desc is None or not desc.strip():
        issues.append(Issue("WARN", rel, "meta description がない"))
    is_noindex = bool(re.search(r'<meta[^>]+name=["\']robots["\'][^>]+noindex', html, re.IGNORECASE))
    if is_noindex:
        noindex_pages.add(path.resolve())
    if not is_noindex:  # noindexページ(サンクス等)はOGP不要
        for prop in ("og:title", "og:image"):
            if meta_get(p.metas, "property", prop) is None:
                issues.append(Issue("WARN", rel, f"OGP {prop} がない(SNSシェア時の見た目)"))
    if not p.has_favicon:
        issues.append(Issue("WARN", rel, "favicon の link がない"))

    # --- 見出し構造 ---
    h1s = [h for h in p.headings if h == "h1"]
    if len(h1s) == 0:
        issues.append(Issue("WARN", rel, "h1 がない"))
    elif len(h1s) > 1:
        issues.append(Issue("WARN", rel, f"h1 が {len(h1s)} 個ある"))
    prev = 0
    for h in p.headings:
        n = int(h[1])
        if prev and n > prev + 1:
            issues.append(Issue("WARN", rel, f"見出し階層が飛んでいる (h{prev}→h{n})"))
            break
        prev = n

    # --- 画像 ---
    for img in p.imgs:
        src = img.get("src", "(src不明)")
        if "alt" not in img:
            issues.append(Issue("FAIL", rel, f"img に alt 属性がない: {src}"))
        if "width" not in img or "height" not in img:
            issues.append(Issue("WARN", rel, f"img に width/height がない(レイアウトシフトの原因): {src}"))

    # --- リンク切れ ---
    for tag, attr, url in p.links:
        u = url.strip()
        if not u or u.startswith(SKIP_PREFIX):
            continue
        u = u.split("#")[0].split("?")[0]
        if not u:
            continue
        target = (root / u.lstrip("/")) if u.startswith("/") else (path.parent / u)
        try:
            target = target.resolve()
        except Exception:
            continue
        if target.is_dir():
            target = target / "index.html"
        if not target.exists():
            issues.append(Issue("FAIL", rel, f"リンク切れ <{tag} {attr}>: {url}"))
        elif tag == "a" and target.suffix.lower() == ".html":
            linked_pages.add(target)

    # --- ダミーテキスト ---
    text = " ".join(p.text_chunks)
    m = DUMMY_PAT.search(text)
    if m:
        issues.append(Issue("FAIL", rel, f"ダミーテキスト/作業メモが残っている: '{m.group(0)}'"))
    n_dummy = len(re.findall(r"data-dummy", html))
    if n_dummy:
        issues.append(Issue("FAIL", rel, f"スターターの仮テキスト(data-dummy)が {n_dummy} 箇所残っている(実コピーに差し替え、属性を除去)"))

    # --- JSON-LD構文(壊れた構造化データは無いのと同じ) ---
    for m in re.finditer(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>',
                         html, re.IGNORECASE | re.DOTALL):
        try:
            json.loads(m.group(1))
        except Exception as e:
            issues.append(Issue("FAIL", rel, f"JSON-LD(構造化データ)の構文エラー: {e}"))

    # --- canonical(noindexページには不要) ---
    if not is_noindex and not re.search(r'<link[^>]+rel=["\']canonical["\']', html, re.IGNORECASE):
        issues.append(Issue("INFO", rel, "canonical がない(公開案件では seo-analytics.md に従い設置)"))


def check_css(path: Path, root: Path, issues: list, site_state: dict):
    rel = str(path.relative_to(root))
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        issues.append(Issue("WARN", rel, "UTF-8 BOM付きで保存されている(BOMなし推奨)"))
    css = raw.decode("utf-8", errors="replace")
    if re.search(r"content\s*:\s*[\"'][^\"']*[぀-ヿ一-鿿]", css) and "@charset" not in css:
        issues.append(Issue("WARN", rel, 'CSSのcontentに日本語があるのに @charset "UTF-8"; がない(化けの原因)'))
    if re.search(r"@keyframes|transition\s*:|animation\s*:", css):
        site_state["has_animation"] = True
    if "prefers-reduced-motion" in css:
        site_state["has_reduced_motion"] = True
    if ":focus-visible" in css or ":focus" in css:
        site_state["has_focus_style"] = True
    m = DUMMY_PAT.search(css)
    if m and m.group(0).upper() not in ("TODO", "FIXME", "XXX:"):
        issues.append(Issue("WARN", rel, f"ダミー文字列: '{m.group(0)}'"))
    for m in re.finditer(r"/\*.*?(TODO|FIXME).*?\*/", css, re.IGNORECASE | re.DOTALL):
        issues.append(Issue("WARN", rel, "TODO/FIXME コメントが残っている"))
        break


def check_js(path: Path, root: Path, issues: list, site_state: dict):
    rel = str(path.relative_to(root))
    js = path.read_text(encoding="utf-8", errors="replace")
    n = len(re.findall(r"console\.(log|debug)\(", js))
    if n:
        issues.append(Issue("WARN", rel, f"console.log/debug が {n} 箇所残っている"))
    if re.search(r"(TODO|FIXME)", js):
        issues.append(Issue("WARN", rel, "TODO/FIXME コメントが残っている"))
    if re.search(r"gsap|ScrollTrigger|IntersectionObserver", js):
        site_state["has_animation"] = True
    if "prefers-reduced-motion" in js:
        site_state["has_reduced_motion"] = True


def check_images(root: Path, issues: list):
    for p in root.rglob("*"):
        if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
            kb = p.stat().st_size / 1024
            rel = str(p.relative_to(root))
            if kb > IMG_FAIL_KB:
                issues.append(Issue("FAIL", rel, f"画像が重すぎる ({kb:.0f}KB > {IMG_FAIL_KB}KB): 圧縮必須"))
            elif kb > IMG_WARN_KB:
                issues.append(Issue("WARN", rel, f"画像が重い ({kb:.0f}KB): 圧縮推奨"))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    root = Path(sys.argv[1]).resolve()
    if not root.is_dir():
        print(f"エラー: ディレクトリが見つかりません: {root}")
        sys.exit(2)

    issues: list[Issue] = []
    site_state = {"has_animation": False, "has_reduced_motion": False, "has_focus_style": False}

    html_files = sorted(root.rglob("*.html"))
    if not html_files:
        print(f"エラー: {root} に .html ファイルがありません")
        sys.exit(2)
    linked_pages: set = set()
    noindex_pages: set = set()
    for f in html_files:
        check_html(f, root, issues, linked_pages, noindex_pages)

    # --- 孤立ページ(どこからも <a> でリンクされていない) ---
    if len(html_files) > 1:
        entry = (root / "index.html").resolve()
        for f in html_files:
            fr = f.resolve()
            if fr == entry or fr in noindex_pages:  # 入口とnoindex(サンクス等)は除外
                continue
            if fr not in linked_pages:
                issues.append(Issue("WARN", str(f.relative_to(root)),
                                    "孤立ページ: どのページからも <a> でリンクされていない(ナビ・導線を確認)"))
    for f in sorted(root.rglob("*.css")):
        check_css(f, root, issues, site_state)
    for f in sorted(root.rglob("*.js")):
        check_js(f, root, issues, site_state)
    check_images(root, issues)

    if site_state["has_animation"] and not site_state["has_reduced_motion"]:
        issues.append(Issue("WARN", "(サイト全体)", "アニメーションがあるのに prefers-reduced-motion 対応がない"))
    if not site_state["has_focus_style"]:
        issues.append(Issue("INFO", "(サイト全体)", ":focus / :focus-visible スタイルが見当たらない(キーボード操作の確認を)"))

    # --- レポート ---
    order = {"FAIL": 0, "WARN": 1, "INFO": 2}
    issues.sort(key=lambda i: (order[i.level], i.file))
    counts = {"FAIL": 0, "WARN": 0, "INFO": 0}
    print("=" * 64)
    print(f" QAレポート: {root.name}  (HTML {len(html_files)}ページ)")
    print("=" * 64)
    if not issues:
        print(" 問題は検出されませんでした。")
    for i in issues:
        counts[i.level] += 1
        print(f" [{i.level}] {i.file}\n         {i.msg}")
    print("-" * 64)
    print(f" FAIL: {counts['FAIL']}  /  WARN: {counts['WARN']}  /  INFO: {counts['INFO']}")
    print(" ※ 機械チェックで拾えない項目は references/qa-checklist.md で人間確認")
    sys.exit(1 if counts["FAIL"] else 0)


if __name__ == "__main__":
    main()
