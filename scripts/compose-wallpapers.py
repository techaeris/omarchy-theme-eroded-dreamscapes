#!/usr/bin/env python3
"""Compose 16:9 (5120x2880) and native 21:9 (5120x2160) gallery wallpapers for
`Eroded Dreamscapes` (`eroded-dreamscapes`) — "Refracted Ash" edition.

Features:
  - Sources AI-upscaled (`high-fidelity-4x`) artwork with zero cropping & zero blurred side bars
  - Portrait plates (01, 02, 03, 05, 06, 08, 09):
      * Mounted inside a crumbling, eroding cracked-stone frame whose fractured edges
        dissolve into drifting basalt shards and cosmic dust on a cool `#0D0F12` starfield
        canvas with subtle per-plate spectral mist
      * Key light beams (especially the white/rainbow prism ray in Plate 03) subtly break
        out through the eroded border onto the void canvas
      * Alternating exhibition spread layout:
          - Odd plates  (01, 03, 05, 09): Artwork RIGHT, Typography LEFT
          - Even plates (02, 06, 08):     Artwork LEFT,  Typography RIGHT
  - Landscape plates (04, 07, 10):
      * Edge-to-edge full vertical bleed on both 16:9 (DP-5) and 21:9 (DP-7) with zero
        cropping and zero blurred side bars, seamlessly dissolving outer edges into the
        obsidian starfield canvas with a soft dark vignette behind the typography lockup
  - Crisp geometric sans/mono typography lockup:
      * Vertical spectral gradient bar (`#2CE6FF` -> `#C06BFF` -> `#FF5757`)
      * Main Title:  `ERODED DREAMSCAPES` (`#F2F4F8`)
      * Subtitle:    `THE REFRACTED VOID — VOLUME I` (`#2CE6FF`)
      * Plate Name:  e.g. `03 // Prism in the Fracture — The Shattered Monolith` (`#8B94A3`)
      * Credit Line: `ORIGINAL ART BY TECHAERIS — SPECTRAL PRISM EDITION` (`#FFB020`)
  - Adaptive subtle `artwork by TECHAERIS` watermark (~24%–29% opacity) in the cleanest
    bottom-left or bottom-right corner of each plate

Run:
  uv run --with pillow --with numpy python3 scripts/compose-wallpapers.py --upscaled-dir <dir>
"""

from __future__ import annotations

import argparse
import concurrent.futures
import math
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "backgrounds" / "raw"
OUT_16X9_DIR = REPO_ROOT / "backgrounds"
OUT_21X9_DIR = REPO_ROOT / "backgrounds" / "ultrawide"


@dataclass(frozen=True)
class PlateSpec:
    filename: str
    number: str
    title: str
    orientation: str                      # "portrait" or "landscape"
    nebula_primary: tuple[int, int, int]  # Dominant spectral glow hue
    nebula_secondary: tuple[int, int, int]
    seed: int
    watermark_corner: str                 # "bottom-left" or "bottom-right"
    beam_effect: str = "none"             # "prism", "crimson", "binary", "ascend", "none"


PLATES: list[PlateSpec] = [
    PlateSpec("01-plague-seer.jpg", "01", "Plague Seer — The Cracked Herald", "portrait",
              (255, 87, 87), (44, 230, 255), 101, "bottom-left", "crimson"),
    PlateSpec("02-the-watcher.jpg", "02", "The Watcher — Window of the Void", "portrait",
              (44, 230, 255), (192, 107, 255), 202, "bottom-right", "none"),
    PlateSpec("03-prism-in-the-fracture.jpg", "03", "Prism in the Fracture — The Shattered Monolith", "portrait",
              (44, 230, 255), (192, 107, 255), 303, "bottom-left", "prism"),
    PlateSpec("04-procession-of-dust.jpg", "04", "Procession of Dust — Echoes on the Crossing", "landscape",
              (44, 230, 255), (255, 176, 32), 404, "bottom-right", "none"),
    PlateSpec("05-the-smoking-vessel.jpg", "05", "The Smoking Vessel — Portrait of Decay", "portrait",
              (52, 232, 158), (44, 230, 255), 505, "bottom-left", "none"),
    PlateSpec("06-binary-monolith.jpg", "06", "Binary Monolith — The Split Horizon", "portrait",
              (44, 230, 255), (255, 87, 87), 606, "bottom-left", "binary"),
    PlateSpec("07-twin-sentinels.jpg", "07", "Twin Sentinels — Voices in the Ash", "landscape",
              (255, 87, 87), (255, 176, 32), 707, "bottom-left", "none"),
    PlateSpec("08-ascension.jpg", "08", "Ascension — Light Through the Ruin", "portrait",
              (255, 176, 32), (44, 230, 255), 808, "bottom-left", "ascend"),
    PlateSpec("09-the-all-seeing-drift.jpg", "09", "The All-Seeing Drift — Tide of Forgotten Worlds", "portrait",
              (44, 230, 255), (192, 107, 255), 909, "bottom-left", "none"),
    PlateSpec("10-highway-of-beaks.jpg", "10", "Highway of Beaks — The Last Departure", "landscape",
              (255, 176, 32), (192, 107, 255), 1010, "bottom-right", "none"),
]


