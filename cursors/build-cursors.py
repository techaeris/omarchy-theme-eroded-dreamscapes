#!/usr/bin/env python3
"""Build the RefractedShard dual XCursor (24/32/48px), native SVG Hyprcursor (.hlc)
pack, and cursor contact sheet (`assets/cursor-preview.webp`).

Designed for Eroded Dreamscapes (`eroded-dreamscapes`) — "Refracted Ash" palette:
  - Sharp angular obsidian-shard pointer: Void Basalt (`#0D0F12`) & Deep Void (`#07080A`)
    faceted shard body with crisp Chalk Bone (`#F2F4F8`) bevel outline, luminous
    Spectral Cyan (`#2CE6FF`) razor edge highlight, and Astral Violet (`#C06BFF`) core split
  - Animated Wait Spinner (`wait` / `progress`): 8-frame spinning spectral prism vortex
    (`#2CE6FF`, `#34E89E`, `#FFB020`, `#FF5757`, `#C06BFF`) rotating around an obsidian core
  - Full 24-shape XCursor + Hyprcursor set with 70 standard X11/Wayland symlinks
  - Strict permissions (`0755` dirs, `0644` files) and binary/zip verification

Run:
  uv run --with pillow python3 cursors/build-cursors.py
"""

from __future__ import annotations

import math
import os
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

THEME_NAME = "RefractedShard"
THEME_COMMENT = "RefractedShard — Angular obsidian-shard & spectral prism cursor pack for Eroded Dreamscapes"

# Refracted Ash Palette
BASALT = "#0D0F12"
DEEP_VOID = "#07080A"
DUST_SLATE = "#161A20"
HAIRLINE = "#262C36"
SOFT_CHALK = "#E4E8EF"
CHALK_BONE = "#F2F4F8"
PEBBLE = "#8B94A3"
CYAN = "#2CE6FF"
CORAL = "#FF5757"
AMBER = "#FFB020"
EMERALD = "#34E89E"
VIOLET = "#C06BFF"

SIZES = (24, 32, 48)
FRAME_DELAY_MS = 85

OVERRIDES: dict[str, list[str]] = {
    "alias": ["3085a0e285430894940527032f8b26df", "dnd-link", "link"],
    "all-resize": ["all-scroll", "fleur", "size_all"],
    "col-resize": ["split_h"],
    "context-menu": ["dnd-ask"],
    "copy": ["1081e37283d90000800003c07f3ef6bf", "dnd-copy"],
    "crosshair": ["cross", "cross_reverse", "diamond_cross", "tcross"],
    "default": ["X_cursor", "arrow", "dnd-move", "left_ptr", "move", "top_left_arrow"],
    "ew-resize": ["e-resize", "h_double_arrow", "left_side", "right_side", "sb_h_double_arrow", "size_hor", "w-resize"],
    "grab": ["hand1", "openhand"],
    "grabbing": ["closedhand", "dnd-none"],
    "help": ["d9ce0ab605698f320427677b458ad60b", "question_arrow", "whats_this"],
    "nesw-resize": ["bottom_left_corner", "fd_double_arrow", "ne-resize", "size_bdiag", "sw-resize", "top_right_corner"],
    "not-allowed": ["03b6e0fcb3499374a867c041f52298f0", "crossed_circle", "forbidden", "no-drop"],
    "ns-resize": ["bottom_side", "n-resize", "s-resize", "sb_v_double_arrow", "size_ver", "top_side", "v_double_arrow"],
    "nwse-resize": ["bd_double_arrow", "bottom_right_corner", "nw-resize", "se-resize", "size_fdiag", "top_left_corner"],
    "pointer": ["9d800788f1b08800ae810202380a0822", "e29285e634086352946a0e7090d73106", "hand", "hand2", "pointing_hand"],
    "progress": ["08e8e1c95fe2fc01f976f1e063a24ccd", "3ecb610c1bf2410f44200f48c40d3599", "half-busy", "left_ptr_watch"],
    "row-resize": ["split_v"],
    "text": ["ibeam", "xterm"],
    "wait": ["watch"],
}

HOTSPOTS: dict[str, tuple[float, float]] = {
    "default": (3.0, 2.5),
    "pointer": (11.0, 3.0),
    "text": (16.0, 16.0),
    "vertical-text": (16.0, 16.0),
    "crosshair": (16.0, 16.0),
    "cell": (16.0, 16.0),
    "grab": (16.0, 14.0),
    "grabbing": (16.0, 15.0),
    "all-resize": (16.0, 16.0),
    "ew-resize": (16.0, 16.0),
    "ns-resize": (16.0, 16.0),
    "nwse-resize": (16.0, 16.0),
    "nesw-resize": (16.0, 16.0),
    "col-resize": (16.0, 16.0),
    "row-resize": (16.0, 16.0),
    "not-allowed": (16.0, 16.0),
    "help": (3.0, 2.5),
    "context-menu": (3.0, 2.5),
    "copy": (3.0, 2.5),
    "alias": (3.0, 2.5),
    "zoom-in": (14.0, 14.0),
    "zoom-out": (14.0, 14.0),
    "wait": (16.0, 16.0),
    "progress": (3.0, 2.5),
}


