#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""JDrum PWA 아이콘 — Pillow로 직접 그린다.

  · icons/icon-192.png          (192×192, purpose any)
  · icons/icon-512.png          (512×512, purpose any — Play Store 스토어 아이콘 원본)
  · icons/icon-maskable-512.png (512×512, purpose maskable — 안드로이드 적응형 아이콘)

디자인: 검은 바탕(#111111) + 흰 드럼 헤드 링 · 러그 점 10개 + 가운데 빨간 헤드 점(#E24538).
  · any 아이콘은 아래에 'JDrum' 글자를 넣는다.
  · maskable 아이콘은 원형으로 잘려도 안전하도록(지름 80% 안전 영역) 글자 없이
    드럼 무늬만 가운데에 둔다. 바탕색은 모서리까지 꽉 채운다.
"""
import math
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


def draw_drum(d, cx, cy, R):
    """드럼 헤드 링(굵은 흰 원) + 가운데 빨간 점 + 러그(조임 나사) 10개."""
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=FG, width=int(S * 0.032))
    r2 = int(R * 0.36)        # 헤드 중심 표식 (기본 R=0.235S → 0.085S)
    d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], fill=RED)
    lugs = 10
    rl = int(R * 1.22)
    lr = int(S * 0.028)
    for i in range(lugs):
        a = -math.pi / 2 + i * (2 * math.pi / lugs)
        x = cx + rl * math.cos(a)
        y = cy + rl * math.sin(a)
        d.ellipse([x - lr, y - lr, x + lr, y + lr], fill=FG)


def save(img, name, size, palette32=False):
    out = img.resize((size, size), Image.LANCZOS)
    if palette32:
        out = out.convert("P", palette=Image.ADAPTIVE, colors=32).convert("RGBA")
    out.save(OUT / name, "PNG", optimize=True)
    print(f"icons/{name}", (OUT / name).stat().st_size, "bytes")


# ── 1) any 아이콘 (글자 포함) ────────────────────────────────
img = Image.new("RGBA", (S, S), BG)
d = ImageDraw.Draw(img)
cx, cy = S // 2, int(S * 0.43)
draw_drum(d, cx, cy, int(S * 0.235))

font = ImageFont.truetype(FONT_BOLD, int(S * 0.155))
txt = "JDrum"
bb = d.textbbox((0, 0), txt, font=font)
tw, th = bb[2] - bb[0], bb[3] - bb[1]
ty = int(S * 0.76) - th // 2 - bb[1]
d.text(((S - tw) // 2 - bb[0], ty), txt, font=font, fill=FG)

save(img, "icon-512.png", 512)
save(img, "icon-192.png", 192, palette32=True)
img.resize((256, 256), Image.LANCZOS).save(HERE / "icon_preview.png")

# ── 2) maskable 아이콘 (글자 없이 가운데 무늬만 · 모서리까지 바탕색) ──
m = Image.new("RGBA", (S, S), BG)
dm = ImageDraw.Draw(m)
# maskable 안전 영역 = 가운데 원(반지름 0.4S). 무늬 바깥 반지름 0.235*1.22+0.028 = 0.315S → 안전.
draw_drum(dm, S // 2, S // 2, int(S * 0.235))
save(m, "icon-maskable-512.png", 512)
