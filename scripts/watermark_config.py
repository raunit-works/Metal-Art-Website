"""Canonical watermark config (Phase 3 owner-approved)."""
from __future__ import annotations
from pathlib import Path
import hashlib

TEXT = "\u00a9 Aakriti Atelier"
OPACITY = 0.27
CSS_ANGLE = -31
PILLOW_ANGLE = -CSS_ANGLE  # +31, Pillow opposite visual convention
SCALE = 0.55  # unrotated design width relative to displayed image width
COLOR = (255, 255, 255, int(round(255 * OPACITY)))  # #FFFFFF alpha 69

# Approved font only. Do not silently substitute.
APPROVED_FONT_PATH = r"C:\Windows\Fonts\segoeui.ttf"
FONT_CANDIDATES = [APPROVED_FONT_PATH]

def selected_font_path() -> str | None:
    p = Path(APPROVED_FONT_PATH)
    return str(p) if p.exists() else None

def font_sha256() -> str | None:
    p = selected_font_path()
    if not p:
        return None
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()