def svg_wrap(body: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32">\n'
        "  <defs>\n"
        '    <linearGradient id="shardCore" x1="0%" y1="0%" x2="100%" y2="100%">\n'
        f'      <stop offset="0%" stop-color="{HAIRLINE}"/>\n'
        f'      <stop offset="42%" stop-color="{DUST_SLATE}"/>\n'
        f'      <stop offset="100%" stop-color="{DEEP_VOID}"/>\n'
        "    </linearGradient>\n"
        '    <linearGradient id="prismEdge" x1="0%" y1="0%" x2="100%" y2="100%">\n'
        f'      <stop offset="0%" stop-color="{CYAN}"/>\n'
        f'      <stop offset="52%" stop-color="{VIOLET}"/>\n'
        f'      <stop offset="100%" stop-color="{CORAL}"/>\n'
        "    </linearGradient>\n"
        '    <radialGradient id="voidWell" cx="38%" cy="32%" r="64%">\n'
        f'      <stop offset="0%" stop-color="{DUST_SLATE}"/>\n'
        f'      <stop offset="68%" stop-color="{BASALT}"/>\n'
        f'      <stop offset="100%" stop-color="{DEEP_VOID}"/>\n'
        "    </radialGradient>\n"
        "  </defs>\n"
        f"{body}\n"
        "</svg>\n"
    )


def obsidian_shard_pointer(scale: float = 1.0) -> str:
    """Sharp angular obsidian-shard pointer with luminous #2CE6FF edge highlight."""
    tf = f' transform="scale({scale:.3f})"' if scale != 1.0 else ""
    pts = "3.0,2.5 5.2,24.6 10.0,19.0 13.8,28.4 17.2,26.8 13.2,17.8 22.4,16.4"
    return (
        f"  <g{tf}>\n"
        # Soft spectral cyan ambient shadow offset
        f'    <polygon points="{pts}" transform="translate(0.7, 0.9)" fill="{CYAN}" fill-opacity="0.30"/>\n'
        # Crisp high-visibility Chalk Bone outer stroke so it pops on dark & bright surfaces
        f'    <polygon points="{pts}" fill="none" stroke="{CHALK_BONE}" stroke-width="2.35" stroke-linejoin="miter" stroke-miterlimit="3"/>\n'
        # Dark obsidian faceted shard body
        f'    <polygon points="{pts}" fill="url(#shardCore)"/>\n'
        # Inner chiseled shadow facet (right wing)
        f'    <polygon points="3.0,2.5 10.6,15.6 22.4,16.4" fill="{DEEP_VOID}" fill-opacity="0.55"/>\n'
        # Luminous Spectral Cyan (#2CE6FF) razor leading edge & prism ridge
        f'    <polyline points="5.2,24.0 3.0,2.5 21.8,16.1" fill="none" stroke="{CYAN}" stroke-width="1.35" stroke-linejoin="miter"/>\n'
        # Inner spectral cyan -> violet fracture spine
        f'    <line x1="4.4" y1="4.4" x2="11.2" y2="15.8" stroke="url(#prismEdge)" stroke-width="1.25" stroke-linecap="round"/>\n'
        f'    <line x1="12.2" y1="19.6" x2="15.4" y2="26.4" stroke="{VIOLET}" stroke-width="1.15" stroke-linecap="round" stroke-opacity="0.90"/>\n'
        # Razor white-cyan tip glint
        f'    <polygon points="3.0,2.5 5.6,4.0 4.2,5.6" fill="{CHALK_BONE}"/>\n'
        "  </g>"
    )


