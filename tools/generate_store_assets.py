"""Génération des visuels PNG 24 bits sans alpha pour les boutiques."""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path
from typing import Dict, Tuple

ROOT_DIR: Path = Path(__file__).resolve().parent.parent
ASSETS_DIR: Path = ROOT_DIR / "dist" / "store_assets"
RGB = Tuple[int, int, int]


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    """Construit un bloc PNG binaire préfixé de sa taille et suivi du CRC32."""
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def encode_png24(width: int, height: int, pixels: bytearray) -> bytes:
    """Encode un tampon RGB brut en image PNG 24 bits sans canal alpha."""
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        start = y * stride
        raw.extend(pixels[start : start + stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    compressed = zlib.compress(bytes(raw), 9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", compressed)
        + _png_chunk(b"IEND", b"")
    )


def fill_rect(
    buf: bytearray,
    w: int,
    h: int,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    col: RGB,
) -> None:
    """Remplit un rectangle plein de couleur unie dans le tampon RGB."""
    cx0, cy0 = max(0, x0), max(0, y0)
    cx1, cy1 = min(w, x1), min(h, y1)
    rgb = bytes(col)
    for y in range(cy0, cy1):
        row = y * w * 3
        for x in range(cx0, cx1):
            idx = row + x * 3
            buf[idx : idx + 3] = rgb
def draw_rounded_box(
    buf: bytearray,
    w: int,
    h: int,
    box: Tuple[int, int, int, int],
    radius: int,
    fill: RGB,
    border: RGB,
    bw: int = 3,
) -> None:
    """Dessine un rectangle à coins arrondis avec bordure et remplissage."""
    x0, y0, x1, y1 = box
    for y in range(max(0, y0), min(h, y1)):
        for x in range(max(0, x0), min(w, x1)):
            dx = max(x0 + radius - x, 0, x - (x1 - 1 - radius))
            dy = max(y0 + radius - y, 0, y - (y1 - 1 - radius))
            dist = math.hypot(dx, dy)
            if dist <= radius:
                col = border if dist >= radius - bw else fill
                idx = (y * w + x) * 3
                buf[idx : idx + 3] = bytes(col)


def draw_circle(
    buf: bytearray,
    w: int,
    h: int,
    cx: float,
    cy: float,
    r: float,
    col: RGB,
) -> None:
    """Dessine un disque plein centré en (cx, cy) de rayon r."""
    x0, y0 = max(0, int(cx - r - 1)), max(0, int(cy - r - 1))
    x1, y1 = min(w, int(cx + r + 2)), min(h, int(cy + r + 2))
    rgb = bytes(col)
    for y in range(y0, y1):
        for x in range(x0, x1):
            if math.hypot(x - cx, y - cy) <= r:
                idx = (y * w + x) * 3
                buf[idx : idx + 3] = rgb


def draw_carebreak_emblem(
    buf: bytearray, w: int, h: int, cx: float, cy: float, size: float
) -> None:
    """Dessine l'emblème circulaire CareBreak centré sur (cx, cy)."""
    draw_circle(buf, w, h, cx, cy, size * 0.46, (30, 27, 75))
    draw_circle(buf, w, h, cx, cy, size * 0.42, (15, 23, 42))
    draw_circle(buf, w, h, cx, cy, size * 0.34, (45, 212, 191))
    draw_circle(buf, w, h, cx, cy, size * 0.16, (15, 23, 42))
    draw_circle(
        buf, w, h, cx + size * 0.06, cy - size * 0.06, size * 0.05, (248, 250, 252)
    )
    draw_circle(
        buf, w, h, cx + size * 0.28, cy - size * 0.26, size * 0.09, (251, 146, 60)
    )
def generate_edge_logo_300(out_path: Path) -> None:
    """Génère le logo store 300x300 px requis par Microsoft Edge Add-ons."""
    w = h = 300
    buf = bytearray(w * h * 3)
    box = (12, 12, 288, 288)
    draw_rounded_box(buf, w, h, box, 56, (15, 23, 42), (56, 189, 248), bw=6)
    draw_carebreak_emblem(buf, w, h, 150.0, 150.0, 210.0)
    out_path.write_bytes(encode_png24(w, h, buf))


def generate_small_tile_440x280(out_path: Path) -> None:
    """Génère la petite vignette promotionnelle 440x280 px pour les stores."""
    w, h = 440, 280
    buf = bytearray(w * h * 3)
    fill_rect(buf, w, h, 0, 0, w, h, (15, 23, 42))
    outer = (16, 16, 424, 264)
    draw_rounded_box(buf, w, h, outer, 24, (30, 41, 59), (45, 212, 191), bw=3)
    draw_carebreak_emblem(buf, w, h, 140.0, 140.0, 170.0)
    c1 = (250, 74, 396, 126)
    draw_rounded_box(buf, w, h, c1, 12, (4, 47, 46), (45, 212, 191), bw=2)
    c2 = (250, 152, 396, 204)
    draw_rounded_box(buf, w, h, c2, 12, (67, 20, 7), (251, 146, 60), bw=2)
    out_path.write_bytes(encode_png24(w, h, buf))


def generate_promo_1280x800(out_path: Path) -> None:
    """Génère l'aperçu promotionnel 1280x800 px pour Chrome, Edge et Firefox."""
    w, h = 1280, 800
    buf = bytearray(w * h * 3)
    fill_rect(buf, w, h, 0, 0, w, h, (15, 23, 42))
    bar = (40, 36, 1240, 96)
    draw_rounded_box(buf, w, h, bar, 14, (30, 41, 59), (51, 65, 85), bw=2)
    draw_circle(buf, w, h, 76, 66, 9, (239, 68, 68))
    draw_circle(buf, w, h, 104, 66, 9, (245, 158, 11))
    draw_circle(buf, w, h, 132, 66, 9, (34, 197, 94))

    cards = [
        ((700, 130, 1220, 270), (4, 47, 46), (45, 212, 191), (20, 184, 166)),
        ((700, 290, 1220, 430), (6, 78, 59), (52, 211, 153), (16, 185, 129)),
        ((700, 450, 1220, 590), (12, 74, 110), (56, 189, 248), (2, 132, 199)),
    ]
    for box, bg, bd, btn in cards:
        draw_rounded_box(buf, w, h, box, 18, bg, bd, bw=3)
        draw_circle(buf, w, h, box[0] + 46, box[1] + 54, 24, bd)
        t_box = (box[0] + 90, box[1] + 34, box[2] - 32, box[1] + 52)
        draw_rounded_box(buf, w, h, t_box, 6, (241, 245, 249), (241, 245, 249), bw=0)
        b_box = (box[2] - 180, box[3] - 46, box[2] - 24, box[3] - 14)
        draw_rounded_box(buf, w, h, b_box, 8, btn, btn, bw=0)

    pill = (64, 690, 420, 756)
    draw_rounded_box(buf, w, h, pill, 33, (67, 20, 7), (251, 146, 60), bw=3)
    draw_circle(buf, w, h, 102, 723, 18, (251, 146, 60))
    ok_btn = (290, 704, 404, 742)
    draw_rounded_box(buf, w, h, ok_btn, 19, (22, 163, 74), (22, 163, 74), bw=0)
    draw_carebreak_emblem(buf, w, h, 340.0, 360.0, 320.0)
    out_path.write_bytes(encode_png24(w, h, buf))


def generate_all(out_dir: Path = ASSETS_DIR) -> Dict[str, Path]:
    """Génère l'ensemble des visuels promotionnels dans out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    edge_logo = out_dir / "edge-logo-300x300.png"
    small_tile = out_dir / "small-tile-440x280.png"
    promo_shot = out_dir / "store-screenshot-1280x800.png"
    generate_edge_logo_300(edge_logo)
    generate_small_tile_440x280(small_tile)
    generate_promo_1280x800(promo_shot)
    return {"edge_logo": edge_logo, "small_tile": small_tile, "screenshot": promo_shot}


if __name__ == "__main__":
    for label, path in generate_all().items():
        print(f"[{label}] PNG 24 bits généré : {path}")
