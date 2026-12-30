#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""JDrum PWA 아이콘 (icon-192.png · icon-512.png) — Pillow로 직접 그린다.
검은 바탕(#111111) + 흰 드럼 헤드 링 · 러그 점 10개 + 아래 'JDrum' 글자.
maskable 로도 쓸 수 있게 내용을 가운데 80% 안전 영역에 둔다."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "icons"
OUT.mkdir(exist_ok=True)
BG = (17, 17, 17, 255)       # #111111
FG = (255, 255, 255, 255)
RED = (226, 69, 56, 255)      # #E24538
FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

S = 1024                      # 4x 슈퍼샘플링 후 줄인다
img = Image.new("RGBA", (S, S), BG)
d = ImageDraw.Draw(img)

cx, cy = S // 2, int(S * 0.43)
R = int(S * 0.235)
# 드럼 헤드 링 (굵은 흰 원)
d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=FG, width=int(S * 0.032))
# 안쪽 작은 원 (헤드 중심 표식)
r2 = int(S * 0.085)
d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], fill=RED)
# 러그(조임 나사) 10개
import math
lugs = 10
rl = int(R * 1.22)
lr = int(S * 0.028)
for i in range(lugs):
    a = -math.pi / 2 + i * (2 * math.pi / lugs)
    x = cx + rl * math.cos(a)
    y = cy + rl * math.sin(a)
    d.ellipse([x - lr, y - lr, x + lr, y + lr], fill=FG)

# 'JDrum' 글자
font = ImageFont.truetype(FONT_BOLD, int(S * 0.155))
txt = "JDrum"
bb = d.textbbox((0, 0), txt, font=font)
tw, th = bb[2] - bb[0], bb[3] - bb[1]
ty = int(S * 0.76) - th // 2 - bb[1]
d.text(((S - tw) // 2 - bb[0], ty), txt, font=font, fill=FG)

for size in (512, 192):
    out = img.resize((size, size), Image.LANCZOS)
    if size == 192:
        out = out.convert("P", palette=Image.ADAPTIVE, colors=32).convert("RGBA")
    out.save(OUT / f"icon-{size}.png", "PNG", optimize=True)
    print(f"icons/icon-{size}.png", (OUT / f"icon-{size}.png").stat().st_size, "bytes")

# 미리보기용 192 이미지 한 장 남기기
img.resize((256, 256), Image.LANCZOS).save(HERE / "icon_preview.png")