def resolve_font_family(candidates: list[str], fallback: str) -> str:
    if not shutil.which("fc-match"):
        return fallback
    for cand in candidates:
        try:
            fam = subprocess.check_output(
                ["fc-match", "-f", "%{family}", cand],
                text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
            base = cand.split(":")[0].lower()
            if fam and base in fam.lower():
                return fam.split(",")[0].strip()
        except Exception:
            continue
    return fallback


def smooth_noise_2d(h: int, w: int, grid_h: int, grid_w: int, rng: np.random.Generator) -> np.ndarray:
    coarse = rng.random((grid_h, grid_w), dtype=np.float32)
    im = Image.fromarray((coarse * 255.0).astype(np.uint8), mode="L")
    up = im.resize((w, h), Image.Resampling.BICUBIC)
    return np.asarray(up, dtype=np.float32) / 255.0


def fbm_2d(h: int, w: int, octaves: list[tuple[int, int, float]], rng: np.random.Generator) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    total_w = 0.0
    for gh, gw, weight in octaves:
        acc += weight * smooth_noise_2d(h, w, gh, gw, rng)
        total_w += weight
    acc /= max(total_w, 1e-6)
    mn, mx = float(acc.min()), float(acc.max())
    if mx > mn:
        acc = (acc - mn) / (mx - mn)
    return acc


def generate_void_starfield_canvas(
    w: int,
    h: int,
    plate: PlateSpec,
    focus_cx: float,
    focus_cy: float,
) -> Image.Image:
    """Cool obsidian `#0D0F12` cosmic starfield & fine basalt dust canvas with
    subtle spectral nebula glow behind the framed artwork."""
    rng = np.random.default_rng(plate.seed)
    sw, sh = w // 4, h // 4

    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    nx = xx / max(sw - 1, 1)
    ny = yy / max(sh - 1, 1)

    dust = fbm_2d(sh, sw, [(4, 6, 0.45), (11, 18, 0.35), (26, 42, 0.20)], rng)
    # Cool Void Basalt base (#0D0F12 = 13, 15, 18) with subtle deep-space dust variation
    base_r = 9.0 + 7.0 * dust
    base_g = 11.0 + 8.0 * dust
    base_b = 14.0 + 10.0 * dust
    canvas = np.stack([base_r, base_g, base_b], axis=-1)

    ax = focus_cx / w
    ay = focus_cy / h
    aspect = w / h
    warp_x = (fbm_2d(sh, sw, [(5, 8, 0.6), (12, 20, 0.4)], rng) - 0.5) * 0.16
    warp_y = (fbm_2d(sh, sw, [(5, 8, 0.6), (12, 20, 0.4)], rng) - 0.5) * 0.20

    # Primary cool spectral nebula behind the plate
    dx1 = (nx + warp_x - ax) * aspect
    dy1 = (ny + warp_y - ay)
    dist1 = np.sqrt(dx1 * dx1 + dy1 * dy1)
    bloom1 = np.exp(- (dist1 / 0.82) ** 1.8)
    cloud1 = fbm_2d(sh, sw, [(6, 10, 0.5), (18, 28, 0.35), (36, 58, 0.15)], rng)
    wash1 = np.clip(bloom1 * (0.40 + 0.85 * cloud1), 0.0, 1.0) * 0.15

    # Secondary subtle nebula drift across the opposite side
    opp_x = 0.22 if ax > 0.5 else 0.78
    dx2 = (nx - warp_x * 0.7 - opp_x) * aspect
    dy2 = (ny + warp_y * 0.8 - (ay + 0.06))
    dist2 = np.sqrt(dx2 * dx2 + dy2 * dy2)
    bloom2 = np.exp(- (dist2 / 0.90) ** 1.9)
    cloud2 = fbm_2d(sh, sw, [(5, 8, 0.55), (15, 24, 0.45)], rng)
    wash2 = np.clip(bloom2 * (0.35 + 0.85 * cloud2), 0.0, 1.0) * 0.09

    p1 = np.array(plate.nebula_primary, dtype=np.float32)
    p2 = np.array(plate.nebula_secondary, dtype=np.float32)
    canvas += wash1[..., None] * (p1 - canvas)
    canvas += wash2[..., None] * (p2 - canvas)

    # Outer deep-void vignette (#07080A edges)
    vx = (nx - 0.5) * 2.0
    vy = (ny - 0.5) * 2.0
    vign = 1.0 - 0.36 * np.clip(vx * vx * 0.62 + vy * vy * 0.82, 0.0, 1.3)
    canvas *= np.clip(vign, 0.56, 1.0)[..., None]

    bg = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8), mode="RGB").resize(
        (w, h), Image.Resampling.BICUBIC
    )

    # Fine obsidian dust grain
    arr = np.asarray(bg, dtype=np.float32)
    grain_half = rng.normal(0.0, 2.2, size=(h // 2, w // 2)).astype(np.float32)
    grain_full = np.asarray(
        Image.fromarray(np.clip(grain_half + 128.0, 0, 255).astype(np.uint8), mode="L").resize(
            (w, h), Image.Resampling.BILINEAR
        ),
        dtype=np.float32,
    ) - 128.0
    arr[..., 0] += grain_full * 0.94
    arr[..., 1] += grain_full * 0.98
    arr[..., 2] += grain_full * 1.06
    bg = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

    # Crisp cosmic starfield & drifting fine dust motes
    stars = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(stars)
    n_stars = int(950 * (w * h) / (5120 * 2880))
    star_colors = [
        (242, 244, 248),  # Chalk Bone
        (228, 232, 239),  # Soft Chalk
        (139, 148, 163),  # Cracked Pebble
        (44, 230, 255),   # Spectral Cyan
        (192, 107, 255),  # Astral Violet
        (255, 176, 32),   # Refractor Amber
    ]
    star_weights = [0.46, 0.24, 0.14, 0.08, 0.05, 0.03]
    for _ in range(n_stars):
        sx = float(rng.uniform(0, w))
        sy = float(rng.uniform(0, h))
        r = float(rng.choice([0.9, 1.3, 1.8, 2.4], p=[0.55, 0.28, 0.12, 0.05]))
        col = star_colors[int(rng.choice(len(star_colors), p=star_weights))]
        alpha = int(rng.integers(55, 205))
        sdraw.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(*col, alpha))
        if r >= 2.2 and rng.random() < 0.35:
            # Tiny subtle star cross glint
            gl = r * 2.6
            sdraw.line([(sx - gl, sy), (sx + gl, sy)], fill=(*col, alpha // 2), width=1)
            sdraw.line([(sx, sy - gl), (sx, sy + gl)], fill=(*col, alpha // 2), width=1)

    bg.alpha_composite(stars)
    return bg.convert("RGB")


def apply_plate_artist_watermark(
    art_rgb: Image.Image,
    corner: str,
    sans_font: str,
) -> tuple[Image.Image, str]:
    """Stamp a small, subtle `artwork by TECHAERIS` signature inside the
    bottom-left or bottom-right corner of the plate (~24%-29% opacity,
    adaptive dark/light ink matching local corner luminance)."""
    w, h = art_rgb.size
    font_px = round(h * 0.0124, 2)  # ~27.8px on 2240px (13.9px @ DP-5); ~21.3px on 1720px
    pad_x = max(28, int(round(w * 0.026)))
    pad_y = max(20, int(round(h * 0.015)))
    box_w = int(round(font_px * 15.8))
    box_h = int(round(font_px * 2.0))

    if corner == "bottom-left":
        rx0 = pad_x
        rx1 = min(w - pad_x, rx0 + box_w)
        anchor = "start"
        tx = float(pad_x)
    else:
        rx1 = w - pad_x
        rx0 = max(pad_x, rx1 - box_w)
        anchor = "end"
        tx = float(w - pad_x)
    ry1 = h - pad_y
    ry0 = max(pad_y, ry1 - box_h)
    ty = float(h - pad_y - font_px * 0.26)

    arr_full = np.asarray(art_rgb, dtype=np.float32) / 255.0
    patch = arr_full[ry0:ry1, rx0:rx1]
    luma_patch = 0.2126 * patch[..., 0] + 0.7152 * patch[..., 1] + 0.0722 * patch[..., 2]
    local_luma = float(np.mean(luma_patch))

    use_dark_ink = local_luma >= 0.42
    if use_dark_ink:
        fill_hex = "#0D0F12"
        alpha = 0.28
        tone_label = f"Void Basalt Dark Ink (#0D0F12, multiply {int(alpha*100)}%, luma={local_luma:.2f})"
    else:
        fill_hex = "#E4E8EF"
        alpha = 0.26
        tone_label = f"Soft Chalk Light Ink (#E4E8EF, screen {int(alpha*100)}%, luma={local_luma:.2f})"

    font_esc = xml_escape(sans_font)
    ls = round(font_px * 0.085, 2)
    dx_gap = round(font_px * 0.46, 2)

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anchor}" font-family="{font_esc}" font-size="{font_px}" letter-spacing="{ls}" fill="{fill_hex}">
    <tspan font-weight="400">artwork by</tspan><tspan dx="{dx_gap}" font-weight="700" letter-spacing="{round(font_px * 0.14, 2)}">TECHAERIS</tspan>
  </text>
</svg>
"""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        svg_path = tmp_path / "wm.svg"
        png_path = tmp_path / "wm.png"
        svg_path.write_text(svg, encoding="utf-8")
        subprocess.run(
            ["rsvg-convert", "-w", str(w), "-h", str(h), str(svg_path), "-o", str(png_path)],
            check=True,
        )
        with Image.open(png_path) as wm_im:
            wm_rgba = np.asarray(wm_im.convert("RGBA"), dtype=np.float32) / 255.0

    wm_rgb = wm_rgba[..., :3]
    wm_a = wm_rgba[..., 3:4] * alpha

    if use_dark_ink:
        blended = arr_full * wm_rgb
    else:
        blended = 1.0 - (1.0 - arr_full) * (1.0 - wm_rgb)

    out_arr = arr_full * (1.0 - wm_a) + blended * wm_a
    out_img = Image.fromarray(np.clip(out_arr * 255.0, 0, 255).astype(np.uint8), mode="RGB")
    return out_img, f"{corner} | {tone_label}"


def build_fractured_stone_polygon(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    seed: int,
    amp: float = 22.0,
    step: float = 11.0,
    breach_zones: list[tuple[str, float, float]] | None = None,
) -> tuple[list[tuple[float, float]], list[tuple[float, float, float, float]]]:
    """Generate a jagged, crumbling cracked-stone outer perimeter with sharp
    chipped notches, broken corners, and optional deeper erosion notches where
    light beams break through. Also returns debris spawn anchors `(px, py, nx, ny)`."""
    rng = np.random.default_rng(seed + 5151)
    breach_zones = breach_zones or []

    debris_anchors: list[tuple[float, float, float, float]] = []

    def edge_points(side: str, ax: float, ay: float, bx: float, by: float, nx: float, ny: float) -> list[tuple[float, float]]:
        length = math.hypot(bx - ax, by - ay)
        n = max(32, int(length / step))
        pts: list[tuple[float, float]] = []

        # Create angular stone fracture facets (stepped & chipped rock profile)
        # Random chip centers along this edge
        n_chips = rng.integers(5, 10)
        chips = [(float(rng.uniform(0.04, 0.96)), float(rng.uniform(0.015, 0.045)), float(rng.uniform(0.55, 1.35)))
                 for _ in range(n_chips)]
        # Add deeper crumbled notches at corner transitions & beam breach zones
        for b_side, b_t, b_w in breach_zones:
            if b_side == side:
                chips.append((b_t, b_w, 1.65))

        phases = rng.uniform(0, 2 * math.pi, size=4)
        for i in range(n):
            t = i / n
            # Base faceted mineral contour
            disp = (
                0.30 * math.sin(2.0 * math.pi * 2.1 * t + phases[0])
                + 0.22 * math.sin(2.0 * math.pi * 5.7 * t + phases[1])
                + 0.16 * math.sin(2.0 * math.pi * 13.3 * t + phases[2])
                + 0.10 * rng.uniform(-1.0, 1.0)
            )
            # Corner chipping (eroded inward near corners)
            if t < 0.05 or t > 0.95:
                corner_d = min(t, 1.0 - t) / 0.05
                disp -= (1.0 - corner_d) * 0.75

            # Sharp inward rock chips & fracture notches
            in_chip = False
            for ct, cw, depth in chips:
                d_ct = abs(t - ct)
                if d_ct < cw:
                    # Triangular / angular rock cleave
                    factor = (1.0 - d_ct / cw)
                    disp -= depth * (0.45 + 0.55 * factor)
                    in_chip = True

            d = disp * amp
            px = ax + (bx - ax) * t + nx * d
            py = ay + (by - ay) * t + ny * d
            pts.append((px, py))

            if in_chip and rng.random() < 0.42:
                debris_anchors.append((px, py, nx, ny))
            elif rng.random() < 0.08:
                debris_anchors.append((px, py, nx, ny))
        return pts

    pts: list[tuple[float, float]] = []
    pts.extend(edge_points("top",    x0, y0, x1, y0,  0.0, -1.0))
    pts.extend(edge_points("right",  x1, y0, x1, y1,  1.0,  0.0))
    pts.extend(edge_points("bottom", x1, y1, x0, y1,  0.0,  1.0))
    pts.extend(edge_points("left",   x0, y1, x0, y0, -1.0,  0.0))
    return pts, debris_anchors


def draw_branching_cracks(
    draw: ImageDraw.ImageDraw,
    x0: int, y0: int, x1: int, y1: int,
    ax0: int, ay0: int, ax1: int, ay1: int,
    rng: np.random.Generator,
    scale: float,
) -> None:
    """Draw realistic branching stone cracks & hairline fractures across the
    eroded basalt border (never intruding on the inner artwork)."""
    # Spawn cracks along the outer stone perimeter crawling inward toward the art lip
    n_cracks = 34
    for _ in range(n_cracks):
        side = int(rng.integers(0, 4))
        if side == 0:  # top border
            sx = float(rng.uniform(x0 + 20, x1 - 20))
            sy = float(rng.uniform(y0, ay0 - 6))
            ang = math.radians(rng.uniform(55, 125))
        elif side == 1:  # right border
            sx = float(rng.uniform(ax1 + 6, x1))
            sy = float(rng.uniform(y0 + 20, y1 - 20))
            ang = math.radians(rng.uniform(145, 215))
        elif side == 2:  # bottom border
            sx = float(rng.uniform(x0 + 20, x1 - 20))
            sy = float(rng.uniform(ay1 + 6, y1))
            ang = math.radians(rng.uniform(235, 305))
        else:  # left border
            sx = float(rng.uniform(x0, ax0 - 6))
            sy = float(rng.uniform(y0 + 20, y1 - 20))
            ang = math.radians(rng.uniform(-35, 35))

        pts = [(sx, sy)]
        cx, cy = sx, sy
        segs = int(rng.integers(4, 10))
        for _s in range(segs):
            step_len = float(rng.uniform(8, 22)) * scale
            ang += math.radians(float(rng.uniform(-28, 28)))
            nx_p = cx + math.cos(ang) * step_len
            ny_p = cy + math.sin(ang) * step_len
            # Stop if reaching artwork opening
            if ax0 - 3 <= nx_p <= ax1 + 3 and ay0 - 3 <= ny_p <= ay1 + 3:
                break
            pts.append((nx_p, ny_p))
            # Occasional fine side fork
            if rng.random() < 0.35:
                fang = ang + math.radians(float(rng.choice([-42, 42]) + rng.uniform(-12, 12)))
                fl = step_len * float(rng.uniform(0.6, 1.3))
                fx = nx_p + math.cos(fang) * fl
                fy = ny_p + math.sin(fang) * fl
                if not (ax0 - 3 <= fx <= ax1 + 3 and ay0 - 3 <= fy <= ay1 + 3):
                    draw.line([(nx_p, ny_p), (fx, fy)], fill=(7, 8, 10, 210), width=max(1, int(round(1.5 * scale))))
            cx, cy = nx_p, ny_p

        if len(pts) >= 2:
            # Dark fissure + subtle pale mineral catch-light right beside it
            draw.line([(p[0] + 1.2, p[1] + 1.2) for p in pts], fill=(95, 106, 124, 90), width=max(1, int(round(1.3 * scale))))
            draw.line(pts, fill=(6, 7, 9, 235), width=max(2, int(round(2.4 * scale))))


def create_eroded_stone_plate(
    art_img: Image.Image,
    art_w: int,
    art_h: int,
    pad_x: int,
    pad_y: int,
    plate: PlateSpec,
    sans_font: str,
) -> tuple[Image.Image, str, tuple[int, int, int, int]]:
    """Create a crumbling, eroding cracked-stone frame containing the uncropped
    artwork, complete with fractured basalt edges, branching cracks, chipped corners,
    drifting stone shards/debris, and soft ambient shadow.

    Returns `(rgba_box, watermark_info, (ax0, ay0, ax1, ay1))` where `(ax0..ay1)`
    are the artwork coordinates inside `rgba_box`."""
    rng = np.random.default_rng(plate.seed + 3131)
    scale = art_h / 2240.0

    debris_pad = int(round(180 * scale))
    mat_w = art_w + 2 * pad_x
    mat_h = art_h + 2 * pad_y
    box_w = mat_w + 2 * debris_pad
    box_h = mat_h + 2 * debris_pad

    # Extra erosion notches where light beams break out on key plates
    breach_zones: list[tuple[str, float, float]] = []
    if plate.beam_effect == "prism":
        # Left incident white beam (~38% down) & right rainbow spectrum (~52% down)
        breach_zones = [("left", 0.62, 0.055), ("right", 0.52, 0.085)]
    elif plate.beam_effect == "crimson":
        breach_zones = [("right", 0.72, 0.065), ("bottom", 0.35, 0.065)]
    elif plate.beam_effect == "binary":
        breach_zones = [("left", 0.48, 0.05), ("right", 0.48, 0.05)]
    elif plate.beam_effect == "ascend":
        breach_zones = [("top", 0.44, 0.065)]

    # 1. Fractured outer stone perimeter
    stone_pts, debris_anchors = build_fractured_stone_polygon(
        debris_pad,
        debris_pad,
        debris_pad + mat_w,
        debris_pad + mat_h,
        seed=plate.seed,
        amp=max(16.0, pad_x * 0.36),
        step=max(7.0, 10.0 * scale),
        breach_zones=breach_zones,
    )
    mask = Image.new("L", (box_w, box_h), 0)
    ImageDraw.Draw(mask).polygon(stone_pts, fill=255)
    mask_soft = mask.filter(ImageFilter.GaussianBlur(radius=0.8))

    # 2. Generate weathered cracked-basalt stone slab texture
    sw, sh = max(64, mat_w // 4), max(64, mat_h // 4)
    mineral = fbm_2d(sh, sw, [(4, 5, 0.42), (11, 15, 0.34), (28, 36, 0.24)], rng)
    pit_tex = fbm_2d(sh, sw, [(8, 10, 0.5), (24, 30, 0.5)], rng)

    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    ex = np.abs((xx / max(sw - 1, 1)) - 0.5) * 2.0
    ey = np.abs((yy / max(sh - 1, 1)) - 0.5) * 2.0
    edge_dist = np.maximum(ex, ey)
    edge_chisel = np.clip((edge_dist - 0.78) / 0.22, 0.0, 1.0) ** 1.4

    # Cool dark volcanic basalt / ash-stone palette (#1E232C -> weathered #363E4D highlights)
    sr = 34.0 + 26.0 * mineral - 16.0 * edge_chisel - 12.0 * np.clip(pit_tex - 0.58, 0, 1) * 2.2
    sg = 39.0 + 28.0 * mineral - 17.0 * edge_chisel - 12.0 * np.clip(pit_tex - 0.58, 0, 1) * 2.2
    sb = 47.0 + 32.0 * mineral - 18.0 * edge_chisel - 11.0 * np.clip(pit_tex - 0.58, 0, 1) * 2.2

    # Slight warm sepia dust undertone bridging the stone art with the cool obsidian UI
    sepia_dust = np.clip(mineral - 0.48, 0.0, 1.0) * 14.0
    sr += sepia_dust * 1.15
    sg += sepia_dust * 0.95
    sb += sepia_dust * 0.70

    stone_img = Image.fromarray(
        np.clip(np.stack([sr, sg, sb], axis=-1), 0, 255).astype(np.uint8), mode="RGB"
    ).resize((mat_w, mat_h), Image.Resampling.BICUBIC)

    # Fine chiseled basalt micro-grit
    s_arr = np.asarray(stone_img, dtype=np.float32)
    grit_half = rng.normal(0.0, 5.2, size=(mat_h // 2, mat_w // 2)).astype(np.float32)
    grit = np.asarray(
        Image.fromarray(np.clip(grit_half + 128.0, 0, 255).astype(np.uint8), mode="L").resize(
            (mat_w, mat_h), Image.Resampling.BILINEAR
        ),
        dtype=np.float32,
    ) - 128.0
    s_arr += grit[..., None]
    stone_img = Image.fromarray(np.clip(s_arr, 0, 255).astype(np.uint8), mode="RGB")

    # 3. Compose full RGBA plate box with deep void drop shadow & subtle spectral rim glow
    out = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))

    # Subtle ambient spectral halo peeking from behind the fractured stone
    halo_alpha = mask.filter(ImageFilter.GaussianBlur(radius=int(round(36 * scale))))
    halo_layer = Image.new("RGBA", (box_w, box_h), (*plate.nebula_primary, 0))
    halo_layer.putalpha(halo_alpha.point(lambda a: int(a * 0.16)))
    out.alpha_composite(halo_layer)

    # Deep Void drop shadow
    shadow_alpha = mask.filter(ImageFilter.GaussianBlur(radius=int(round(30 * scale))))
    shadow_layer = Image.new("RGBA", (box_w, box_h), (4, 5, 7, 0))
    shadow_layer.putalpha(shadow_alpha.point(lambda a: int(a * 0.85)))
    out.alpha_composite(shadow_layer, (int(round(8 * scale)), int(round(16 * scale))))

    # Masked stone slab
    stone_full = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    stone_full.paste(stone_img.convert("RGBA"), (debris_pad, debris_pad))
    stone_full.putalpha(mask_soft)
    out.alpha_composite(stone_full)

    # Subtle beveled stone rim catch-light along the fractured edge
    draw = ImageDraw.Draw(out)
    draw.line(stone_pts + [stone_pts[0]], fill=(88, 98, 116, 130), width=max(1, int(round(2.0 * scale))))

    # 4. Branching cracks across the stone frame
    ax0 = debris_pad + pad_x
    ay0 = debris_pad + pad_y
    ax1 = ax0 + art_w
    ay1 = ay0 + art_h
    draw_branching_cracks(
        draw,
        debris_pad, debris_pad, debris_pad + mat_w, debris_pad + mat_h,
        ax0, ay0, ax1, ay1,
        rng, scale,
    )

    # 5. Crisp hairline ash recessed groove around the artwork opening
    inset = max(8, int(round(pad_x * 0.16)))
    draw.rectangle(
        [ax0 - inset, ay0 - inset, ax1 + inset, ay1 + inset],
        outline=(11, 13, 17, 210),
        width=max(2, int(round(2.5 * scale))),
    )
    draw.rectangle(
        [ax0 - inset + 2, ay0 - inset + 2, ax1 + inset - 2, ay1 + inset - 2],
        outline=(74, 84, 102, 110),
        width=1,
    )

    # 6. Drifting eroded stone shards & crumbling basalt dust outside the fractured edges
    for px, py, nx, ny in debris_anchors:
        n_frags = int(rng.integers(2, 6))
        for _ in range(n_frags):
            dist = float(rng.exponential(32.0) + 5.0) * scale
            dist = min(dist, debris_pad * 0.88)
            tang = float(rng.uniform(-24.0, 24.0)) * scale
            fx = px + nx * dist - ny * tang
            fy = py + ny * dist + nx * tang
            # Size tapers down as fragments drift farther into dust
            size_decay = max(0.22, 1.0 - dist / (debris_pad * 0.92))
            rad = float(rng.uniform(2.2, 13.5)) * scale * size_decay
            if rad < 2.2:
                # Fine drifting dust speck
                alpha = int(rng.integers(80, 195) * size_decay)
                col = (139, 148, 163) if rng.random() > 0.16 else plate.nebula_primary
                draw.ellipse([fx - rad, fy - rad, fx + rad, fy + rad], fill=(*col, alpha))
            else:
                # Angular fractured basalt rock chip
                nv = int(rng.integers(4, 7))
                angs = np.sort(rng.uniform(0, 2 * math.pi, size=nv))
                poly = [
                    (fx + math.cos(a) * rad * float(rng.uniform(0.55, 1.15)),
                     fy + math.sin(a) * rad * float(rng.uniform(0.55, 1.15)))
                    for a in angs
                ]
                shade = int(rng.integers(28, 66))
                alpha = int(min(240, rng.integers(145, 240) * (0.45 + 0.55 * size_decay)))
                draw.polygon(poly, fill=(shade, shade + 4, shade + 10, alpha))
                # Faint highlight facet on one edge
                rim_col = (*plate.nebula_primary, int(alpha * 0.45)) if rng.random() < 0.22 else (112, 124, 142, int(alpha * 0.65))
                draw.line([poly[0], poly[1]], fill=rim_col, width=1)

    # 7. Resize upscaled artwork cleanly (Lanczos, exact portrait aspect ratio, ZERO cropping!)
    art_resized = art_img.convert("RGB").resize((art_w, art_h), Image.Resampling.LANCZOS)
    art_signed, wm_info = apply_plate_artist_watermark(art_resized, plate.watermark_corner, sans_font)
    out.paste(art_signed.convert("RGBA"), (ax0, ay0))

    # Crisp dark bezel lip framing the inner artwork
    draw.rectangle([ax0 - 1, ay0 - 1, ax1, ay1], outline=(9, 11, 14, 235), width=2)

    return out, wm_info, (ax0, ay0, ax1, ay1)


def apply_beam_breakout_overlay(
    canvas: Image.Image,
    art_rect: tuple[int, int, int, int],
    plate: PlateSpec,
    art_img_resized: Image.Image,
) -> Image.Image:
    """Allow key luminous energy beams or edges (especially the white/rainbow
    prism ray in Plate 03) to subtly break out through the eroded stone frame
    onto the cool `#0D0F12` starfield/dust canvas."""
    if plate.beam_effect == "none":
        return canvas

    w, h = canvas.size
    ax0, ay0, ax1, ay1 = art_rect
    art_w = ax1 - ax0
    art_h = ay1 - ay0
    scale = art_h / 2240.0

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    if plate.beam_effect == "prism":
        # Measure exact y-position of the bright white incident ray on the left edge
        # and the bright rainbow ray band on the right edge of Plate 03!
        arr = np.asarray(art_img_resized, dtype=np.float32)
        left_strip = arr[:, :max(8, art_w // 80), :].mean(axis=(1, 2))
        # Restrict search to middle band (25%..65%)
        l_lo, l_hi = int(art_h * 0.25), int(art_h * 0.65)
        y_left_rel = l_lo + int(np.argmax(left_strip[l_lo:l_hi]))
        y_left = ay0 + y_left_rel

        right_strip = arr[:, -max(8, art_w // 80):, :]
        # Rainbow has high saturation + luminance in 40%..75%
        r_sat = (right_strip.max(axis=2) - right_strip.min(axis=2)).mean(axis=1)
        r_lum = right_strip.mean(axis=(1, 2))
        r_score = r_sat * 1.4 + r_lum * 0.6
        r_lo, r_hi = int(art_h * 0.40), int(art_h * 0.72)
        r_band = np.where(r_score[r_lo:r_hi] > r_score[r_lo:r_hi].max() * 0.45)[0]
        if len(r_band) > 0:
            y_right_top = ay0 + r_lo + int(r_band[0])
            y_right_bot = ay0 + r_lo + int(r_band[-1])
        else:
            y_right_top = ay0 + int(art_h * 0.48)
            y_right_bot = ay0 + int(art_h * 0.56)

        # Render smooth anti-aliased breaking beams via SVG -> rsvg-convert
        # 1. White incident beam extending LEFT out through the eroded border (gentle slope ~ -0.17 going left)
        left_len = min(ax0 - 80, 920.0 * scale)
        lx1 = float(ax0 + 8)
        ly1 = float(y_left)
        lx0 = lx1 - left_len
        ly0 = ly1 - left_len * 0.165

        # 2. 5-band spectral rainbow beam breaking RIGHT out through the eroded border (slope ~ +0.29 going right)
        right_len = min(w - ax1 - 40, 740.0 * scale)
        rx0 = float(ax1 - 8)
        rx1 = rx0 + right_len
        band_h = max(36.0 * scale, float(y_right_bot - y_right_top))
        ray_colors = [
            ("#FF5757", 0.00),
            ("#FFB020", 0.22),
            ("#34E89E", 0.48),
            ("#2CE6FF", 0.72),
            ("#C06BFF", 1.00),
        ]
        ray_polys = []
        n_rays = len(ray_colors)
        for idx, (hex_c, _) in enumerate(ray_colors):
            f0 = idx / n_rays
            f1 = (idx + 1) / n_rays
            ry0_a = y_right_top + band_h * f0
            ry0_b = y_right_top + band_h * f1
            # Slight natural prism fan-out as the beam travels outward
            spread = 1.48
            mid_r = (y_right_top + y_right_bot) * 0.5 + right_len * 0.285
            ry1_a = mid_r + (ry0_a - (y_right_top + y_right_bot) * 0.5) * spread
            ry1_b = mid_r + (ry0_b - (y_right_top + y_right_bot) * 0.5) * spread
            gid = f"rayGrad{idx}"
            ray_polys.append((gid, hex_c, f"{rx0:.1f},{ry0_a:.1f} {rx1:.1f},{ry1_a:.1f} {rx1:.1f},{ry1_b:.1f} {rx0:.1f},{ry0_b:.1f}"))

        defs_lines = [
            f'    <linearGradient id="whiteBeam" x1="100%" y1="50%" x2="0%" y2="50%">'
            f'<stop offset="0%" stop-color="#F2F4F8" stop-opacity="0.82"/>'
            f'<stop offset="28%" stop-color="#E4E8EF" stop-opacity="0.46"/>'
            f'<stop offset="72%" stop-color="#2CE6FF" stop-opacity="0.14"/>'
            f'<stop offset="100%" stop-color="#2CE6FF" stop-opacity="0.0"/>'
            f'</linearGradient>',
            f'    <filter id="beamBlur" x="-20%" y="-40%" width="140%" height="180%"><feGaussianBlur stdDeviation="{round(12.0 * scale, 1)}"/></filter>',
            f'    <filter id="beamSoft" x="-20%" y="-40%" width="140%" height="180%"><feGaussianBlur stdDeviation="{round(4.0 * scale, 1)}"/></filter>',
        ]
        for gid, hex_c, _ in ray_polys:
            defs_lines.append(
                f'    <linearGradient id="{gid}" x1="0%" y1="30%" x2="100%" y2="70%">'
                f'<stop offset="0%" stop-color="{hex_c}" stop-opacity="0.72"/>'
                f'<stop offset="40%" stop-color="{hex_c}" stop-opacity="0.34"/>'
                f'<stop offset="100%" stop-color="{hex_c}" stop-opacity="0.0"/>'
                f'</linearGradient>'
            )

        body_lines = [
            # Soft outer glow + crisp white core beam breaking leftward
            f'  <line x1="{lx1:.1f}" y1="{ly1:.1f}" x2="{lx0:.1f}" y2="{ly0:.1f}" stroke="url(#whiteBeam)" stroke-width="{round(28 * scale, 1)}" stroke-linecap="round" filter="url(#beamBlur)"/>',
            f'  <line x1="{lx1:.1f}" y1="{ly1:.1f}" x2="{lx0:.1f}" y2="{ly0:.1f}" stroke="url(#whiteBeam)" stroke-width="{round(9.5 * scale, 1)}" stroke-linecap="round" filter="url(#beamSoft)"/>',
        ]
        # Soft glow + defined rainbow prism rays breaking rightward
        for gid, _, pts_s in ray_polys:
            body_lines.append(f'  <polygon points="{pts_s}" fill="url(#{gid})" filter="url(#beamBlur)" opacity="0.80"/>')
        for gid, _, pts_s in ray_polys:
            body_lines.append(f'  <polygon points="{pts_s}" fill="url(#{gid})" filter="url(#beamSoft)" opacity="0.88"/>')

        svg = (
            f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n'
            f'  <defs>\n' + "\n".join(defs_lines) + "\n  </defs>\n"
            + "\n".join(body_lines) + "\n</svg>\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "beam.svg"
            pp = Path(tmp) / "beam.png"
            sp.write_text(svg, encoding="utf-8")
            subprocess.run(["rsvg-convert", "-w", str(w), "-h", str(h), str(sp), "-o", str(pp)], check=True)
            with Image.open(pp) as bim:
                overlay = bim.convert("RGBA")

    elif plate.beam_effect in ("crimson", "binary", "ascend"):
        # Subtle atmospheric light bleed escaping eroded stone fracture edges
        if plate.beam_effect == "crimson":
            gx, gy, rx, ry, col = ax1 - 30, ay0 + int(art_h * 0.72), 240 * scale, 220 * scale, "#FF5757"
            op = 0.24
        elif plate.beam_effect == "binary":
            gx, gy, rx, ry, col = ax0, ay0 + int(art_h * 0.48), 220 * scale, 260 * scale, "#2CE6FF"
            op = 0.22
        else:  # ascend
            gx, gy, rx, ry, col = ax0 + int(art_w * 0.44), ay0, 260 * scale, 210 * scale, "#FFB020"
            op = 0.22

        svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <radialGradient id="g1" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{col}" stop-opacity="{op}"/>
      <stop offset="55%" stop-color="{col}" stop-opacity="{op * 0.35:.3f}"/>
      <stop offset="100%" stop-color="{col}" stop-opacity="0.0"/>
    </radialGradient>
  </defs>
  <ellipse cx="{gx:.1f}" cy="{gy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="url(#g1)"/>
</svg>
"""
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "glow.svg"
            pp = Path(tmp) / "glow.png"
            sp.write_text(svg, encoding="utf-8")
            subprocess.run(["rsvg-convert", "-w", str(w), "-h", str(h), str(sp), "-o", str(pp)], check=True)
            with Image.open(pp) as bim:
                overlay = bim.convert("RGBA")

    # Additive-like screen composite so rays glow naturally over the dark void & stone border
    base_arr = np.asarray(canvas.convert("RGB"), dtype=np.float32) / 255.0
    ov_arr = np.asarray(overlay, dtype=np.float32) / 255.0
    ov_rgb = ov_arr[..., :3]
    ov_a = ov_arr[..., 3:4]
    screened = 1.0 - (1.0 - base_arr) * (1.0 - ov_rgb)
    out_arr = base_arr * (1.0 - ov_a) + screened * ov_a
    return Image.fromarray(np.clip(out_arr * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def build_typography_svg(
    w: int,
    h: int,
    plate: PlateSpec,
    layout_mode: str,   # "portrait-left-text", "portrait-right-text", "landscape-bottom-left", "landscape-bottom-right"
    sans_font: str,
    mono_font: str,
) -> str:
    """Build crisp geometric sans/mono typography lockup with vertical spectral
    accent bar (`#2CE6FF` -> `#C06BFF` -> `#FF5757`)."""
    is_uw = (w / h) > 2.0
    is_landscape = layout_mode.startswith("landscape")

    if not is_landscape:
        ts = 1.0 if not is_uw else 0.88
        if not is_uw:
            # 5120x2880 (16:9)
            bar_x = 420.0 if layout_mode == "portrait-left-text" else 2640.0
            cy = 1440.0
        else:
            # 5120x2160 (21:9 Ultrawide)
            bar_x = 580.0 if layout_mode == "portrait-left-text" else 2500.0
            cy = 1080.0
        title_size = round(132.0 * ts, 1)
        sub_size = round(34.0 * ts, 1)
        plate_size = round(34.0 * ts, 1)
        credit_size = round(24.0 * ts, 1)
        eyebrow_size = round(21.0 * ts, 1)
        bar_h = 540.0 * ts
        bar_top = cy - bar_h * 0.50
        bar_bot = cy + bar_h * 0.50
        tx = bar_x + 54.0 * ts
        eyebrow_y = round(cy - 196.0 * ts, 1)
        title_y1 = round(cy - 78.0 * ts, 1)
        title_y2 = round(cy + 44.0 * ts, 1)
        sub_y = round(cy + 114.0 * ts, 1)
        rule_y = round(cy + 154.0 * ts, 1)
        plate_y = round(cy + 216.0 * ts, 1)
        credit_y = round(cy + 276.0 * ts, 1)
        rule_w = 1120.0 * ts
        two_line_title = True
    else:
        # Landscape full-bleed plates: compact, razor-sharp editorial lockup in lower corner
        # over a soft dark vignette so artwork stays unobstructed!
        ts = 0.88 if not is_uw else 0.78
        bar_x = 180.0 if layout_mode == "landscape-bottom-left" else (w - 1520.0 * ts - 180.0)
        cy = h - 320.0 * ts
        title_size = round(92.0 * ts, 1)
        sub_size = round(27.0 * ts, 1)
        plate_size = round(28.0 * ts, 1)
        credit_size = round(21.0 * ts, 1)
        eyebrow_size = round(18.5 * ts, 1)
        bar_h = 330.0 * ts
        bar_top = cy - bar_h * 0.52
        bar_bot = cy + bar_h * 0.48
        tx = bar_x + 42.0 * ts
        eyebrow_y = round(cy - 122.0 * ts, 1)
        title_y1 = round(cy - 36.0 * ts, 1)
        title_y2 = title_y1
        sub_y = round(cy + 18.0 * ts, 1)
        rule_y = round(cy + 48.0 * ts, 1)
        plate_y = round(cy + 98.0 * ts, 1)
        credit_y = round(cy + 144.0 * ts, 1)
        rule_w = 1160.0 * ts
        two_line_title = False

    bar_w = round(10.0 * ts, 1)
    sans_esc = xml_escape(sans_font)
    mono_esc = xml_escape(mono_font)
    num_esc = xml_escape(plate.number)
    title_esc = xml_escape(plate.title)
    slash_dx = round(14.0 * ts, 1)

    if two_line_title:
        title_shadow_svg = (
            f'    <text x="{tx:.1f}" y="{title_y1}" font-family="{sans_esc}" font-weight="800" font-size="{title_size}" letter-spacing="{round(6.0 * ts, 1)}" fill="#040507">ERODED</text>\n'
            f'    <text x="{tx:.1f}" y="{title_y2}" font-family="{sans_esc}" font-weight="800" font-size="{title_size}" letter-spacing="{round(6.0 * ts, 1)}" fill="#040507">DREAMSCAPES</text>'
        )
        title_main_svg = (
            f'  <text x="{tx:.1f}" y="{title_y1}" font-family="{sans_esc}" font-weight="800" font-size="{title_size}" letter-spacing="{round(6.0 * ts, 1)}" fill="url(#chalkBone)">ERODED</text>\n'
            f'  <text x="{tx:.1f}" y="{title_y2}" font-family="{sans_esc}" font-weight="800" font-size="{title_size}" letter-spacing="{round(6.0 * ts, 1)}" fill="url(#chalkBone)">DREAMSCAPES</text>'
        )
    else:
        title_shadow_svg = f'    <text x="{tx:.1f}" y="{title_y1}" font-family="{sans_esc}" font-weight="800" font-size="{title_size}" letter-spacing="{round(5.0 * ts, 1)}" fill="#040507">ERODED DREAMSCAPES</text>'
        title_main_svg = f'  <text x="{tx:.1f}" y="{title_y1}" font-family="{sans_esc}" font-weight="800" font-size="{title_size}" letter-spacing="{round(5.0 * ts, 1)}" fill="url(#chalkBone)">ERODED DREAMSCAPES</text>'

    # Optional subtle geometric prism emblem above eyebrow on portrait plates
    emblem_svg = ""
    if not is_landscape:
        ex = tx + 18.0 * ts
        ey = eyebrow_y - 68.0 * ts
        er = 22.0 * ts
        emblem_svg = (
            f'  <polygon points="{ex:.1f},{ey - er:.1f} {ex + er * 0.92:.1f},{ey + er * 0.68:.1f} {ex - er * 0.92:.1f},{ey + er * 0.68:.1f}" '
            f'fill="none" stroke="url(#prismBar)" stroke-width="{round(2.6 * ts, 2)}"/>\n'
            f'  <line x1="{ex - er * 1.9:.1f}" y1="{ey + 2 * ts:.1f}" x2="{ex - er * 0.35:.1f}" y2="{ey + 2 * ts:.1f}" stroke="#F2F4F8" stroke-width="{round(2.0 * ts, 2)}" stroke-opacity="0.85"/>\n'
            f'  <line x1="{ex + er * 0.35:.1f}" y1="{ey + 2 * ts:.1f}" x2="{ex + er * 2.1:.1f}" y2="{ey - 3 * ts:.1f}" stroke="#2CE6FF" stroke-width="{round(2.0 * ts, 2)}" stroke-opacity="0.90"/>\n'
            f'  <line x1="{ex + er * 0.35:.1f}" y1="{ey + 4 * ts:.1f}" x2="{ex + er * 2.1:.1f}" y2="{ey + 5 * ts:.1f}" stroke="#C06BFF" stroke-width="{round(2.0 * ts, 2)}" stroke-opacity="0.85"/>\n'
            f'  <line x1="{ex + er * 0.35:.1f}" y1="{ey + 6 * ts:.1f}" x2="{ex + er * 2.1:.1f}" y2="{ey + 13 * ts:.1f}" stroke="#FF5757" stroke-width="{round(2.0 * ts, 2)}" stroke-opacity="0.85"/>'
        )

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <linearGradient id="prismBar" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#2CE6FF"/>
      <stop offset="50%" stop-color="#C06BFF"/>
      <stop offset="100%" stop-color="#FF5757"/>
    </linearGradient>

    <linearGradient id="prismRule" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#2CE6FF" stop-opacity="0.95"/>
      <stop offset="45%" stop-color="#C06BFF" stop-opacity="0.82"/>
      <stop offset="78%" stop-color="#FF5757" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#262C36" stop-opacity="0.0"/>
    </linearGradient>

    <linearGradient id="chalkBone" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#F7F9FC"/>
      <stop offset="65%" stop-color="#F2F4F8"/>
      <stop offset="100%" stop-color="#CBD3DF"/>
    </linearGradient>

    <filter id="txtShadow" x="-15%" y="-25%" width="140%" height="160%">
      <feGaussianBlur stdDeviation="{round(8.5 * ts, 1)}"/>
    </filter>

    <filter id="barGlow" x="-150%" y="-10%" width="400%" height="120%">
      <feGaussianBlur stdDeviation="{round(10.0 * ts, 1)}"/>
    </filter>
  </defs>

  <!-- Soft Drop Shadow Pass -->
  <g filter="url(#txtShadow)" transform="translate({round(3.0 * ts, 1)}, {round(5.0 * ts, 1)})" opacity="0.85">
{title_shadow_svg}
    <text x="{tx + 2 * ts:.1f}" y="{sub_y}" font-family="{mono_esc}" font-weight="700" font-size="{sub_size}" letter-spacing="{round(8.5 * ts, 1)}" fill="#040507">THE REFRACTED VOID — VOLUME I</text>
    <text x="{tx + 2 * ts:.1f}" y="{plate_y}" font-family="{mono_esc}" font-weight="600" font-size="{plate_size}" letter-spacing="{round(1.0 * ts, 1)}" fill="#040507">{num_esc} // {title_esc}</text>
  </g>

  <!-- Crisp Vertical Spectral Gradient Bar (#2CE6FF -> #C06BFF -> #FF5757) -->
  <rect x="{bar_x - bar_w * 0.5:.1f}" y="{bar_top:.1f}" width="{bar_w:.1f}" height="{bar_bot - bar_top:.1f}" rx="{round(bar_w * 0.5, 1)}" fill="url(#prismBar)" filter="url(#barGlow)" opacity="0.42"/>
  <rect x="{bar_x - bar_w * 0.5:.1f}" y="{bar_top:.1f}" width="{bar_w:.1f}" height="{bar_bot - bar_top:.1f}" rx="{round(bar_w * 0.5, 1)}" fill="url(#prismBar)"/>

  {emblem_svg}

  <!-- Eyebrow Index -->
  <text x="{tx + 2 * ts:.1f}" y="{eyebrow_y}" font-family="{mono_esc}" font-weight="600" font-size="{eyebrow_size}" letter-spacing="{round(5.8 * ts, 1)}" fill="#8B94A3">REFRACTED ASH  •  PLATE {num_esc} OF {len(PLATES):02d}</text>

  <!-- Main Title: Clean Bold Geometric Sans (#F2F4F8) -->
{title_main_svg}

  <!-- Subtitle: Spectral Cyan (#2CE6FF) -->
  <text x="{tx + 2 * ts:.1f}" y="{sub_y}" font-family="{mono_esc}" font-weight="700" font-size="{sub_size}" letter-spacing="{round(8.5 * ts, 1)}" fill="#2CE6FF">THE REFRACTED VOID — VOLUME I</text>

  <!-- Crisp Hairline Spectral Divider -->
  <rect x="{tx + 2 * ts:.1f}" y="{rule_y:.1f}" width="{rule_w:.1f}" height="{round(2.5 * ts, 1)}" fill="url(#prismRule)"/>

  <!-- Plate Name (#8B94A3 with crisp Spectral Cyan index) -->
  <text x="{tx + 2 * ts:.1f}" y="{plate_y}" font-family="{mono_esc}" font-weight="600" font-size="{plate_size}" letter-spacing="{round(0.8 * ts, 1)}"><tspan fill="#2CE6FF" font-weight="700">{num_esc}</tspan><tspan dx="{slash_dx}" fill="#C06BFF" font-weight="700">//</tspan><tspan dx="{slash_dx}" fill="#8B94A3">{title_esc}</tspan></text>

  <!-- Credit Line: Refractor Amber (#FFB020) -->
  <text x="{tx + 2 * ts:.1f}" y="{credit_y}" font-family="{mono_esc}" font-weight="600" font-size="{credit_size}" letter-spacing="{round(2.6 * ts, 1)}" fill="#FFB020">ORIGINAL ART BY TECHAERIS — SPECTRAL PRISM EDITION</text>
</svg>
"""


def render_portrait_variant(
    art_img: Image.Image,
    w: int,
    h: int,
    plate: PlateSpec,
    sans_font: str,
    mono_font: str,
) -> tuple[Image.Image, str, str]:
    idx_num = int(plate.number)
    art_on_right = (idx_num % 2 == 1)  # Odd: Art RIGHT / Text LEFT; Even: Art LEFT / Text RIGHT
    is_uw = (w / h) > 2.0
    src_w, src_h = art_img.size
    src_ratio = src_w / src_h  # Exact ~0.6712 (784/1168), ZERO cropping!

    if not is_uw:
        # 5120x2880 (16:9)
        art_h = 2240
        art_w = int(round(art_h * src_ratio))  # ~1504
        pad_x, pad_y = 88, 88
        art_cx = 3760.0 if art_on_right else 1360.0
        art_cy = 1440.0
    else:
        # 5120x2160 (21:9 Ultrawide)
        art_h = 1720
        art_w = int(round(art_h * src_ratio))  # ~1154
        pad_x, pad_y = 70, 70
        art_cx = 3820.0 if art_on_right else 1300.0
        art_cy = 1080.0

    # 1. Obsidian starfield/dust canvas
    bg = generate_void_starfield_canvas(w, h, plate, art_cx, art_cy).convert("RGBA")

    # 2. Typography lockup on opposite side
    layout_mode = "portrait-left-text" if art_on_right else "portrait-right-text"
    svg_text = build_typography_svg(w, h, plate, layout_mode, sans_font, mono_font)
    with tempfile.TemporaryDirectory() as tmp:
        sp = Path(tmp) / "txt.svg"
        pp = Path(tmp) / "txt.png"
        sp.write_text(svg_text, encoding="utf-8")
        subprocess.run(["rsvg-convert", "-w", str(w), "-h", str(h), str(sp), "-o", str(pp)], check=True)
        with Image.open(pp) as ov:
            bg.alpha_composite(ov.convert("RGBA"))

    # 3. Crumbling, eroding cracked-stone plate with uncropped artwork & subtle watermark
    plate_rgba, wm_info, (local_ax0, local_ay0, local_ax1, local_ay1) = create_eroded_stone_plate(
        art_img, art_w, art_h, pad_x, pad_y, plate, sans_font
    )
    px = int(round(art_cx - plate_rgba.width / 2.0))
    py = int(round(art_cy - plate_rgba.height / 2.0))
    bg.alpha_composite(plate_rgba, (px, py))

    # 4. Light beams subtly breaking out through eroded border (especially Plate 03!)
    art_resized = art_img.convert("RGB").resize((art_w, art_h), Image.Resampling.LANCZOS)
    abs_rect = (px + local_ax0, py + local_ay0, px + local_ax1, py + local_ay1)
    final_rgb = apply_beam_breakout_overlay(bg.convert("RGB"), abs_rect, plate, art_resized)

    side_lbl = "Portrait — Art RIGHT / Text LEFT" if art_on_right else "Portrait — Art LEFT / Text RIGHT"
    return final_rgb, side_lbl, wm_info


def render_landscape_variant(
    art_img: Image.Image,
    w: int,
    h: int,
    plate: PlateSpec,
    sans_font: str,
    mono_font: str,
) -> tuple[Image.Image, str, str]:
    """Edge-to-edge full-bleed landscape presentation for both 16:9 (DP-5) and
    21:9 (DP-7) with ZERO cropping and ZERO blurred side bars:
      - Full vertical bleed (`art_h = h`, exact `1168:784` aspect ratio preserved)
      - Organic eroded-dust / atmospheric obsidian-starfield extension across any
        wider ultrawide margin (never a blurred/mirrored bar, never cropping artwork!)
      - Soft dark vignette behind the typography lockup in the lower corner
      - Subtle adaptive `artwork by TECHAERIS` watermark in the opposite bottom corner
    """
    is_uw = (w / h) > 2.0
    src_w, src_h = art_img.size
    src_ratio = src_w / src_h  # 1.4898 (1168/784)

    # Full-height uncropped artwork
    art_h = h
    art_w = min(w, int(round(art_h * src_ratio)))  # 4290 on 5120x2880; 3218 on 5120x2160
    art_resized = art_img.convert("RGB").resize((art_w, art_h), Image.Resampling.LANCZOS)

    # Stamp watermark directly onto the uncropped artwork corner (opposite the typography)
    art_signed, wm_info = apply_plate_artist_watermark(art_resized, plate.watermark_corner, sans_font)

    # Typography sits on the bottom corner opposite the watermark
    text_on_left = (plate.watermark_corner == "bottom-right")
    layout_mode = "landscape-bottom-left" if text_on_left else "landscape-bottom-right"

    # Position the full-height uncropped artwork:
    # On 16:9: centered nicely (with gentle atmospheric bleed across the narrow 415px edges).
    # On 21:9: shifted slightly opposite the typography so the typography rests in deep
    #          obsidian starfield + soft vignette while the entire artwork breathes!
    margin_total = w - art_w
    if not is_uw:
        art_x0 = margin_total // 2
    else:
        art_x0 = int(round(margin_total * (0.76 if text_on_left else 0.24)))

    art_cx = art_x0 + art_w * 0.5
    art_cy = h * 0.5

    # 1. Build cool `#0D0F12` deep-space starfield canvas (NO blurred image bars!)
    bg = generate_void_starfield_canvas(w, h, plate, art_cx, art_cy).convert("RGB")
    bg_arr = np.asarray(bg, dtype=np.float32)

    # 2. Composite full-height artwork with organic eroded-stone / dust feathered edge dissolve
    #    on left/right boundaries where the artwork meets the void starfield (top & bottom are 100% full bleed!)
    art_arr = np.asarray(art_signed, dtype=np.float32)
    rng = np.random.default_rng(plate.seed + 8888)

    # Create smooth horizontal alpha mask that is 1.0 across the entire subject and gently
    # erodes/dissolves ONLY along the outer ~5% horizontal border strips so there is zero hard seam
    # and zero cropped imagery!
    feather_px = max(60, int(round(art_w * 0.055)))
    alpha_1d = np.ones(art_w, dtype=np.float32)
    if art_x0 > 0:
        t_l = np.linspace(0.0, 1.0, feather_px, dtype=np.float32)
        alpha_1d[:feather_px] = t_l * t_l * (3.0 - 2.0 * t_l)
    if art_x0 + art_w < w:
        t_r = np.linspace(1.0, 0.0, feather_px, dtype=np.float32)
        alpha_1d[-feather_px:] = t_r * t_r * (3.0 - 2.0 * t_r)

    # Modulate the edge dissolve subtly with multi-scale cracked-dust noise for an organic eroded blend
    edge_noise = fbm_2d(art_h // 4, art_w // 4, [(8, 8, 0.55), (22, 22, 0.45)], rng)
    edge_noise_full = np.asarray(
        Image.fromarray((edge_noise * 255.0).astype(np.uint8), mode="L").resize(
            (art_w, art_h), Image.Resampling.BILINEAR
        ),
        dtype=np.float32,
    ) / 255.0

    alpha_2d = np.broadcast_to(alpha_1d[None, :], (art_h, art_w)).copy()
    # Apply organic noise only inside the feathered outer edge bands (0 < alpha < 1)
    in_band = (alpha_2d > 0.001) & (alpha_2d < 0.999)
    alpha_2d[in_band] = np.clip(alpha_2d[in_band] + (edge_noise_full[in_band] - 0.5) * 0.24, 0.0, 1.0)

    roi = bg_arr[:, art_x0:art_x0 + art_w, :]
    bg_arr[:, art_x0:art_x0 + art_w, :] = roi * (1.0 - alpha_2d[..., None]) + art_arr * alpha_2d[..., None]

    # 3. Soft dark vignette behind the typography lockup (ensuring crisp WCAG contrast over full-bleed art)
    yy, xx = np.mgrid[0:h // 4, 0:w // 4].astype(np.float32)
    nx = xx / max(w // 4 - 1, 1)
    ny = yy / max(h // 4 - 1, 1)

    vx_center = 0.16 if text_on_left else 0.84
    vy_center = 0.90
    dx = (nx - vx_center) / (0.46 if not is_uw else 0.40)
    dy = (ny - vy_center) / 0.36
    vign_mask = np.exp(- (dx * dx + dy * dy) * 1.15) * 0.78
    # Also subtle bottom bar grounding gradient
    bot_grad = np.clip((ny - 0.72) / 0.28, 0.0, 1.0) ** 1.6 * 0.42
    dark_strength = np.clip(np.maximum(vign_mask, bot_grad), 0.0, 0.82)

    dark_full = np.asarray(
        Image.fromarray((dark_strength * 255.0).astype(np.uint8), mode="L").resize(
            (w, h), Image.Resampling.BICUBIC
        ),
        dtype=np.float32,
    ) / 255.0

    void_rgb = np.array([10.0, 12.0, 15.0], dtype=np.float32)
    bg_arr = bg_arr * (1.0 - dark_full[..., None]) + void_rgb * dark_full[..., None]

    composed = Image.fromarray(np.clip(bg_arr, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

    # 4. Subtle drifting eroded rock specks near the outer dissolve seams
    sdraw = ImageDraw.Draw(composed)
    for seam_x, dir_x in [(art_x0, -1.0), (art_x0 + art_w, 1.0)]:
        if 10 < seam_x < w - 10:
            for _ in range(42):
                sy = float(rng.uniform(40, h - 40))
                sx = seam_x + dir_x * float(rng.exponential(36.0))
                r = float(rng.uniform(1.5, 5.5))
                shade = int(rng.integers(32, 72))
                sdraw.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(shade, shade + 4, shade + 9, int(rng.integers(75, 165))))

    # 5. Render crisp geometric typography lockup over the dark vignette
    svg_text = build_typography_svg(w, h, plate, layout_mode, sans_font, mono_font)
    with tempfile.TemporaryDirectory() as tmp:
        sp = Path(tmp) / "txt.svg"
        pp = Path(tmp) / "txt.png"
        sp.write_text(svg_text, encoding="utf-8")
        subprocess.run(["rsvg-convert", "-w", str(w), "-h", str(h), str(sp), "-o", str(pp)], check=True)
        with Image.open(pp) as ov:
            composed.alpha_composite(ov.convert("RGBA"))

    side_lbl = f"Landscape — Full-Bleed Edge-to-Edge (Text {'Bottom-Left' if text_on_left else 'Bottom-Right'})"
    return composed.convert("RGB"), side_lbl, wm_info


def render_plate_variant(
    src_path: Path,
    out_path: Path,
    w: int,
    h: int,
    plate: PlateSpec,
    sans_font: str,
    mono_font: str,
) -> str:
    with Image.open(src_path) as im:
        art_img = im.convert("RGB")

    if plate.orientation == "portrait":
        final_rgb, side_lbl, wm_info = render_portrait_variant(art_img, w, h, plate, sans_font, mono_font)
    else:
        final_rgb, side_lbl, wm_info = render_landscape_variant(art_img, w, h, plate, sans_font, mono_font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_out = out_path.with_name(f".tmp.{out_path.name}")
    final_rgb.save(tmp_out, format="JPEG", quality=95, subsampling=0, optimize=True)
    tmp_out.replace(out_path)
    return f"{out_path.name} ({w}x{h}) [{side_lbl}] [WM: {wm_info}] — {plate.number} // {plate.title}"


def resolve_source(upscaled_dir: Path | None, filename: str) -> Path:
    stem = Path(filename).stem
    if upscaled_dir and upscaled_dir.is_dir():
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            cand = upscaled_dir / f"{stem}{ext}"
            if cand.is_file():
                return cand
    raw = RAW_DIR / filename
    if raw.is_file():
        return raw
    raise FileNotFoundError(f"Could not locate source artwork for {filename}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Compose Eroded Dreamscapes wallpapers.")
    parser.add_argument("--upscaled-dir", type=Path, default=None, help="Directory with high-fidelity-4x upscaled images")
    parser.add_argument("--only", nargs="*", help="Only render specific plate numbers (e.g., 01 03 04)")
    parser.add_argument("--mode", choices=["both", "16x9", "21x9"], default="both")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    sans_font = resolve_font_family(
        ["Montserrat:style=Bold", "Montserrat", "Commissioner:style=Bold", "Commissioner", "Adwaita Sans"],
        "sans-serif",
    )
    mono_font = resolve_font_family(
        ["JetBrainsMono Nerd Font", "JetBrains Mono", "Adwaita Mono"],
        "monospace",
    )

    print(f"Geometric sans font : {sans_font}")
    print(f"Monospace font      : {mono_font}")
    print(f"Upscaled dir        : {args.upscaled_dir or '(using backgrounds/raw)'}")

    selected = PLATES
    if args.only:
        want = set(args.only)
        selected = [p for p in PLATES if p.number in want or p.filename in want]

    jobs: list[tuple[Path, Path, int, int, PlateSpec]] = []
    for p in selected:
        src = resolve_source(args.upscaled_dir, p.filename)
        if args.mode in ("both", "16x9"):
            jobs.append((src, OUT_16X9_DIR / p.filename, 5120, 2880, p))
        if args.mode in ("both", "21x9"):
            jobs.append((src, OUT_21X9_DIR / p.filename, 5120, 2160, p))

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [
            pool.submit(render_plate_variant, src, dst, w, h, p, sans_font, mono_font)
            for src, dst, w, h, p in jobs
        ]
        for fut in futs:
            print("  [OK]", fut.result())

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
