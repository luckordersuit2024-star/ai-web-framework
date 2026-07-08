#!/usr/bin/env python3
"""
visual_qa.py — スクリーンショット+機械検査による視覚QA
使い方: python visual_qa.py <サイトのルートディレクトリ> [--out shots] [--widths 375,768,1440]

やること(全HTMLページ × 全幅):
  1. フルページスクリーンショットを保存(実装者は必ずこれを目視し self-review.md で採点する)
  2. 機械検査:
     [FAIL] コンソールエラー / ページ内JS例外
     [FAIL] 横スクロール発生(はみ出し要素の特定つき)
     [FAIL] 読み込み失敗画像(404等)
     [WARN] 拡大表示されてぼやけている画像(実解像度 < 表示解像度)
     [WARN] ビューポート内でのテキストはみ出し(overflow検出)

必要: pip install playwright && python -m playwright install chromium
(Playwrightが無い環境ではインストール手順を表示して終了する)
"""
import argparse
import http.server
import socket
import socketserver
import sys
import threading
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("Playwright が必要です。以下を実行してから再実行してください:")
    print("  pip install playwright && python -m playwright install chromium")
    print("(インストールできない環境では self-review.md の手動手順で代替する)")
    sys.exit(2)

JS_CHECKS = """
() => {
  const dpr = window.devicePixelRatio || 1;
  const res = { overflowX: false, offenders: [], brokenImgs: [], blurryImgs: [], clipped: [] };

  // 横スクロール
  const docW = document.documentElement.scrollWidth;
  if (docW > window.innerWidth + 1) {
    res.overflowX = true;
    // はみ出している要素を特定
    document.querySelectorAll('body *').forEach(el => {
      const r = el.getBoundingClientRect();
      if (r.right > window.innerWidth + 1 && r.width > 0 && res.offenders.length < 8) {
        const id = el.id ? '#' + el.id : '';
        const cls = el.className && typeof el.className === 'string'
          ? '.' + el.className.trim().split(/\\s+/).slice(0,2).join('.') : '';
        res.offenders.push(el.tagName.toLowerCase() + id + cls + ` (right=${Math.round(r.right)})`);
      }
    });
  }

  // 画像: 読み込み失敗 / 拡大ぼやけ
  document.querySelectorAll('img').forEach(img => {
    const src = (img.getAttribute('src') || '').slice(0, 80);
    if (img.complete && img.naturalWidth === 0) {
      res.brokenImgs.push(src);
    } else if (img.naturalWidth > 0) {
      const shownW = img.getBoundingClientRect().width * dpr;
      if (shownW > img.naturalWidth * 1.15) {  // 15%超の拡大は劣化とみなす
        res.blurryImgs.push(`${src} (実寸${img.naturalWidth}px < 必要${Math.round(shownW)}px)`);
      }
    }
  });

  // テキストのはみ出し(overflow, 見出し系のみ簡易チェック)
  document.querySelectorAll('h1,h2,h3,p,a,li,dt,dd,th,td,button').forEach(el => {
    if (el.scrollWidth > el.clientWidth + 2 && res.clipped.length < 8) {
      const st = getComputedStyle(el);
      if (st.overflowX !== 'visible' && st.textOverflow !== 'ellipsis') {
        res.clipped.push(el.tagName.toLowerCase() + ': "' + (el.textContent||'').trim().slice(0,24) + '…"');
      }
    }
  });
  return res;
}
"""


def serve(root: Path):
    """サイトをローカル配信(ルート絶対パス対応のため)"""
    handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=str(root), **kw)
    with socket.socket() as s:
        s.bind(("", 0))
        port = s.getsockname()[1]
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("site", help="サイトのルートディレクトリ")
    ap.add_argument("--out", default="visual-qa", help="スクショ出力先")
    ap.add_argument("--widths", default="375,768,1440")
    args = ap.parse_args()

    root = Path(args.site).resolve()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    widths = [int(w) for w in args.widths.split(",")]
    pages = sorted(root.rglob("*.html"))
    if not pages:
        print(f"エラー: {root} に .html がありません")
        sys.exit(2)

    httpd, port = serve(root)
    fails, warns, shots = [], [], []

    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as e:
            print("Chromiumを起動できません。以下を実行してから再実行してください:")
            print("  python -m playwright install chromium")
            print(f"(詳細: {e})")
            print("(インストールできない環境では self-review.md の手動手順で代替する)")
            httpd.shutdown()
            sys.exit(2)
        for page_file in pages:
            rel = page_file.relative_to(root)
            url = f"http://127.0.0.1:{port}/{rel.as_posix()}"
            slug = str(rel).replace("/", "_").replace("\\", "_").removesuffix(".html").removesuffix("_index") or "index"
            for w in widths:
                ctx = browser.new_context(viewport={"width": w, "height": 900}, device_scale_factor=2)
                pg = ctx.new_page()
                console_errors = []
                pg.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                pg.on("pageerror", lambda e: console_errors.append(str(e)))
                try:
                    pg.goto(url, wait_until="networkidle", timeout=20000)
                except Exception as e:
                    fails.append((rel, w, f"ページ読み込み失敗: {e}"))
                    ctx.close()
                    continue
                pg.wait_for_timeout(600)  # 初期アニメを待つ
                # リビール系(IntersectionObserver/ScrollTrigger)を発火させるため最下部まで段階スクロール
                pg.evaluate("""async () => {
                  document.documentElement.style.scrollBehavior = 'auto';  // smoothだと段階スクロールが届かない
                  const step = window.innerHeight * 0.8;
                  for (let y = 0; y <= document.documentElement.scrollHeight; y += step) {
                    window.scrollTo(0, y);
                    await new Promise(r => setTimeout(r, 150));
                  }
                  window.scrollTo(0, 0);
                }""")
                pg.wait_for_timeout(900)  # 発火したtransitionの完了を待つ
                r = pg.evaluate(JS_CHECKS)

                tag = f"{rel} @{w}px"
                for msg in console_errors:
                    fails.append((rel, w, f"コンソールエラー: {msg[:160]}"))
                if r["overflowX"]:
                    fails.append((rel, w, "横スクロール発生。はみ出し: " + "; ".join(r["offenders"])))
                for s in r["brokenImgs"]:
                    fails.append((rel, w, f"画像の読み込み失敗: {s}"))
                for s in r["blurryImgs"]:
                    warns.append((rel, w, f"画像が拡大されぼやけている: {s}"))
                for s in r["clipped"]:
                    warns.append((rel, w, f"テキストが見切れている可能性: {s}"))

                shot = out / f"{slug}_{w}.png"
                pg.screenshot(path=str(shot), full_page=True)
                shots.append(shot)
                ctx.close()
        browser.close()
    httpd.shutdown()

    print("=" * 64)
    print(f" Visual QAレポート: {root.name} ({len(pages)}ページ × {len(widths)}幅)")
    print("=" * 64)
    for relf, w, msg in fails:
        print(f" [FAIL] {relf} @{w}px\n         {msg}")
    for relf, w, msg in warns:
        print(f" [WARN] {relf} @{w}px\n         {msg}")
    if not fails and not warns:
        print(" 機械検査での問題は検出されませんでした。")
    print("-" * 64)
    print(f" FAIL: {len(fails)} / WARN: {len(warns)}")
    print(f" スクショ {len(shots)}枚 → {out}/")
    print(" ※ ここからが本番: 全スクショを目視し references/self-review.md で採点すること。")
    print("   機械検査は「壊れている」しか拾えない。「粗い・ダサい」は目でしか拾えない。")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
