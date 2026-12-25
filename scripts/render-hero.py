#!/usr/bin/env python3
"""Render the official 1920x1080 hero banner (`assets/hero.webp`) and 10-plate
editorial wallpaper gallery grid (`screenshots/09-wallpapers-10x5k.webp`) for
Eroded Dreamscapes (`eroded-dreamscapes`), matching the Techaeris Omarchy
full-suite theme hub design language (`Middle Earth — The Darkened Realm`,
`OmarchyXP - Retro Series`, `OmarchyOSX Snow Leopard - Retro Series`).

Uses:
  - Refracted Ash palette (#0D0F12 Void Basalt, #161A20 Dust Slate, #262C36 Hairline Ash,
    #2CE6FF Spectral Cyan, #C06BFF Astral Violet, #FF5757 Prism Coral,
    #FFB020 Refractor Amber, #34E89E Prism Emerald, #F2F4F8 Chalk Bone)
  - Original plate artwork (center circular Prism medallion & subtle ambient wash)
  - Real live DP-5 desktop & terminal suite screenshots (left & right feature cards)
  - Crisp SVG + rsvg-convert vector typography (Montserrat + JetBrainsMono Nerd Font)
  - Required lockup: `ERODED DREAMSCAPES` / `THE REFRACTED VOID — VOLUME I` /
    `ORIGINAL ART BY TECHAERIS — SPECTRAL PRISM EDITION`

Run:
  uv run --with pillow python3 scripts/render-hero.py
"""

from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_HERO = REPO_ROOT / "assets" / "hero.webp"
OUT_GRID = REPO_ROOT / "screenshots" / "09-wallpapers-10x5k.webp"

MEDALLION_CANDIDATES = [
    REPO_ROOT / "backgrounds" / "raw" / "03-prism-in-the-fracture.jpg",
    REPO_ROOT / "backgrounds" / "03-prism-in-the-fracture.jpg",
]
BACKDROP_CANDIDATES = [
    REPO_ROOT / "backgrounds" / "raw" / "06-binary-monolith.jpg",
    REPO_ROOT / "backgrounds" / "06-binary-monolith.jpg",
]
LEFT_SHOT = REPO_ROOT / "screenshots" / "01-desktop-dp5.webp"
RIGHT_SHOT = REPO_ROOT / "screenshots" / "02-terminal-suite-dp5.webp"

PLATES_META = [
    ("01-plague-seer.jpg", "01-plague-seer  [ERODING • ART RIGHT]"),
    ("02-the-watcher.jpg", "02-the-watcher  [ERODING • ART LEFT]"),
    ("03-prism-in-the-fracture.jpg", "03-prism-in-the-fracture  [ERODING • ART RIGHT]"),
    ("04-procession-of-dust.jpg", "04-procession-of-dust  [FULL-BLEED LANDSCAPE]"),
    ("05-the-smoking-vessel.jpg", "05-the-smoking-vessel  [ERODING • ART RIGHT]"),
    ("06-binary-monolith.jpg", "06-binary-monolith  [ERODING • ART LEFT]"),
    ("07-twin-sentinels.jpg", "07-twin-sentinels  [FULL-BLEED LANDSCAPE]"),
    ("08-ascension.jpg", "08-ascension  [ERODING • ART LEFT]"),
    ("09-the-all-seeing-drift.jpg", "09-the-all-seeing-drift  [ERODING • ART RIGHT]"),
    ("10-highway-of-beaks.jpg", "10-highway-of-beaks  [FULL-BLEED LANDSCAPE]"),
]


def find_source(candidates: list[Path], label: str) -> Path:
    for p in candidates:
        if p.is_file():
            return p
    raise FileNotFoundError(f"Could not locate {label}")


def resolve_font(pattern: str) -> str:
    return subprocess.check_output(["fc-match", "-f", "%{file}", pattern], text=True).strip()