def spectral_prism_spinner_svg(cx: float, cy: float, r: float, frame_idx: int) -> str:
    """8-frame spinning spectral prism wait spinner (#2CE6FF, #34E89E, #FFB020, #FF5757, #C06BFF)."""
    angle_offset = frame_idx * 45.0
    palette = [CYAN, EMERALD, AMBER, CORAL, VIOLET]

    # 1. Rotating triangular prism core
    tri_pts = []
    for k in range(3):
        a = math.radians(angle_offset - 90.0 + k * 120.0)
        tx = cx + r * 0.50 * math.cos(a)
        ty = cy + r * 0.50 * math.sin(a)
        tri_pts.append(f"{tx:.2f},{ty:.2f}")
    tri_str = " ".join(tri_pts)

    # 2. Five orbiting spectral prism shards/arcs around the obsidian ring
    arcs = []
    n_seg = 5
    span_deg = 52.0
    orbit = r * 0.80
    for k in range(n_seg):
        a0 = math.radians(angle_offset + k * (360.0 / n_seg))
        a1 = math.radians(angle_offset + k * (360.0 / n_seg) + span_deg)
        x0 = cx + orbit * math.cos(a0)
        y0 = cy + orbit * math.sin(a0)
        x1 = cx + orbit * math.cos(a1)
        y1 = cy + orbit * math.sin(a1)
        col = palette[k]
        arcs.append(
            f'    <path d="M {x0:.2f},{y0:.2f} A {orbit:.2f},{orbit:.2f} 0 0 1 {x1:.2f},{y1:.2f}" '
            f'fill="none" stroke="{col}" stroke-width="{r * 0.22:.2f}" stroke-linecap="round"/>'
        )
        # Sharp leading diamond node on each spectral ray
        arcs.append(
            f'    <circle cx="{x1:.2f}" cy="{y1:.2f}" r="{r * 0.10:.2f}" fill="{CHALK_BONE}" fill-opacity="0.88"/>'
        )

    return (
        "  <g>\n"
        f'    <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r + 1.8:.2f}" fill="{CYAN}" fill-opacity="0.20"/>\n'
        f'    <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r + 0.8:.2f}" fill="url(#voidWell)" stroke="{CHALK_BONE}" stroke-width="1.15"/>\n'
        f'    <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{orbit:.2f}" fill="none" stroke="{HAIRLINE}" stroke-width="1.6"/>\n'
        + "\n".join(arcs) + "\n"
        f'    <polygon points="{tri_str}" fill="{BASALT}" stroke="url(#prismEdge)" stroke-width="1.35" stroke-linejoin="miter"/>\n'
        f'    <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r * 0.14:.2f}" fill="{CYAN}"/>\n'
        "  </g>"
    )


def arrow_double_svg(angle_deg: float, accent: str = CYAN) -> str:
    return (
        f'  <g transform="rotate({angle_deg} 16 16)">\n'
        f'    <path d="M 3.0,16 L 10.6,10.2 L 9.8,13.6 L 22.2,13.6 L 21.4,10.2 L 29.0,16 L 21.4,21.8 L 22.2,18.4 L 9.8,18.4 L 10.6,21.8 Z" '
        f'fill="url(#shardCore)" stroke="{CHALK_BONE}" stroke-width="1.75" stroke-linejoin="miter"/>\n'
        f'    <polygon points="16,13.3 18.7,16 16,18.7 13.3,16" fill="{accent}"/>\n'
        "  </g>"
    )


def split_resize_svg(angle_deg: float) -> str:
    return (
        f'  <g transform="rotate({angle_deg} 16 16)">\n'
        f'    <rect x="14.4" y="4.2" width="3.2" height="23.6" rx="0.8" fill="{BASALT}" stroke="{CYAN}" stroke-width="1.40"/>\n'
        f'    <polygon points="3.2,16 11,10.8 10.2,16 11,21.2" fill="url(#shardCore)" stroke="{CHALK_BONE}" stroke-width="1.50" stroke-linejoin="miter"/>\n'
        f'    <polygon points="28.8,16 21,10.8 21.8,16 21,21.2" fill="url(#shardCore)" stroke="{CHALK_BONE}" stroke-width="1.50" stroke-linejoin="miter"/>\n'
        "  </g>"
    )


def badge_on_pointer(badge_body: str) -> str:
    return obsidian_shard_pointer(0.84) + "\n" + badge_body


