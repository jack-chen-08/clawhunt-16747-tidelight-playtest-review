#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify.py 的支撑层：本地静态服务 + headless Chromium + 画布像素工具。"""
import functools
import glob
import http.server
import os
import socketserver
import threading


def find_chromium():
    pats = ["chromium-*/chrome-linux64/chrome", "chromium-*/chrome-linux/chrome",
            "chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell"]
    cands = []
    for p in pats:
        cands += sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/" + p)))
    return cands[-1] if cands else None


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a, **k):
        return


class _Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


class StaticServer:
    """把候选根目录挂到 127.0.0.1:<port>（ES module 需 http，file:// 会被 CORS 拦）。"""

    def __init__(self, root):
        self.root = os.path.abspath(root)

    def __enter__(self):
        handler = functools.partial(_QuietHandler, directory=self.root)
        self.srv = _Server(("127.0.0.1", 0), handler)
        self.port = self.srv.server_address[1]
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.srv.shutdown()
        self.srv.server_close()


class Page:
    def __init__(self, root, viewport=(1500, 1000)):
        from playwright.sync_api import sync_playwright
        self.srv = StaticServer(root).__enter__()
        self.pw = sync_playwright().start()
        exe = find_chromium()
        args = ["--no-sandbox", "--font-render-hinting=none", "--disable-lcd-text"]
        self.browser = self.pw.chromium.launch(executable_path=exe, args=args) if exe else self.pw.chromium.launch(args=args)
        self.page = self.browser.new_page(viewport={"width": viewport[0], "height": viewport[1]})
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("console", lambda m: self.errors.append("console:" + m.text)
                     if m.type == "error" and "favicon" not in m.text else None)
        self.page.goto("http://127.0.0.1:%d/index.html" % self.srv.port)
        self.page.wait_for_function("window.__LAB_READY === true", timeout=20000)

    def ev(self, expr):
        return self.page.evaluate(expr)

    def close(self):
        try:
            self.browser.close()
        finally:
            self.pw.stop()
            self.srv.__exit__(None, None, None)


PIX_JS = """([sel, x, y, r]) => {
  const c = document.querySelector(sel);
  const ctx = c.getContext('2d');
  const w = c.width, h = c.height;
  const x0 = Math.max(0, Math.round(x - r)), x1 = Math.min(w - 1, Math.round(x + r));
  const y0 = Math.max(0, Math.round(y - r)), y1 = Math.min(h - 1, Math.round(y + r));
  const d = ctx.getImageData(x0, y0, x1 - x0 + 1, y1 - y0 + 1).data;
  const out = [];
  for (let i = 0; i < d.length; i += 4) out.push([d[i], d[i + 1], d[i + 2]]);
  return out;
}"""

COLORS_JS = """(sel) => {
  const c = document.querySelector(sel);
  const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
  const s = new Set();
  for (let i = 0; i < d.length; i += 4 * 89) s.add(d[i] + ',' + d[i + 1] + ',' + d[i + 2]);
  return s.size;
}"""


def hex2rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def near(a, b, tol=12):
    return all(abs(int(a[i]) - int(b[i])) <= tol for i in range(3))


def pixels(pg, sel, x, y, r=3):
    return pg.page.evaluate(PIX_JS, [sel, x, y, r])


def has_color(pg, sel, x, y, rgb, r=6, tol=12):
    return any(near(p, rgb, tol) for p in pixels(pg, sel, x, y, r))


def count_color(pg, sel, rgb, tol=14, step=97):
    return pg.page.evaluate(
        """([sel, rgb, tol, step]) => {
          const c = document.querySelector(sel);
          const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
          let n = 0, tot = 0;
          for (let i = 0; i < d.length; i += 4 * step) {
            tot++;
            if (Math.abs(d[i]-rgb[0])<=tol && Math.abs(d[i+1]-rgb[1])<=tol && Math.abs(d[i+2]-rgb[2])<=tol) n++;
          }
          return [n, tot];
        }""", [sel, list(rgb), tol, step])
