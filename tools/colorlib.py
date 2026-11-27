"""Color math shared by the matrix builder and the auditors: sRGB <-> OKLab/OKLCH, WCAG contrast.
Standard library only."""
from __future__ import annotations

import math


def hex_to_rgb(h: str):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgb_to_hex(rgb) -> str:
    return "#" + "".join(f"{max(0, min(255, round(c * 255))):02X}" for c in rgb)


def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _gam(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055


def relative_luminance(rgb) -> float:
    r, g, b = (_lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b) -> float:
    """WCAG 2.x contrast ratio of two colors (hex strings or rgb tuples 0..1)."""
    la = relative_luminance(hex_to_rgb(a) if isinstance(a, str) else a)
    lb = relative_luminance(hex_to_rgb(b) if isinstance(b, str) else b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def rgb_to_oklch(rgb):
    r, g, b = (_lin(c) for c in rgb)
    l_ = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m_ = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s_ = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_, m_, s_ = (math.copysign(abs(v) ** (1 / 3), v) for v in (l_, m_, s_))
    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    A = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    B = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    C = math.hypot(A, B)
    H = math.degrees(math.atan2(B, A)) % 360
    return L, C, H


def oklch_to_rgb(L, C, H):
    """Linear-light conversion; returns (rgb clipped to 0..1, in_gamut flag)."""
    A, B = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
    l_ = L + 0.3963377774 * A + 0.2158037573 * B
    m_ = L - 0.1055613458 * A - 0.0638541728 * B
    s_ = L - 0.0894841775 * A - 1.2914855480 * B
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    b = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    lin = (r, g, b)
    ok = all(-1e-4 <= v <= 1 + 1e-4 for v in lin)
    return tuple(_gam(max(0.0, min(1.0, v))) for v in lin), ok


def oklch_to_hex(L, C, H) -> str:
    """Gamut-map by reducing chroma until the color fits sRGB."""
    L = max(0.0, min(1.0, L))
    c = C
    for _ in range(60):
        rgb, ok = oklch_to_rgb(L, c, H)
        if ok:
            return rgb_to_hex(rgb)
        c *= 0.95
    return rgb_to_hex(oklch_to_rgb(L, 0, H)[0])


def hex_to_oklch_css(h: str) -> str:
    L, C, H = rgb_to_oklch(hex_to_rgb(h))
    if C < 0.002:
        H = 0.0
    return f"oklch({L * 100:.1f}% {C:.3f} {H:.1f})"


def adjust_for_contrast(color: str, against: str, minimum: float, direction: int) -> str:
    """Move a color's OKLCH lightness (darker: direction=-1, lighter: +1) until contrast >= minimum."""
    L, C, H = rgb_to_oklch(hex_to_rgb(color))
    out = color
    for _ in range(200):
        if contrast(out, against) >= minimum:
            return out
        L += 0.005 * direction
        if not 0 <= L <= 1:
            break
        out = oklch_to_hex(L, C, H)
    return out
