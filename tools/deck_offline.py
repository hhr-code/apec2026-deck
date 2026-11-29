#!/usr/bin/env python3
"""Download three.js next to a generated deck for offline playback.

Usage:
    python3 deck_offline.py deck.html
    python3 deck_offline.py deck.html --url <custom-three-module-url>
"""
from __future__ import annotations

import argparse
import re
import urllib.request
from pathlib import Path

DEFAULT_URL = "https://unpkg.com/three@0.187.0/build/three.module.js"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("deck")
    ap.add_argument("--url", default=DEFAULT_URL)
    args = ap.parse_args()
    deck = Path(args.deck)
    html = deck.read_text(encoding="utf-8")
    if 'from \'./three.module.js\'' not in html:
        raise SystemExit("deck 不是 --offline 模式生成的，先用 deck_build.py --offline 生成")
    target = deck.parent / "three.module.js"
    core = deck.parent / "three.core.js"
    base = args.url.rsplit("/", 1)[0]
    core_url = base + "/three.core.js"
    for url, path, marker in (
        (args.url, target, b"WebGLRenderer"),
        (core_url, core, b"Matrix4"),
    ):
        if path.exists():
            print(f"already exists: {path} ({path.stat().st_size} bytes)")
            continue
        req = urllib.request.Request(url, headers={"User-Agent": "3d-html-deck/1.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = resp.read()
        if len(payload) < 100_000 or marker not in payload:
            raise SystemExit(f"下载内容不像 three.js 文件（{url}），已放弃写入")
        path.write_bytes(payload)
        print(f"downloaded {path} ({len(payload)} bytes)")


if __name__ == "__main__":
    main()
