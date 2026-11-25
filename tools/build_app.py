"""Build www/ (the web code bundled inside the iOS and Android apps) from the website files.

Everything the app needs is copied in, so no code is downloaded at run time (App Store rule 2.5.2):
  - pages, static/ and data/ from the site
  - PeerJS from node_modules (same version as the website, so app and web players can share rooms)
  - the QR code library (from node_modules/qrcodejs if present, else downloaded once from cdnjs)
  - fonts from @fontsource packages instead of Google Fonts
  - app/native.js (status bar, haptics, daily reminder, offline content), injected into every page

Run after `npm install`:  python tools/build_app.py
"""
import json
import re
import shutil
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WWW = ROOT / "www"
NM = ROOT / "node_modules"
PAGES = ["index.html", "play.html", "host.html", "solo.html", "quizmaster.html", "privacy.html"]
QR_URL = "https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js"
FONTS = {  # package -> css files to include
    "bebas-neue": ["400.css"],
    "lalezar": ["400.css"],
    "rubik": ["400.css", "500.css", "600.css", "700.css", "800.css"],
}


def fail(msg):
    print("ERROR:", msg)
    sys.exit(1)


def vendor():
    out = WWW / "vendor"
    out.mkdir(parents=True)
    peer = NM / "peerjs" / "dist" / "peerjs.min.js"
    if not peer.exists():
        fail("node_modules/peerjs missing: run `npm install` first")
    shutil.copy(peer, out / "peerjs.min.js")

    qr_local = NM / "qrcodejs" / "qrcode.min.js"
    if qr_local.exists():
        shutil.copy(qr_local, out / "qrcode.min.js")
    else:
        with urllib.request.urlopen(QR_URL, timeout=30) as r:
            body = r.read()
        if b"QRCode" not in body:
            fail("unexpected content from " + QR_URL)
        (out / "qrcode.min.js").write_bytes(body)

    imports = []
    for pkg, css_files in FONTS.items():
        src = NM / "@fontsource" / pkg
        if not src.exists():
            fail(f"node_modules/@fontsource/{pkg} missing: run `npm install` first")
        dst = out / "fonts" / pkg
        shutil.copytree(src / "files", dst / "files")
        for css in css_files:
            shutil.copy(src / css, dst / css)
            imports.append(f'@import url("fonts/{pkg}/{css}");')
    (out / "fonts.css").write_text("\n".join(imports) + "\n", encoding="utf-8")


GOOGLE_FONTS = re.compile(r'\s*<link rel="preconnect" href="https://fonts\.googleapis\.com">\s*\n'
                          r'\s*<link href="https://fonts\.googleapis\.com/css2[^"]*" rel="stylesheet">')
CDN_SCRIPTS = {
    "https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js": "vendor/qrcode.min.js",
    "https://unpkg.com/peerjs@1.5.4/dist/peerjs.min.js": "vendor/peerjs.min.js",
}


def rewrite_page(name):
    src = ROOT / name
    if not src.exists():
        fail(f"{name} not found")
    html = src.read_text(encoding="utf-8")
    html, n = GOOGLE_FONTS.subn('\n  <link rel="stylesheet" href="vendor/fonts.css">', html)
    if n != 1 and "fonts.googleapis.com" in html:
        fail(f"{name}: could not replace the Google Fonts link")
    for url, local in CDN_SCRIPTS.items():
        html = html.replace(f'src="{url}"', f'src="{local}"')
    if re.search(r'<script[^>]+src="https?://', html) or "fonts.googleapis.com" in html:
        fail(f"{name}: still loads code or fonts from the internet")
    if "</head>" not in html:
        fail(f"{name}: no </head>")
    html = html.replace("</head>", '  <script src="native.js"></script>\n</head>', 1)
    (WWW / name).write_text(html, encoding="utf-8")


def main():
    if WWW.exists():
        shutil.rmtree(WWW)
    WWW.mkdir()
    vendor()
    for page in PAGES:
        rewrite_page(page)
    shutil.copytree(ROOT / "static", WWW / "static")
    (WWW / "data").mkdir()
    for f in ["questions.json", "players.json", "quizzes.json"]:
        json.loads((ROOT / "data" / f).read_text(encoding="utf-8"))  # must be valid
        shutil.copy(ROOT / "data" / f, WWW / "data" / f)
    (WWW / "data" / "clubs.json").write_text("{}\n", encoding="utf-8")  # no club crests in the app
    shutil.copy(ROOT / "app" / "native.js", WWW / "native.js")
    files = sum(1 for p in WWW.rglob("*") if p.is_file())
    size = sum(p.stat().st_size for p in WWW.rglob("*") if p.is_file())
    print(f"OK  www/ built: {files} files, {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