def fit_cover(im: Image.Image, target_w: int, target_h: int, focus_y: float = 0.5) -> Image.Image:
    iw, ih = im.size
    scale = max(target_w / iw, target_h / ih)
    nw, nh = int(round(iw * scale)), int(round(ih * scale))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - target_w) // 2
    y0 = int(round((nh - target_h) * focus_y))
    y0 = max(0, min(nh - target_h, y0))
    return resized.crop((x0, y0, x0 + target_w, y0 + target_h))


def rounded_mask(w: int, h: int, r: int) -> Image.Image:
    m = Image.new("L", (w * 4, h * 4), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, w * 4 - 1, h * 4 - 1], radius=r * 4, fill=255)
    return m.resize((w, h), Image.Resampling.LANCZOS)


def circle_mask(d_px: int) -> Image.Image:
    m = Image.new("L", (d_px * 4, d_px * 4), 0)
    d = ImageDraw.Draw(m)
    d.ellipse([0, 0, d_px * 4 - 1, d_px * 4 - 1], fill=255)
    return m.resize((d_px, d_px), Image.Resampling.LANCZOS)


def build_svg_overlay(w: int, h: int) -> str:
    cx, cy = w // 2, 372
    r_med = 248

    # Precision orbital tick ring in Refracted Ash spectral quadrants
    ticks_svg = []
    for i in range(60):
        deg = i * 6.0
        rad = math.radians(deg)
        major = (i % 5 == 0)
        r0 = r_med + 9
        r1 = r_med + (23 if major else 15)
        if 225 <= deg < 315:
            col = "#2CE6FF"  # top Spectral Cyan
        elif 315 <= deg or deg < 45:
            col = "#C06BFF"  # right Astral Violet
        elif 45 <= deg < 135:
            col = "#FF5757"  # bottom Prism Coral
        else:
            col = "#FFB020"  # left Refractor Amber
        op = "0.94" if major else "0.42"
        sw = "2.2" if major else "1.1"
        x0, y0 = cx + r0 * math.cos(rad), cy + r0 * math.sin(rad)
        x1, y1 = cx + r1 * math.cos(rad), cy + r1 * math.sin(rad)
        ticks_svg.append(
            f'<line x1="{x0:.2f}" y1="{y0:.2f}" x2="{x1:.2f}" y2="{y1:.2f}" '
            f'stroke="{col}" stroke-opacity="{op}" stroke-width="{sw}" stroke-linecap="round"/>'
        )

    # 10-pill Refracted Ash palette swatch strip
    swatches = [
        ("#07080A", "#262C36"),
        ("#0D0F12", "#262C36"),
        ("#161A20", "#3B4352"),
        ("#262C36", "#4A5466"),
        ("#2CE6FF", "none"),
        ("#34E89E", "none"),
        ("#FFB020", "none"),
        ("#FF5757", "none"),
        ("#C06BFF", "none"),
        ("#F2F4F8", "none"),
    ]
    sw_w, sw_h, sw_gap = 40, 12, 12
    total_sw = len(swatches) * sw_w + (len(swatches) - 1) * sw_gap
    sw_x0 = (w - total_sw) / 2.0
    sw_y = 906
    swatch_elems = []
    for idx, (fill, stroke) in enumerate(swatches):
        sx = sw_x0 + idx * (sw_w + sw_gap)
        st = f' stroke="{stroke}" stroke-width="1"' if stroke != "none" else ""
        swatch_elems.append(
            f'<rect x="{sx:.1f}" y="{sw_y}" width="{sw_w}" height="{sw_h}" rx="6" fill="{fill}"{st}/>'
        )

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <linearGradient id="boneTitle" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#F7F9FC"/>
      <stop offset="60%" stop-color="#F2F4F8"/>
      <stop offset="100%" stop-color="#C9D2DF"/>
    </linearGradient>

    <linearGradient id="borderTopGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#2CE6FF" stop-opacity="0.92"/>
      <stop offset="38%" stop-color="#C06BFF" stop-opacity="0.92"/>
      <stop offset="72%" stop-color="#FF5757" stop-opacity="0.86"/>
      <stop offset="100%" stop-color="#FFB020" stop-opacity="0.88"/>
    </linearGradient>

    <linearGradient id="cardGlass" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#161A20" stop-opacity="0.84"/>
      <stop offset="100%" stop-color="#0D0F12" stop-opacity="0.94"/>
    </linearGradient>

    <linearGradient id="titleCardGlass" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#161A20" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="#07080A" stop-opacity="0.96"/>
    </linearGradient>

    <linearGradient id="medRing" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#2CE6FF"/>
      <stop offset="48%" stop-color="#C06BFF"/>
      <stop offset="100%" stop-color="#FF5757"/>
    </linearGradient>

    <radialGradient id="medGlow" cx="50%" cy="50%" r="50%">
      <stop offset="48%" stop-color="#2CE6FF" stop-opacity="0.26"/>
      <stop offset="74%" stop-color="#C06BFF" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#0D0F12" stop-opacity="0"/>
    </radialGradient>

    <filter id="textDrop" x="-10%" y="-20%" width="130%" height="150%">
      <feGaussianBlur stdDeviation="4"/>
    </filter>
  </defs>

  <!-- Subtle diagonal corner spectral prism ribbons matching Techaeris Omarchy hub -->
  <g>
    <polygon points="0,0 132,0 0,132" fill="#07080A" fill-opacity="0.80"/>
    <line x1="0" y1="112" x2="112" y2="0" stroke="#2CE6FF" stroke-width="5"/>
    <line x1="0" y1="124" x2="124" y2="0" stroke="#C06BFF" stroke-width="4"/>
    <line x1="0" y1="134" x2="134" y2="0" stroke="#FF5757" stroke-width="3"/>

    <polygon points="1920,1080 1788,1080 1920,948" fill="#07080A" fill-opacity="0.80"/>
    <line x1="1786" y1="1080" x2="1920" y2="946" stroke="#FF5757" stroke-width="3"/>
    <line x1="1796" y1="1080" x2="1920" y2="956" stroke="#C06BFF" stroke-width="4"/>
    <line x1="1808" y1="1080" x2="1920" y2="968" stroke="#2CE6FF" stroke-width="5"/>
  </g>

  <!-- Precision Perimeter Frame -->
  <rect x="34" y="34" width="1852" height="1012" rx="10" fill="none" stroke="url(#borderTopGrad)" stroke-width="1.5" stroke-opacity="0.84"/>
  <rect x="780" y="33" width="360" height="3" rx="1.5" fill="#2CE6FF"/>
  <rect x="860" y="1044" width="200" height="3" rx="1.5" fill="#C06BFF"/>

  <!-- Soft radial aura behind center medallion -->
  <circle cx="{cx}" cy="{cy}" r="{r_med + 135}" fill="url(#medGlow)"/>

  <!-- Horizontal dashed connector lines & prism diamond markers -->
  <line x1="514" y1="{cy}" x2="{cx - r_med - 36}" y2="{cy}" stroke="#2CE6FF" stroke-opacity="0.45" stroke-width="1.4" stroke-dasharray="4 6"/>
  <polygon points="582,{cy - 6} 588,{cy} 582,{cy + 6} 576,{cy}" fill="#2CE6FF"/>
  <line x1="{cx + r_med + 36}" y1="{cy}" x2="1406" y2="{cy}" stroke="#C06BFF" stroke-opacity="0.45" stroke-width="1.4" stroke-dasharray="4 6"/>
  <polygon points="1338,{cy - 6} 1344,{cy} 1338,{cy + 6} 1332,{cy}" fill="#FF5757"/>

  <!-- Left Frosted Basalt Card (Live Desktop & 10x5K Gallery Plates) -->
  <g>
    <rect x="116" y="136" width="398" height="472" rx="16" fill="url(#cardGlass)" stroke="#2CE6FF" stroke-opacity="0.42" stroke-width="1.4"/>
    <rect x="192" y="135" width="246" height="3" rx="1.5" fill="#2CE6FF"/>
    <text x="315" y="176" text-anchor="middle" font-family="JetBrainsMono Nerd Font" font-size="13" font-weight="600" letter-spacing="3.0" fill="#8B94A3">ERODING STONE  //  5K</text>
    <rect x="142" y="200" width="346" height="195" rx="10" fill="none" stroke="#2CE6FF" stroke-opacity="0.64" stroke-width="1.5"/>
    <text x="315" y="458" text-anchor="middle" font-family="Montserrat" font-size="23" font-weight="800" letter-spacing="3.2" fill="#F2F4F8">10 × 5K PLATES</text>
    <text x="315" y="498" text-anchor="middle" font-family="JetBrainsMono Nerd Font" font-size="13" font-weight="600" letter-spacing="2.2" fill="#2CE6FF">16:9  •  21:9  NATIVE</text>
    <text x="315" y="534" text-anchor="middle" font-family="JetBrainsMono Nerd Font" font-size="12" letter-spacing="1.6" fill="#8B94A3">5120×2880  •  ZERO CROP</text>
    <text x="315" y="566" text-anchor="middle" font-family="JetBrainsMono Nerd Font" font-size="11" letter-spacing="1.8" fill="#FFB020">DP-5 1440P  •  DP-7 5K2K</text>
  </g>

  <!-- Right Frosted Basalt Card (Live Terminal, Lockscreens & Cursors) -->
  <g>
    <rect x="1406" y="136" width="398" height="472" rx="16" fill="url(#cardGlass)" stroke="#C06BFF" stroke-opacity="0.42" stroke-width="1.4"/>
    <rect x="1482" y="135" width="246" height="3" rx="1.5" fill="#C06BFF"/>
    <text x="1605" y="176" text-anchor="middle" font-family="JetBrainsMono Nerd Font" font-size="13" font-weight="600" letter-spacing="3.0" fill="#8B94A3">REFRACTED ASH  //  SUITE</text>
    <rect x="1432" y="200" width="346" height="195" rx="10" fill="none" stroke="#C06BFF" stroke-opacity="0.64" stroke-width="1.5"/>
    <text x="1605" y="458" text-anchor="middle" font-family="Montserrat" font-size="23" font-weight="800" letter-spacing="2.8" fill="#2CE6FF">FULL-SUITE THEME</text>
    <text x="1605" y="498" text-anchor="middle" font-family="JetBrainsMono Nerd Font" font-size="12.5" font-weight="600" letter-spacing="1.8" fill="#34E89E">3 QML LOCKS  •  REFRACTEDSHARD</text>
    <text x="1605" y="534" text-anchor="middle" font-family="JetBrainsMono Nerd Font" font-size="12" letter-spacing="1.6" fill="#8B94A3">WAYBAR  •  MAKO  •  BTOP  •  ROFI</text>
    <text x="1605" y="566" text-anchor="middle" font-family="JetBrainsMono Nerd Font" font-size="11" letter-spacing="1.8" fill="#FF5757">FASTFETCH  •  2 SCREENSAVERS</text>
  </g>

  <!-- Center Circular Medallion Precision Ring & Ticks -->
  <g>
    <circle cx="{cx}" cy="{cy}" r="{r_med + 26}" fill="none" stroke="#2CE6FF" stroke-opacity="0.22" stroke-width="1.2"/>
    {''.join(ticks_svg)}
    <circle cx="{cx}" cy="{cy}" r="{r_med + 3}" fill="none" stroke="url(#medRing)" stroke-width="4.5"/>
    <circle cx="{cx}" cy="{cy}" r="{r_med}" fill="none" stroke="#F2F4F8" stroke-opacity="0.45" stroke-width="1.2"/>
    <text x="{cx}" y="{cy + r_med + 58}" text-anchor="middle" font-family="JetBrainsMono Nerd Font" font-size="13" font-weight="600" letter-spacing="3.6" fill="#E4E8EF">REFRACTED ASH  //  OMARCHY 4.6+</text>
  </g>

  <!-- Bottom Frosted Void Basalt Title & Palette Card -->
  <g>
    <rect x="202" y="724" width="1516" height="264" rx="18" fill="url(#titleCardGlass)" stroke="#262C36" stroke-width="1.5"/>
    <rect x="290" y="723" width="335" height="3" rx="1.5" fill="#2CE6FF"/>
    <rect x="625" y="723" width="335" height="3" rx="1.5" fill="#34E89E"/>
    <rect x="960" y="723" width="335" height="3" rx="1.5" fill="#C06BFF"/>
    <rect x="1295" y="723" width="335" height="3" rx="1.5" fill="#FF5757"/>

    <!-- Top-left Spectral Bar Accent & Top-right Contrast Spec -->
    <rect x="236" y="747" width="4" height="18" rx="1" fill="#2CE6FF"/>
    <text x="252" y="760" text-anchor="start" font-family="JetBrainsMono Nerd Font" font-size="11.5" font-weight="600" letter-spacing="2.4" fill="#2CE6FF">SPECTRAL PRISM EDITION  •  10 PLATES</text>
    <text x="1678" y="760" text-anchor="end" font-family="JetBrainsMono Nerd Font" font-size="11.5" letter-spacing="2.4" fill="#8B94A3">WCAG AAA  15.6:1</text>

    <!-- Title Lockup: ERODED DREAMSCAPES // THE REFRACTED VOID — VOLUME I -->
    <g filter="url(#textDrop)" opacity="0.82" transform="translate(2, 3)">
      <text x="{cx}" y="820" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="52" letter-spacing="4.2" fill="#040507"><tspan>ERODED DREAMSCAPES</tspan><tspan dx="18" font-family="JetBrainsMono Nerd Font" font-weight="700" font-size="34">//</tspan><tspan dx="18" font-family="JetBrainsMono Nerd Font" font-weight="700" font-size="24" letter-spacing="3.6">THE REFRACTED VOID — VOLUME I</tspan></text>
    </g>

    <text x="{cx}" y="820" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="52" letter-spacing="4.2"><tspan fill="url(#boneTitle)">ERODED DREAMSCAPES</tspan><tspan dx="18" font-family="JetBrainsMono Nerd Font" font-weight="700" font-size="34" fill="#C06BFF">//</tspan><tspan dx="18" font-family="JetBrainsMono Nerd Font" font-weight="700" font-size="24" letter-spacing="3.6" fill="#2CE6FF">THE REFRACTED VOID — VOLUME I</tspan></text>

    <!-- Required Artist Credit Line -->
    <text x="{cx}" y="874" text-anchor="middle" font-family="JetBrainsMono Nerd Font" font-size="14.5" font-weight="600" letter-spacing="3.2"><tspan fill="#8B94A3">ORIGINAL ART BY</tspan><tspan dx="10" fill="#F2F4F8" font-weight="700">TECHAERIS</tspan><tspan dx="12" fill="#FF5757">—</tspan><tspan dx="12" fill="#FFB020" font-weight="700">SPECTRAL PRISM EDITION</tspan></text>

    <!-- 10-Pill Palette Swatch Strip -->
    {''.join(swatch_elems)}

    <!-- Palette Hex Summary Strip -->
    <text x="{cx}" y="956" text-anchor="middle" font-family="JetBrainsMono Nerd Font" font-size="12.5" letter-spacing="2.3" fill="#E4E8EF" fill-opacity="0.90">BASALT #0D0F12  •  CYAN #2CE6FF  •  VIOLET #C06BFF  •  CORAL #FF5757  •  AMBER #FFB020  •  EMERALD #34E89E</text>
  </g>

  <!-- Signature Bottom-Right Credit -->
  <text x="1770" y="1028" text-anchor="end" font-family="JetBrainsMono Nerd Font" font-size="14" letter-spacing="2.4"><tspan fill="#8B94A3">built by</tspan><tspan dx="9" fill="#F2F4F8" font-weight="700">TECHAERIS</tspan></text>
