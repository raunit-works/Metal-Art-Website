"""
Phase 3 watermark sample generator (deterministic, owner-approved spec).

Spec:
- Brand text: Aakriti Atelier
- Copyright symbol: ?
- Opacity: 27%
- Rotation: -31 degrees in CSS visual convention (rises bottom-left -> top-right)
- Relative scale: 55% of displayed image width (unrotated design width, before rotation)
- Colour: White (#FFFFFF)
- Position: Centered
- Background: Transparent

Pillow rotation uses the opposite visual convention to CSS for the same numeric sign.
CSS_ANGLE = -31  (visual, owner spec)
PILLOW_ANGLE = -CSS_ANGLE  => +31 passed to PIL.Image.rotate() yields the same visual.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "phase2-watermark-samples"
OUT.mkdir(exist_ok=True)

SAMPLES = [
    ("landscape-artwork", "public/images/arts/wall-arts/001.jpeg"),
    ("portrait-artwork", "public/images/arts/portraits/dddDSCF3498.JPG"),
    ("pencil-sketch", "public/images/arts/miscellaneous/00030.jpg"),
    ("bright-background-artwork", "public/images/arts/student-works/0011.jpg"),
    ("dark-background-artwork", "public/images/arts/old-master-copy/landscapes_by_mnorma_d3gpwbi.jpg"),
    ("metal-project-photograph", "public/images/steel/projects/kempegowda-airport/feature-wall.jpg"),
    ("bangalore-t2-airport", "public/images/steel/projects/bangalore-t2-airport/IMG-20260708-WA0074.jpg"),
]

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from watermark_config import TEXT, OPACITY, CSS_ANGLE, PILLOW_ANGLE, SCALE, COLOR, APPROVED_FONT_PATH, selected_font_path, font_sha256

FONT_CANDIDATES = [APPROVED_FONT_PATH]


def selected_font_path() -> str | None:
    p = Path(APPROVED_FONT_PATH)
    return str(p) if p.exists() else None


def load_font(size: int):
    p = selected_font_path()
    if not p:
        raise RuntimeError(f"Approved font not found: {APPROVED_FONT_PATH}. Refusing silent substitution.")
    return ImageFont.truetype(p, size=size)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_watermark(width: int, height: int) -> tuple[Image.Image, dict]:
    """Return (watermark RGBA layer, metrics)."""
    target_w = width * SCALE
    font_size = max(24, int(target_w / 8.5))
    font = load_font(font_size)
    dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    draw = ImageDraw.Draw(dummy)
    bbox = draw.textbbox((0, 0), TEXT, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    if text_w > 0:
        font_size = max(18, int(font_size * (target_w / text_w)))
        font = load_font(font_size)
        bbox = draw.textbbox((0, 0), TEXT, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]

    pad = int(font_size * 0.35)
    layer = Image.new("RGBA", (text_w + pad * 2, text_h + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # Clean white text only (no shadow/border) for professional look.
    d.text((pad - bbox[0], pad - bbox[1]), TEXT, font=font, fill=COLOR)

    # PILLOW_ANGLE is +31 to visually match CSS -31 (rises bottom-left to top-right).
    rotated = layer.rotate(PILLOW_ANGLE, expand=True, resample=Image.Resampling.BICUBIC)

    # Contain within 92% of image box for narrow/portrait images (no clipping).
    max_w, max_h = width * 0.92, height * 0.92
    rw, rh = rotated.size
    contain = min(1.0, max_w / rw, max_h / rh)
    if contain < 1.0:
        rotated = rotated.resize((max(1, int(rw * contain)), max(1, int(rh * contain))), Image.Resampling.LANCZOS)
        rw, rh = rotated.size

    metrics = {
        "image_w": width,
        "image_h": height,
        "target_unrotated_w_px": round(target_w, 2),
        "actual_unrotated_text_w_px": text_w,
        "actual_unrotated_text_h_px": text_h,
        "actual_scale_of_image_width": round(text_w / width, 6),
        "css_angle_deg": CSS_ANGLE,
        "pillow_angle_deg": PILLOW_ANGLE,
        "opacity": OPACITY,
        "color": "#FFFFFF",
        "position": "centered",
        "background": "transparent",
        "rotated_w_px": rw,
        "rotated_h_px": rh,
        "contain_scale": round(contain, 6),
        "font_path": selected_font_path(),
        "font_size_px": font_size,
    }
    return rotated, metrics


def compose(src: Path, out_webp: Path, out_png: Path) -> dict:
    with Image.open(src) as im0:
        # Preserve EXIF orientation; do not upscale.
        im = ImageOps.exif_transpose(im0)
        im.load()
        has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
        base = im.convert("RGBA") if has_alpha else im.convert("RGBA")
        # keep original mode info for report
        original_mode = im0.mode
        oriented_size = im.size

    wm, metrics = make_watermark(base.size[0], base.size[1])
    x = (base.size[0] - wm.size[0]) // 2
    y = (base.size[1] - wm.size[1]) // 2
    composed = Image.new("RGBA", base.size, (0, 0, 0, 0))
    composed.paste(base, (0, 0))
    composed.alpha_composite(wm, (x, y))

    # Save WebP (preserve alpha when source had alpha).
    if has_alpha:
        composed.save(out_webp, "WEBP", quality=90, method=6, lossless=False)
    else:
        composed.convert("RGB").save(out_webp, "WEBP", quality=90, method=6)

    # PNG always preserves alpha for inspection.
    composed.save(out_png, "PNG", optimize=True)

    return {
        "source": str(src.relative_to(ROOT)).replace("\\", "/"),
        "source_mode": original_mode,
        "source_has_alpha": bool(has_alpha),
        "oriented_size": {"w": oriented_size[0], "h": oriented_size[1]},
        "output_webp": str(out_webp.relative_to(ROOT)).replace("\\", "/"),
        "output_png": str(out_png.relative_to(ROOT)).replace("\\", "/"),
        "output_webp_bytes": out_webp.stat().st_size,
        "output_png_bytes": out_png.stat().st_size,
        **metrics,
    }


def main() -> int:
    manifest = {
        "spec": {
            "text": TEXT,
            "opacity": OPACITY,
            "css_angle_deg": CSS_ANGLE,
            "pillow_angle_deg": PILLOW_ANGLE,
            "scale_of_image_width_before_rotation": SCALE,
            "color": "#FFFFFF",
            "position": "centered",
            "background": "transparent",
            "font_path": selected_font_path(),
        },
        "samples": [],
    }

    for name, rel in SAMPLES:
        src = ROOT / rel
        if not src.exists():
            raise FileNotFoundError(f"Missing sample source: {src}")
        before_hash = sha256(src)
        before_size = src.stat().st_size
        out_webp = OUT / f"{name}.webp"
        out_png = OUT / f"{name}.png"
        record = compose(src, out_webp, out_png)
        after_hash = sha256(src)
        record["name"] = name
        record["source_bytes"] = before_size
        record["source_sha256_before"] = before_hash
        record["source_sha256_after"] = after_hash
        record["source_unchanged"] = before_hash == after_hash
        manifest["samples"].append(record)
        print(f"OK {name} -> {out_webp.name} (source unchanged={record['source_unchanged']})")

    # Transparent reference (visual check only).
    ref_w, ref_h = 1600, 1000
    wm, _ = make_watermark(ref_w, ref_h)
    canvas = Image.new("RGBA", (ref_w, ref_h), (0, 0, 0, 0))
    canvas.alpha_composite(wm, ((ref_w - wm.size[0]) // 2, (ref_h - wm.size[1]) // 2))
    ref_path = OUT / "watermark-reference-transparent.png"
    canvas.save(ref_path, "PNG", optimize=True)
    print(f"OK reference -> {ref_path.name}")

    manifest_path = OUT / "sample-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"OK manifest -> {manifest_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
