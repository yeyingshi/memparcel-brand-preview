#!/usr/bin/env python3
"""Vectorize the aligned templates into SVG via potrace.

Outputs two SVGs per silhouette:
- *_silhouette.svg : only the silhouette path (no container), black on transparent.
                     Use this when you want to drop the mark into any background.
- *_template.svg   : full template (container + silhouette) for visual reference.
"""
from __future__ import annotations
import subprocess
from pathlib import Path
from PIL import Image
import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "_base"
SVG_DIR = ROOT / "_base_svg"
SVG_DIR.mkdir(exist_ok=True)

POTRACE_OPTS = [
    "-s",              # SVG output
    "-t", "2",         # turdsize: ignore noise
    "-a", "1.0",       # alphamax: corner smoothing
    "-O", "0.2",       # optimization tolerance
]

def png_to_pbm_silhouette_only(png_path: Path, pbm_path: Path) -> None:
    """Extract just the silhouette (largest closed white region) and write a PBM
    where the silhouette is black (potrace traces black-on-white)."""
    arr = np.array(Image.open(png_path).convert("L"))
    white = arr > 240
    closed = ndimage.binary_closing(white, iterations=12)
    filled = ndimage.binary_fill_holes(closed)
    labeled, n = ndimage.label(filled)
    if n == 0: return
    sizes = ndimage.sum(filled, labeled, range(n + 1))
    sizes[0] = 0
    largest = int(sizes.argmax())
    mask = labeled == largest

    # Detail lines inside silhouette: black pixels (e.g. B's curl lines) carve
    # detail into the mark. Re-add them as holes in the silhouette by keeping
    # them white in the PBM (white = background for potrace).
    detail_inside = mask & (arr < 100)

    # PBM: 0 = black (silhouette body), 1 = white (background and inner detail)
    bilevel = np.ones_like(arr, dtype=np.uint8) * 255
    bilevel[mask] = 0
    bilevel[detail_inside] = 255

    Image.fromarray(bilevel, "L").convert("1").save(pbm_path)

def png_to_pbm_full(png_path: Path, pbm_path: Path) -> None:
    """Bilevel of full image including container — useful for the reference SVG."""
    arr = np.array(Image.open(png_path).convert("L"))
    # White silhouette stays white; everything else becomes black
    bilevel = (arr > 128).astype(np.uint8) * 255
    Image.fromarray(bilevel, "L").convert("1").save(pbm_path)

def trace(pbm: Path, svg: Path) -> None:
    subprocess.run(["potrace", str(pbm), *POTRACE_OPTS, "-o", str(svg)], check=True)

for name in ["A_template.png", "B_template.png", "C_template.png"]:
    png = BASE / name
    stem = png.stem.replace("_template", "")
    print(f"\nvectorizing {name} ...")

    pbm_sil = SVG_DIR / f"{stem}_silhouette.pbm"
    svg_sil = SVG_DIR / f"{stem}_silhouette.svg"
    png_to_pbm_silhouette_only(png, pbm_sil)
    trace(pbm_sil, svg_sil)
    pbm_sil.unlink()
    print(f"  → {svg_sil.name}")

    pbm_full = SVG_DIR / f"{stem}_template.pbm"
    svg_full = SVG_DIR / f"{stem}_template.svg"
    png_to_pbm_full(png, pbm_full)
    trace(pbm_full, svg_full)
    pbm_full.unlink()
    print(f"  → {svg_full.name}")

print("\ndone")