</svg>
"""


def render_hero() -> None:
    W, H = 1920, 1080
    med_src = find_source(MEDALLION_CANDIDATES, "03-prism-in-the-fracture.jpg")
    bg_src = find_source(BACKDROP_CANDIDATES, "06-binary-monolith.jpg")

    with Image.open(bg_src) as im:
        backdrop_rgb = im.convert("RGB")
    with Image.open(med_src) as im:
        medallion_rgb = im.convert("RGB")

    # 1. Atmospheric Void Basalt backdrop blended with softly blurred art
    bg_blur = fit_cover(backdrop_rgb, W, H, focus_y=0.42).filter(ImageFilter.GaussianBlur(radius=46))
    void_wash = Image.new("RGBA", (W, H), (13, 15, 18, 224))
    canvas = Image.alpha_composite(bg_blur.convert("RGBA"), void_wash)

    # 2. Composite Center Circular Prism Medallion
    cx, cy, r_med = W // 2, 372, 248
    med_size = r_med * 2
    med_art = fit_cover(medallion_rgb, med_size, med_size, focus_y=0.45).convert("RGBA")
    cmask = circle_mask(med_size)
    canvas.paste(med_art, (cx - r_med, cy - r_med), cmask)

    # 3. Render SVG Architecture & Typography via rsvg-convert
    svg_text = build_svg_overlay(W, H)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        svg_path = tmp_path / "hero.svg"
        png_path = tmp_path / "hero_overlay.png"
        svg_path.write_text(svg_text, encoding="utf-8")
        subprocess.run(
            ["rsvg-convert", "-w", str(W), "-h", str(H), str(svg_path), "-o", str(png_path)],
            check=True,
        )
        with Image.open(png_path) as ov:
            overlay = ov.convert("RGBA")

    canvas = Image.alpha_composite(canvas, overlay)

    # 4. Composite Left & Right Live DP-5 Screenshots into the Frosted Basalt Cards
    thumb_w, thumb_h = 346, 195
    rmask = rounded_mask(thumb_w, thumb_h, 10)
    with Image.open(LEFT_SHOT) as im_l:
        t_left = fit_cover(im_l.convert("RGB"), thumb_w, thumb_h).convert("RGBA")
        canvas.paste(t_left, (142, 200), rmask)
    with Image.open(RIGHT_SHOT) as im_r:
        t_right = fit_cover(im_r.convert("RGB"), thumb_w, thumb_h).convert("RGBA")
        canvas.paste(t_right, (1432, 200), rmask)

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle([142, 200, 142 + thumb_w, 200 + thumb_h], radius=10, outline=(44, 230, 255, 210), width=2)
    draw.rounded_rectangle([1432, 200, 1432 + thumb_w, 200 + thumb_h], radius=10, outline=(192, 107, 255, 210), width=2)

    OUT_HERO.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(OUT_HERO, format="WEBP", quality=92, method=6)
    print(f"Rendered {OUT_HERO} ({W}x{H}, {OUT_HERO.stat().st_size // 1024} KiB)")


def render_wallpaper_grid() -> None:
    """Render sleek 4x3 editorial wallpaper overview grid (10 plates + 2-slot
    Refracted Ash spec tile) matching Middle Earth's 09-wallpapers showcase."""
    cols, rows = 4, 3
    tw, th = 580, 326
    pad = 24
    label_h = 34
    cell_h = th + label_h
    W = pad * (cols + 1) + cols * tw
    H = pad * (rows + 1) + rows * cell_h

    img = Image.new("RGB", (W, H), (7, 8, 10))
    draw = ImageDraw.Draw(img)

    f_sans = ImageFont.truetype(resolve_font("Montserrat:style=Bold"), 34)
    f_sub = ImageFont.truetype(resolve_font("JetBrainsMono Nerd Font:style=Bold"), 15)
    f_mono = ImageFont.truetype(resolve_font("JetBrainsMono Nerd Font:style=Regular"), 13)
    f_lbl = ImageFont.truetype(resolve_font("JetBrainsMono Nerd Font:style=Regular"), 13)

    for idx, (fname, label) in enumerate(PLATES_META):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (tw + pad)
        y0 = pad + r * (cell_h + pad)
        src = REPO_ROOT / "backgrounds" / fname
        with Image.open(src) as im:
            thumb = im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        img.paste(thumb, (x0, y0))
        draw.rectangle([x0, y0, x0 + tw - 1, y0 + th - 1], outline=(38, 44, 54), width=1)
        lw = draw.textlength(label, font=f_lbl)
        draw.text((x0 + (tw - lw) / 2, y0 + th + 9), label, font=f_lbl, fill=(139, 148, 163))

    # Bottom-right 2-slot editorial title & palette card (row 2, cols 2-3)
    cx0 = pad + 2 * (tw + pad)
    cy0 = pad + 2 * (cell_h + pad)
    cw = tw * 2 + pad
    ch = cell_h - 6
    draw.rounded_rectangle([cx0, cy0, cx0 + cw, cy0 + ch], radius=12, fill=(13, 15, 18), outline=(38, 44, 54), width=2)
    # Top spectral accent bar
    seg = (cw - 80) // 4
    bar_cols = [(44, 230, 255), (52, 232, 158), (192, 107, 255), (255, 87, 87)]
    for i, bc in enumerate(bar_cols):
        draw.rectangle([cx0 + 40 + i * seg, cy0, cx0 + 40 + (i + 1) * seg, cy0 + 3], fill=bc)

    mid_x = cx0 + cw / 2
    t1 = "ERODED DREAMSCAPES"
    t2 = "THE REFRACTED VOID — VOLUME I"
    t3 = "10 × 5K GALLERY PLATES  •  16:9 (5120×2880) & 21:9 (5120×2160)"
    t4 = "7 ERODING-STONE PORTRAITS  •  3 FULL-BLEED LANDSCAPES  •  ZERO CROP"
    t5 = "ORIGINAL ART BY TECHAERIS — SPECTRAL PRISM EDITION"

    draw.text((mid_x - draw.textlength(t1, font=f_sans) / 2, cy0 + 42), t1, font=f_sans, fill=(242, 244, 248))
    draw.text((mid_x - draw.textlength(t2, font=f_sub) / 2, cy0 + 94), t2, font=f_sub, fill=(44, 230, 255))
    draw.text((mid_x - draw.textlength(t3, font=f_mono) / 2, cy0 + 144), t3, font=f_mono, fill=(228, 232, 239))
    draw.text((mid_x - draw.textlength(t4, font=f_mono) / 2, cy0 + 174), t4, font=f_mono, fill=(139, 148, 163))

    # Swatch pills
    sw_cols = [(7, 8, 10), (13, 15, 18), (22, 26, 32), (38, 44, 54), (44, 230, 255), (52, 232, 158), (255, 176, 32), (255, 87, 87), (192, 107, 255), (242, 244, 248)]
    sw_w, sw_h, sw_gap = 46, 14, 12
    sw_x0 = mid_x - (len(sw_cols) * sw_w + (len(sw_cols) - 1) * sw_gap) / 2
    sw_y = cy0 + 226
    for i, sc in enumerate(sw_cols):
        sx = sw_x0 + i * (sw_w + sw_gap)
        draw.rounded_rectangle([sx, sw_y, sx + sw_w, sw_y + sw_h], radius=7, fill=sc, outline=(48, 56, 68) if i < 4 else None, width=1)

    draw.text((mid_x - draw.textlength(t5, font=f_sub) / 2, cy0 + 282), t5, font=f_sub, fill=(255, 176, 32))

    OUT_GRID.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT_GRID, format="WEBP", quality=90, method=6)
    print(f"Rendered {OUT_GRID} ({W}x{H}, {OUT_GRID.stat().st_size // 1024} KiB)")


def main() -> int:
    render_hero()
    render_wallpaper_grid()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