def build_svg_map() -> dict[str, list[str]]:
    svgs: dict[str, list[str]] = {}
    svgs["default"] = [svg_wrap(obsidian_shard_pointer())]

    svgs["pointer"] = [svg_wrap(
        f'  <path d="M 11,3.0 C 12.6,3.0 13.4,4.4 13.4,6.0 L 13.4,12.4 L 15.6,11.5 C 17,11.5 17.8,12.5 18,13.6 '
        f'L 20.1,12.8 C 21.5,12.8 22.4,13.8 22.5,15 L 24.4,14.8 C 25.6,15 26.3,16 26.3,17.4 L 25.7,22.8 '
        f'C 25.3,26.2 22.5,28.5 18.8,28.5 L 13.8,28.5 C 10.9,28.5 8.8,26.8 7.5,24.2 L 4.8,18.8 '
        f'C 4.1,17.3 4.8,15.8 6.3,15.5 C 7.5,15.3 8.4,16 9.1,17.2 L 9.1,6.0 C 9.1,4.4 9.7,3.0 11,3.0 Z" '
        f'fill="url(#shardCore)" stroke="{CHALK_BONE}" stroke-width="1.85" stroke-linejoin="round"/>\n'
        f'  <line x1="11.2" y1="6.4" x2="11.2" y2="14.8" stroke="{CYAN}" stroke-width="1.55" stroke-linecap="round"/>\n'
        f'  <line x1="12.2" y1="24.6" x2="21.4" y2="24.6" stroke="{VIOLET}" stroke-width="1.45" stroke-linecap="round"/>'
    )]

    svgs["text"] = [svg_wrap(
        f'  <path d="M 10.2,4.5 L 21.8,4.5 M 10.2,27.5 L 21.8,27.5 M 16,4.5 L 16,27.5" '
        f'fill="none" stroke="{DEEP_VOID}" stroke-width="4.8" stroke-linecap="round"/>\n'
        f'  <path d="M 10.2,4.5 L 21.8,4.5 M 10.2,27.5 L 21.8,27.5 M 16,4.5 L 16,27.5" '
        f'fill="none" stroke="{CHALK_BONE}" stroke-width="1.85" stroke-linecap="round"/>\n'
        f'  <line x1="12.6" y1="16" x2="19.4" y2="16" stroke="{CYAN}" stroke-width="1.90" stroke-linecap="round"/>'
    )]

    svgs["vertical-text"] = [svg_wrap(
        f'  <g transform="rotate(90 16 16)">\n'
        f'    <path d="M 10.2,4.5 L 21.8,4.5 M 10.2,27.5 L 21.8,27.5 M 16,4.5 L 16,27.5" '
        f'fill="none" stroke="{DEEP_VOID}" stroke-width="4.8" stroke-linecap="round"/>\n'
        f'    <path d="M 10.2,4.5 L 21.8,4.5 M 10.2,27.5 L 21.8,27.5 M 16,4.5 L 16,27.5" '
        f'fill="none" stroke="{CHALK_BONE}" stroke-width="1.85" stroke-linecap="round"/>\n'
        f'    <line x1="12.6" y1="16" x2="19.4" y2="16" stroke="{CYAN}" stroke-width="1.90" stroke-linecap="round"/>\n'
        "  </g>"
    )]

    svgs["crosshair"] = [svg_wrap(
        f'  <polygon points="16,7.5 24.5,16 16,24.5 7.5,16" fill="none" stroke="{DEEP_VOID}" stroke-width="3.0"/>\n'
        f'  <polygon points="16,7.5 24.5,16 16,24.5 7.5,16" fill="none" stroke="{CYAN}" stroke-width="1.40"/>\n'
        f'  <path d="M 16,3.0 L 16,11.2 M 16,20.8 L 16,29.0 M 3.0,16 L 11.2,16 M 20.8,16 L 29.0,16" '
        f'stroke="{DEEP_VOID}" stroke-width="3.8" stroke-linecap="round"/>\n'
        f'  <path d="M 16,3.0 L 16,11.2 M 16,20.8 L 16,29.0 M 3.0,16 L 11.2,16 M 20.8,16 L 29.0,16" '
        f'stroke="{CHALK_BONE}" stroke-width="1.75" stroke-linecap="round"/>\n'
        f'  <circle cx="16" cy="16" r="2.0" fill="{CORAL}"/>'
    )]

    svgs["cell"] = [svg_wrap(
        f'  <path d="M 13,4.5 H 19 V 13 H 27.5 V 19 H 19 V 27.5 H 13 V 19 H 4.5 V 13 H 13 Z" '
        f'fill="url(#shardCore)" stroke="{CHALK_BONE}" stroke-width="1.75" stroke-linejoin="miter"/>\n'
        f'  <polygon points="16,13.6 18.4,16 16,18.4 13.6,16" fill="{CYAN}"/>'
    )]

    svgs["grab"] = [svg_wrap(
        f'  <path d="M 10,12 L 10,7.5 C 10,6.3 12.2,6.3 12.2,7.5 L 12.2,12 L 13.8,6.5 C 13.8,5.3 16.2,5.3 16.2,6.5 '
        f'L 16.2,12 L 17.8,7.2 C 17.8,6 20.2,6 20.2,7.2 L 20.2,12.5 L 21.8,9.5 C 21.8,8.4 24,8.6 24,10 L 24,19 '
        f'C 24,23.5 21,26.8 16.5,26.8 L 13.5,26.8 C 9.8,26.8 7.5,24.2 6.8,20.5 L 5.8,14.8 C 5.6,13.4 7.6,12.6 8.6,14 Z" '
        f'fill="url(#shardCore)" stroke="{CHALK_BONE}" stroke-width="1.85" stroke-linejoin="round"/>\n'
        f'  <line x1="11" y1="22.8" x2="20.5" y2="22.8" stroke="{CYAN}" stroke-width="1.60" stroke-linecap="round"/>'
    )]

    svgs["grabbing"] = [svg_wrap(
        f'  <path d="M 8.5,14.5 C 8.5,11.2 11,10 13.2,11 C 14.5,9.8 17.5,9.8 18.8,11 C 21,10.2 23.5,11.6 23.5,14.5 '
        f'L 23.5,20 C 23.5,24.2 20.5,26.8 16.2,26.8 L 13.8,26.8 C 10,26.8 8,24 8,20 Z" '
        f'fill="url(#shardCore)" stroke="{CHALK_BONE}" stroke-width="1.85" stroke-linejoin="round"/>\n'
        f'  <line x1="11.5" y1="22.4" x2="20" y2="22.4" stroke="{VIOLET}" stroke-width="1.65" stroke-linecap="round"/>'
    )]

    svgs["all-resize"] = [svg_wrap(
        f'  <path d="M 16,3 L 20.5,8.6 H 17.8 V 14.2 H 23.4 V 11.5 L 29,16 L 23.4,20.5 V 17.8 H 17.8 V 23.4 H 20.5 '
        f'L 16,29 L 11.5,23.4 H 14.2 V 17.8 H 8.6 V 20.5 L 3,16 L 8.6,11.5 V 14.2 H 14.2 V 8.6 H 11.5 Z" '
        f'fill="url(#shardCore)" stroke="{CHALK_BONE}" stroke-width="1.65" stroke-linejoin="miter"/>\n'
        f'  <circle cx="16" cy="16" r="2.3" fill="{CYAN}"/>'
    )]

    svgs["ew-resize"] = [svg_wrap(arrow_double_svg(0, CYAN))]
    svgs["ns-resize"] = [svg_wrap(arrow_double_svg(90, CYAN))]
    svgs["nwse-resize"] = [svg_wrap(arrow_double_svg(45, VIOLET))]
    svgs["nesw-resize"] = [svg_wrap(arrow_double_svg(-45, VIOLET))]
    svgs["col-resize"] = [svg_wrap(split_resize_svg(0))]
    svgs["row-resize"] = [svg_wrap(split_resize_svg(90))]

    svgs["not-allowed"] = [svg_wrap(
        f'  <circle cx="16" cy="16" r="10.2" fill="{BASALT}" stroke="{CHALK_BONE}" stroke-width="1.85"/>\n'
        f'  <circle cx="16" cy="16" r="8.2" fill="none" stroke="{CORAL}" stroke-width="2.20"/>\n'
        f'  <line x1="10.2" y1="10.2" x2="21.8" y2="21.8" stroke="{CORAL}" stroke-width="2.25" stroke-linecap="round"/>'
    )]

    svgs["help"] = [svg_wrap(badge_on_pointer(
        f'  <circle cx="22.5" cy="23.5" r="6.4" fill="{DUST_SLATE}" stroke="{CYAN}" stroke-width="1.55"/>\n'
        f'  <text x="22.5" y="27.2" text-anchor="middle" font-family="sans-serif" font-weight="bold" font-size="11" fill="{CHALK_BONE}">?</text>'
    ))]

    svgs["context-menu"] = [svg_wrap(badge_on_pointer(
        f'  <rect x="17" y="18.2" width="11.5" height="10.5" rx="1.6" fill="{BASALT}" stroke="{CYAN}" stroke-width="1.45"/>\n'
        f'  <line x1="19.5" y1="21.2" x2="26" y2="21.2" stroke="{CHALK_BONE}" stroke-width="1.25" stroke-linecap="round"/>\n'
        f'  <line x1="19.5" y1="23.5" x2="26" y2="23.5" stroke="{VIOLET}" stroke-width="1.25" stroke-linecap="round"/>\n'
        f'  <line x1="19.5" y1="25.8" x2="24.5" y2="25.8" stroke="{CORAL}" stroke-width="1.25" stroke-linecap="round"/>'
    ))]

    svgs["copy"] = [svg_wrap(badge_on_pointer(
        f'  <circle cx="22.5" cy="23.5" r="6.2" fill="{BASALT}" stroke="{EMERALD}" stroke-width="1.65"/>\n'
        f'  <path d="M 22.5,20.2 V 26.8 M 19.2,23.5 H 25.8" stroke="{CHALK_BONE}" stroke-width="1.75" stroke-linecap="round"/>'
    ))]

    svgs["alias"] = [svg_wrap(badge_on_pointer(
        f'  <circle cx="22.5" cy="23.5" r="6.2" fill="{DUST_SLATE}" stroke="{VIOLET}" stroke-width="1.60"/>\n'
        f'  <path d="M 19.8,25.8 C 20,22.8 21.8,21.4 25.0,21.4 M 23.0,19.6 L 25.4,21.4 L 23.0,23.2" '
        f'fill="none" stroke="{CHALK_BONE}" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round"/>'
    ))]

    for zname, plus in [("zoom-in", True), ("zoom-out", False)]:
        vert = f'<line x1="13.5" y1="10.4" x2="13.5" y2="16.6" stroke="{CYAN}" stroke-width="1.75" stroke-linecap="round"/>' if plus else ""
        svgs[zname] = [svg_wrap(
            f'  <line x1="19.5" y1="19.5" x2="27.2" y2="27.2" stroke="{CHALK_BONE}" stroke-width="3.8" stroke-linecap="round"/>\n'
            f'  <line x1="19.5" y1="19.5" x2="27.2" y2="27.2" stroke="{DUST_SLATE}" stroke-width="1.9" stroke-linecap="round"/>\n'
            f'  <circle cx="13.5" cy="13.5" r="8.2" fill="{BASALT}" stroke="{CHALK_BONE}" stroke-width="1.85"/>\n'
            f'  <circle cx="13.5" cy="13.5" r="6.6" fill="none" stroke="{VIOLET}" stroke-width="1.05"/>\n'
            f'  <line x1="10.4" y1="13.5" x2="16.6" y2="13.5" stroke="{CYAN}" stroke-width="1.75" stroke-linecap="round"/>\n'
            f'  {vert}'
        )]

    svgs["wait"] = [svg_wrap(spectral_prism_spinner_svg(16.0, 16.0, 10.6, i)) for i in range(8)]
    svgs["progress"] = [
        svg_wrap(badge_on_pointer(spectral_prism_spinner_svg(22.2, 23.2, 6.2, i)))
        for i in range(8)
    ]

    return svgs


