#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PDF → 인앱 악보 뷰어용 한 장짜리 세로 WebP (scores/{video_id}.webp).

`work/abcdrump-miniapp/make_scores.py` 의 render_song() 과 같은 규칙:
  · A4 쪽을 폭 1200px 로 렌더해 위아래로 이어 붙임
  · WebP lossy q=86 · method=6
  · 앱 뷰어는 이 한 장을 쪽별 .svfig 프레임에서 top:-(i-1)*100% 로 잘라 보여 준다.

단독 실행:  python3 tools/transcribe/make_score_webp.py <pdf> <out.webp>
"""
import sys
from pathlib import Path

import pymupdf
from PIL import Image

TARGET_W = 1200       # px — A4 폭 595.3pt 기준 약 145dpi
QUALITY = 86          # WebP 품질


def render_song(pdf_path, out_path):
    """PDF 전체 쪽을 폭 1200px 로 렌더해 위아래로 이어 붙인 WebP 한 장으로 저장."""
    pdf_path = Path(pdf_path)
    out_path = Path(out_path)
    doc = pymupdf.open(pdf_path)
    pages = []
    try:
        for page in doc:
            zoom = TARGET_W / page.rect.width
            pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
            pages.append(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
    finally:
        doc.close()
    w = max(p.width for p in pages)
    h = sum(p.height for p in pages)
    canvas = Image.new("RGB", (w, h), "white")
    y = 0
    for p in pages:
        canvas.paste(p, (0, y))
        y += p.height
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="WEBP", quality=QUALITY, method=6)
    return out_path, w, h, len(pages), out_path.stat().st_size


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    out, w, h, n, size = render_song(sys.argv[1], sys.argv[2])
    print(f"[webp] {out} {w}x{h} {n}쪽 {size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
