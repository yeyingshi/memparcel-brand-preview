#!/usr/bin/env python3
"""
Align B and C to A: share A's BODY exactly, only swap the HEAD.
This guarantees the body silhouette is 100% identical across templates.

Also produce true RGBA PNGs where the rounded-square container's exterior
(rounded corners) is alpha=0 — no white background.
"""
from __future__ import annotations
from pathlib import Path
from PIL import Image
import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parent
BV = ROOT.parent
OUT = ROOT / "_base"
OUT.mkdir(parents=True, exist_ok=True)

A_path = BV / "round_10" / "_base" / "A_round7v6_keyhole.png"
B_path = BV / "round_5" / "v8_appicon_silver_accent.png"
C_path = BV / "round_10" / "_base" / "C_round9v1_brainfull.png"

CANVAS = 1024

def full_silhouette_mask(img: Image.Image) -> np.ndarray:
    arr = np.array(img.convert("L"))
    white = arr > 240
    closed = ndimage.binary_closing(white, iterations=12)
    filled = ndimage.binary_fill_holes(closed)
    labeled, n = ndimage.label(filled)
    if n == 0: return filled
    sizes = ndimage.sum(filled, labeled, range(n + 1))
    sizes[0] = 0
    largest = int(sizes.argmax())
    return labeled == largest

def find_neck(mask: np.ndarray):
    ys, xs = np.where(mask)
    y_min, y_max = int(ys.min()), int(ys.max())
    h = y_max - y_min
    top = y_min + int(h * 0.30)
    bot = y_min + int(h * 0.70)
    best_y, best_w = -1, 10**9
    for y in range(top, bot + 1):
        row = mask[y]
        if not row.any(): continue
        xs_row = np.where(row)[0]
        w = int(xs_row.max() - xs_row.min() + 1)
        if w < best_w:
            best_w = w
            best_y = y
    return best_y, best_w

def bbox_of(mask: np.ndarray):
    ys, xs = np.where(mask)
    return int(xs.min()), int(ys.min()), int(xs.max() + 1), int(ys.max() + 1)

def container_exterior_mask(A_img: Image.Image, silhouette_mask: np.ndarray) -> np.ndarray:
    """Find the white area OUTSIDE the rounded-square container. Strategy:
    any near-white pixel that is NOT part of the silhouette is by definition
    outside the dark container (the container itself is near-black)."""
    arr = np.array(A_img.convert("L"))
    near_white = arr > 200
    # Exclude the silhouette region (and a small dilation around it for safety)
    sil_safe = ndimage.binary_dilation(silhouette_mask, iterations=2)
    return near_white & ~sil_safe

def silhouette_rgba(src_img: Image.Image, mask: np.ndarray) -> Image.Image:
    """Silhouette region with alpha = mask. Interior preserves the original
    luminance (white body + dark detail lines)."""
    arr = np.array(src_img.convert("L"))
    h, w = arr.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., 0] = arr
    rgba[..., 1] = arr
    rgba[..., 2] = arr
    rgba[..., 3] = mask.astype(np.uint8) * 255
    return Image.fromarray(rgba, "RGBA")

# ---------- analyze A ----------
A = Image.open(A_path).convert("RGB")
A_mask = full_silhouette_mask(A)
A_bbox = bbox_of(A_mask)
A_neck_y, A_neck_w = find_neck(A_mask)
A_x0, A_y0, A_x1, A_y1 = A_bbox
A_w = A_x1 - A_x0
A_head_h = A_neck_y - A_y0
A_body_h = A_y1 - A_neck_y
print(f"A bbox={A_bbox} neck_y={A_neck_y} neck_w={A_neck_w}")
print(f"   head bbox=({A_x0},{A_y0},{A_x1},{A_neck_y}) size={A_w}×{A_head_h}")
print(f"   body bbox=({A_x0},{A_neck_y},{A_x1},{A_y1}) size={A_w}×{A_body_h}")

# Container exterior — these pixels become alpha=0 in every template
ext = container_exterior_mask(A, A_mask)
print(f"   exterior alpha=0 pixels: {int(ext.sum())} ({ext.mean()*100:.1f}%)")

# Empty container: take A, wipe the silhouette pixels back to container color,
# then make exterior fully transparent
A_rgb = np.array(A.convert("RGB"))
empty_rgb = A_rgb.copy()
wipe = ndimage.binary_dilation(A_mask, iterations=2)
empty_rgb[wipe] = [12, 12, 14]
empty_rgba = np.zeros((CANVAS, CANVAS, 4), dtype=np.uint8)
empty_rgba[..., :3] = empty_rgb
empty_rgba[..., 3] = 255
empty_rgba[ext, 3] = 0
empty = Image.fromarray(empty_rgba, "RGBA")

# A's body silhouette cropped (this becomes the shared body)
A_full_rgba = silhouette_rgba(A, A_mask)
A_body_crop = A_full_rgba.crop((A_x0, A_neck_y, A_x1, A_y1))   # 354×270

def build_template(src_img: Image.Image, label: str, out_path: Path):
    src_mask = full_silhouette_mask(src_img)
    src_bbox = bbox_of(src_mask)
    sx0, sy0, sx1, sy1 = src_bbox
    src_neck_y, src_neck_w = find_neck(src_mask)
    print(f"\n{label}: src bbox={src_bbox} neck_y={src_neck_y} neck_w={src_neck_w}")

    # Extract head only (top..neck), resize to A's head bbox
    head_rgba = silhouette_rgba(src_img, src_mask).crop((sx0, sy0, sx1, src_neck_y))
    head_resized = head_rgba.resize((A_w, A_head_h), Image.LANCZOS)

    # Composite onto empty container: paste A's body first (so head can overlap
    # the neckline cleanly), then paste new head on top
    canvas = empty.copy()
    canvas.alpha_composite(A_body_crop, (A_x0, A_neck_y))
    canvas.alpha_composite(head_resized, (A_x0, A_y0))
    canvas.save(out_path)
    print(f"   saved {out_path.name}")

# A: empty + A's own full silhouette
canvas_A = empty.copy()
canvas_A.alpha_composite(A_full_rgba, (0, 0))
canvas_A.save(OUT / "A_template.png")
print(f"\nsaved A_template.png")

B = Image.open(B_path).convert("RGB")
C = Image.open(C_path).convert("RGB")
build_template(B, "B", OUT / "B_template.png")
build_template(C, "C", OUT / "C_template.png")