def render_svg_to_rgba(svg_text: str, size: int, tmp_dir: Path) -> Image.Image:
    svg_path = tmp_dir / "icon.svg"
    png_path = tmp_dir / f"icon_{size}.png"
    svg_path.write_text(svg_text, encoding="utf-8")
    subprocess.run(
        ["rsvg-convert", "-w", str(size), "-h", str(size), str(svg_path), "-o", str(png_path)],
        check=True,
    )
    with Image.open(png_path) as im:
        return im.convert("RGBA")


def write_xcursor(out_path: Path, frames: list[tuple[int, int, int, int, Image.Image]]) -> None:
    ntoc = len(frames)
    toc_entries = bytearray()
    chunks = bytearray()
    cursor_pos = 16 + ntoc * 12

    for size, hx, hy, delay, img in frames:
        w, h = img.size
        rgba = img.tobytes("raw", "RGBA")
        pixels = bytearray(w * h * 4)
        for i in range(0, len(rgba), 4):
            r, g, b, a = rgba[i], rgba[i + 1], rgba[i + 2], rgba[i + 3]
            pr = (r * a + 127) // 255
            pg = (g * a + 127) // 255
            pb = (b * a + 127) // 255
            pixels[i] = pb
            pixels[i + 1] = pg
            pixels[i + 2] = pr
            pixels[i + 3] = a

        toc_entries += struct.pack("<III", 0xFFFD0002, size, cursor_pos)
        chunks += struct.pack("<9I", 36, 0xFFFD0002, size, 1, w, h, hx, hy, delay)
        chunks += pixels
        cursor_pos += 36 + len(pixels)

    header = struct.pack("<4sIII", b"Xcur", 16, 0x10000, ntoc)
    out_path.write_bytes(header + toc_entries + chunks)


def write_hlc(
    out_path: Path,
    name: str,
    svg_frames: list[str],
    hx_norm: float,
    hy_norm: float,
    overrides: list[str],
) -> None:
    meta_lines = [
        "resize_algorithm = none",
        f"hotspot_x = {hx_norm:.4f}",
        f"hotspot_y = {hy_norm:.4f}",
    ]
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        if len(svg_frames) == 1:
            fname = f"{name}.svg"
            meta_lines.append(f"define_size = 0, {fname}")
            zf.writestr(fname, svg_frames[0])
        else:
            for idx, frame in enumerate(svg_frames):
                fname = f"{name}_{idx:02d}.svg"
                meta_lines.append(f"define_size = 0, {fname}, {FRAME_DELAY_MS}")
                zf.writestr(fname, frame)
        for ov in overrides:
            meta_lines.append(f"define_override = {ov}")
        zf.writestr("meta.hl", "\n".join(meta_lines) + "\n")


def resolve_font(pattern: str) -> str:
    return subprocess.check_output(["fc-match", "-f", "%{file}", pattern], text=True).strip()


def render_cursor_preview_sheet(svg_map: dict[str, list[str]], out_path: Path, tmp_dir: Path) -> None:
    W, H = 1600, 820
    bg = (7, 8, 10)
    basalt = (13, 15, 18)
    slate = (22, 26, 32)
    hairline = (38, 44, 54)
    cyan = (44, 230, 255)
    violet = (192, 107, 255)
    coral = (255, 87, 87)
    emerald = (52, 232, 158)
    amber = (255, 176, 32)
    bone = (242, 244, 248)
    pebble = (139, 148, 163)

    img = Image.new("RGBA", (W, H), (*bg, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([16, 16, W - 16, H - 16], outline=(*hairline, 255), width=1)

    f_sans_path = resolve_font("Montserrat:style=Bold")
    f_bold_path = resolve_font("JetBrainsMono Nerd Font:style=Bold")
    f_reg_path = resolve_font("JetBrainsMono Nerd Font:style=Regular")
    f_title = ImageFont.truetype(f_sans_path, 36)
    f_sub = ImageFont.truetype(f_reg_path, 13)
    f_badge = ImageFont.truetype(f_bold_path, 13)
    f_name = ImageFont.truetype(f_bold_path, 13)
    f_desc = ImageFont.truetype(f_reg_path, 11)
    f_sec = ImageFont.truetype(f_bold_path, 14)

    draw.rectangle([48, 36, 54, 98], fill=(*cyan, 255))
    draw.text((68, 32), "REFRACTED SHARD", font=f_title, fill=(*bone, 255))
    draw.text((68, 84), "ERODED DREAMSCAPES  //  OBSIDIAN SHARD POINTER  •  8-FRAME SPECTRAL PRISM SPINNER", font=f_sub, fill=(*pebble, 240))

    bx0, by0, bx1, by1 = 960, 44, 1552, 84
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=8, fill=(*slate, 255), outline=(*cyan, 230), width=1)
    draw.text((bx0 + 22, by0 + 12), "XCURSOR 24/32/48px  •  HYPRCURSOR .HLC  •  94 ENTRIES", font=f_badge, fill=(*bone, 255))

    draw.rectangle([48, 114, 520, 117], fill=(*cyan, 255))
    draw.rectangle([530, 114, 1060, 117], fill=(*violet, 255))
    draw.rectangle([1070, 114, W - 48, 117], fill=(*coral, 240))

    grid_items = [
        ("default", "Obsidian Shard"),
        ("pointer", "Cyan Hand"),
        ("text", "Void I-Beam"),
        ("crosshair", "Prism Reticle"),
        ("grab", "Open Grip"),
        ("grabbing", "Closed Grip"),
        ("all-resize", "4-Way Move"),
        ("not-allowed", "Coral Seal"),
        ("ew-resize", "Resize H"),
        ("ns-resize", "Resize V"),
        ("nwse-resize", "Resize NW-SE"),
        ("nesw-resize", "Resize NE-SW"),
        ("col-resize", "Split Col"),
        ("row-resize", "Split Row"),
        ("help", "Prism Query"),
        ("progress", "Shard + Prism"),
    ]

    cols = 8
    margin_x = 48
    gap_x = 14
    card_w = (W - 2 * margin_x - (cols - 1) * gap_x) // cols
    card_h = 178
    row_ys = [136, 330]
    row_accents = [cyan, violet, coral, emerald, amber]

    for idx, (cname, cdesc) in enumerate(grid_items):
        r = idx // cols
        c = idx % cols
        x0 = margin_x + c * (card_w + gap_x)
        y0 = row_ys[r]
        x1 = x0 + card_w
        y1 = y0 + card_h

        draw.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=(*basalt, 255), outline=(*hairline, 255), width=1)
        top_accent = row_accents[(r * 3 + c) % len(row_accents)]
        draw.rectangle([x0 + 12, y0, x1 - 12, y0 + 2], fill=(*top_accent, 235))

        sx0, sy0, sx1, sy1 = x0 + 12, y0 + 12, x1 - 12, y0 + 122
        draw.rounded_rectangle([sx0, sy0, sx1, sy1], radius=6, fill=(*slate, 255), outline=(*hairline, 255), width=1)

        icon = render_svg_to_rgba(svg_map[cname][0], 84, tmp_dir)
        img.alpha_composite(icon, ((sx0 + sx1) // 2 - 42, (sy0 + sy1) // 2 - 42))

        tw1 = draw.textlength(cname, font=f_name)
        tw2 = draw.textlength(cdesc, font=f_desc)
        draw.text(((x0 + x1) / 2 - tw1 / 2, y0 + 132), cname, font=f_name, fill=(*bone, 255))
        draw.text(((x0 + x1) / 2 - tw2 / 2, y0 + 153), cdesc, font=f_desc, fill=(*pebble, 255))

    draw.text(
        (48, 532),
        "WAIT SPINNER  //  8-FRAME SPINNING SPECTRAL PRISM (#2CE6FF • #34E89E • #FFB020 • #FF5757 • #C06BFF  |  85ms)",
        font=f_sec,
        fill=(*cyan, 255),
    )

    box_x0, box_y0, box_x1, box_y1 = 48, 562, W - 48, 760
    draw.rounded_rectangle([box_x0, box_y0, box_x1, box_y1], radius=8, fill=(*basalt, 255), outline=(*hairline, 255), width=1)

    f_pad_x = 18
    f_gap = 14
    fw = (box_x1 - box_x0 - 2 * f_pad_x - 7 * f_gap) // 8
    cycle_cols = [cyan, emerald, amber, coral, violet]
    for i in range(8):
        fx0 = box_x0 + f_pad_x + i * (fw + f_gap)
        fy0 = box_y0 + 16
        fx1 = fx0 + fw
        fy1 = fy0 + 116
        draw.rounded_rectangle([fx0, fy0, fx1, fy1], radius=6, fill=(*slate, 255), outline=(*hairline, 255), width=1)

        frame_img = render_svg_to_rgba(svg_map["wait"][i], 84, tmp_dir)
        img.alpha_composite(frame_img, ((fx0 + fx1) // 2 - 42, (fy0 + fy1) // 2 - 42))

        lbl = f"FRAME {i + 1:02d}"
        deg = f"{i * 45}°"
        draw.text(((fx0 + fx1) / 2 - draw.textlength(lbl, font=f_name) / 2, fy1 + 12), lbl, font=f_name, fill=(*bone, 255))
        draw.text(((fx0 + fx1) / 2 - draw.textlength(deg, font=f_desc) / 2, fy1 + 33), deg, font=f_desc, fill=(*cycle_cols[i % len(cycle_cols)], 255))

    draw.text(
        (48, 778),
        "PALETTE: BASALT #0D0F12  •  CYAN #2CE6FF  •  EMERALD #34E89E  •  AMBER #FFB020  •  CORAL #FF5757  •  VIOLET #C06BFF",
        font=f_desc,
        fill=(*pebble, 230),
    )
    colophon = "ERODED DREAMSCAPES // REFRACTED ASH EDITION"
    draw.text((W - 48 - draw.textlength(colophon, font=f_desc), 778), colophon, font=f_desc, fill=(*amber, 240))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_path, format="WEBP", quality=88, method=6)


def enforce_permissions(base_dir: Path) -> None:
    os.chmod(base_dir, 0o755)
    for root, dirs, files in os.walk(base_dir):
        os.chmod(root, 0o755)
        for d in dirs:
            os.chmod(Path(root) / d, 0o755)
        for f in files:
            p = Path(root) / f
            if not p.is_symlink():
                os.chmod(p, 0o644)


def verify_cursor_pack(base_dir: Path) -> None:
    for mf in ("index.theme", "manifest.hl"):
        p = base_dir / mf
        assert p.is_file() and p.stat().st_size > 20, f"Invalid or empty manifest: {p}"

    xcur_dir = base_dir / "cursors"
    hcur_dir = base_dir / "hyprcursors"

    essential = [
        "default", "left_ptr", "pointer", "text", "wait", "progress",
        "arrow", "crosshair", "help", "move", "not-allowed", "grab",
        "grabbing", "hand1", "hand2", "col-resize", "row-resize",
    ]
    for name in essential:
        p = xcur_dir / name
        assert p.exists(), f"Missing essential XCursor entry: {p}"
        resolved = p.resolve()
        assert resolved.is_file() and resolved.stat().st_size > 64, f"Empty/broken cursor target: {p}"
        assert resolved.read_bytes()[:4] == b"Xcur", f"Invalid XCursor header: {resolved}"

    hlcs = list(hcur_dir.glob("*.hlc"))
    assert len(hlcs) == 24, f"Expected 24 .hlc archives, found {len(hlcs)}"
    for hlc in hlcs:
        assert hlc.stat().st_size > 64, f"Empty .hlc archive: {hlc}"
        with zipfile.ZipFile(hlc, "r") as zf:
            names = zf.namelist()
            assert "meta.hl" in names, f"Missing meta.hl in {hlc}"
            svgs = [n for n in names if n.endswith(".svg")]
            assert len(svgs) >= 1, f"Missing SVG payload in {hlc}"


def main() -> int:
    script_dir = Path(__file__).resolve().parent
    base_dir = script_dir / THEME_NAME
    xcur_dir = base_dir / "cursors"
    hcur_dir = base_dir / "hyprcursors"
    xcur_dir.mkdir(parents=True, exist_ok=True)
    hcur_dir.mkdir(parents=True, exist_ok=True)

    (base_dir / "index.theme").write_text(
        f"[Icon Theme]\nName={THEME_NAME}\nComment={THEME_COMMENT}\nInherits=Adwaita\n",
        encoding="utf-8",
    )
    (base_dir / "manifest.hl").write_text(
        f"name = {THEME_NAME}\n"
        f"description = {THEME_COMMENT}\n"
        "version = 1.0\n"
        "cursors_directory = hyprcursors\n",
        encoding="utf-8",
    )

    svg_map = build_svg_map()
    alias_count = 0

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for name, frames in svg_map.items():
            hx32, hy32 = HOTSPOTS[name]
            hx_norm = hx32 / 32.0
            hy_norm = hy32 / 32.0
            overrides = OVERRIDES.get(name, [])

            xcursor_frames: list[tuple[int, int, int, int, Image.Image]] = []
            for size in SIZES:
                hx = int(round(hx_norm * size))
                hy = int(round(hy_norm * size))
                delay = FRAME_DELAY_MS if len(frames) > 1 else 50
                for frame_svg in frames:
                    img = render_svg_to_rgba(frame_svg, size, tmp_path)
                    xcursor_frames.append((size, hx, hy, delay, img))
            write_xcursor(xcur_dir / name, xcursor_frames)

            for alias in overrides:
                link_path = xcur_dir / alias
                if link_path.exists() or link_path.is_symlink():
                    link_path.unlink()
                os.symlink(name, link_path)
                alias_count += 1

            write_hlc(hcur_dir / f"{name}.hlc", name, frames, hx_norm, hy_norm, overrides)

        preview_out = script_dir.parent / "assets" / "cursor-preview.webp"
        render_cursor_preview_sheet(svg_map, preview_out, tmp_path)
        print(f"Rendered cursor preview sheet -> {preview_out} ({preview_out.stat().st_size // 1024} KiB)")

    enforce_permissions(base_dir)
    verify_cursor_pack(base_dir)
    print(f"Verified {len(svg_map)} XCursor binaries (24/32/48px, {alias_count} symlinks) + {len(svg_map)} SVG Hyprcursors in {base_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
