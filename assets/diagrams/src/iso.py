"""Tiny isometric SVG toolkit for the local-ai-lab architecture diagrams.

No dependencies. World axes: x runs to the lower right, y to the lower left, z up.
Every diagram is built twice, once per theme (light and dark), from the same geometry.
"""

from __future__ import annotations

import math
from html import escape

COS = math.cos(math.radians(30))
SIN = 0.5

FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', SFMono-Regular, Menlo, Consolas, monospace"


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def rgb_to_hex(c) -> str:
    return "#" + "".join(f"{max(0, min(255, round(v))):02x}" for v in c)


def mix(a: str, b: str, t: float) -> str:
    ca, cb = hex_to_rgb(a), hex_to_rgb(b)
    return rgb_to_hex([ca[i] + (cb[i] - ca[i]) * t for i in range(3)])


THEMES = {
    "light": {
        "name": "light",
        "bg_top": "#f6f8fb",
        "bg_bottom": "#e9eef5",
        "text": "#1f2328",
        "muted": "#57606a",
        "halo": "#f6f8fb",
        "line": "#8c959f",
        "shade_dark": "#1f2a37",
        "shade_light": "#ffffff",
        "shadow": "#1f2a37",
        "shadow_op": 0.16,
        "glass": "#ffffff",
        "glass_op": 0.55,
        "plane": "#dfe6ee",
        "plane_edge": "#c3ccd6",
        # layer hues
        "infra": "#64748b",
        "cluster": "#3b6fb6",
        "gpu": "#2f9e6b",
        "spark": "#7a8a1e",
        "mac": "#8a8f98",
        "inference": "#0e8f8f",
        "gateway": "#1d6fa5",
        "agentic": "#6d4fc4",
        "door": "#c2410c",
        "tower": "#b7791f",
        "net": "#b42318",
        "planned": "#8c959f",
        "chip_text": "#ffffff",
    },
    "dark": {
        "name": "dark",
        "bg_top": "#0d1117",
        "bg_bottom": "#111a26",
        "text": "#e6edf3",
        "muted": "#9aa7b4",
        "halo": "#0d1117",
        "line": "#6e7b88",
        "shade_dark": "#000000",
        "shade_light": "#ffffff",
        "shadow": "#000000",
        "shadow_op": 0.45,
        "glass": "#6aa6ff",
        "glass_op": 0.10,
        "plane": "#18222f",
        "plane_edge": "#2c3a4b",
        "infra": "#6b7c93",
        "cluster": "#3f7fd6",
        "gpu": "#2fb37a",
        "spark": "#93a32a",
        "mac": "#8d96a3",
        "inference": "#14a6a6",
        "gateway": "#2b84c6",
        "agentic": "#7f63de",
        "door": "#e2622a",
        "tower": "#d29a2e",
        "net": "#e5534b",
        "planned": "#7d8896",
        "chip_text": "#ffffff",
    },
}


class Scene:
    def __init__(self, theme: dict, width: int, height: int, s: float, ox: float, oy: float, title: str, desc: str):
        self.t = theme
        self.w, self.h = width, height
        self.s, self.ox, self.oy = s, ox, oy
        self.title, self.desc = title, desc
        self.layers: dict[str, list[str]] = {"bg": [], "base": [], "mid": [], "top": [], "labels": []}

    # projection ---------------------------------------------------------
    def P(self, x: float, y: float, z: float = 0.0) -> tuple[float, float]:
        return (self.ox + (x - y) * COS * self.s, self.oy + (x + y) * SIN * self.s - z * self.s)

    @staticmethod
    def pts(points) -> str:
        return " ".join(f"{px:.1f},{py:.1f}" for px, py in points)

    def add(self, layer: str, svg: str) -> None:
        self.layers[layer].append(svg)

    # primitives ---------------------------------------------------------
    def poly(self, layer, points, fill="none", stroke="none", sw=1.0, op=1.0, dash=None, extra=""):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(
            layer,
            f'<polygon points="{self.pts(points)}" fill="{fill}" fill-opacity="{op:.2f}" stroke="{stroke}" '
            f'stroke-width="{sw}" stroke-linejoin="round"{d} {extra}/>',
        )

    def line(self, layer, a, b, stroke, sw=1.5, dash=None, op=1.0, cap="round", marker=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        m = f' marker-end="url(#{marker})"' if marker else ""
        self.add(
            layer,
            f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{stroke}" '
            f'stroke-width="{sw}" stroke-opacity="{op:.2f}" stroke-linecap="{cap}"{d}{m}/>',
        )

    def path(self, layer, d, fill="none", stroke="none", sw=1.5, dash=None, op=1.0, marker=None):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        m = f' marker-end="url(#{marker})"' if marker else ""
        self.add(
            layer,
            f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-opacity="{op:.2f}" '
            f'stroke-linecap="round" stroke-linejoin="round"{da}{m}/>',
        )

    def text(self, layer, xy, txt, size=16, weight=500, anchor="middle", color=None, halo=True, family=None,
             italic=False, op=1.0, letter=None, bg=False):
        color = color or self.t["text"]
        fam = family or FONT
        lines = txt.split("\n") if isinstance(txt, str) else txt
        out = []
        for i, ln in enumerate(lines):
            y = xy[1] + i * size * 1.22
            style = ' font-style="italic"' if italic else ""
            ls = f' letter-spacing="{letter}"' if letter else ""
            common = (f'x="{xy[0]:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
                      f'text-anchor="{anchor}"{style}{ls}')
            if bg:
                w = len(ln) * size * (0.54 if weight >= 650 else 0.5) + 14
                x0 = xy[0] - w / 2 if anchor == "middle" else (xy[0] - 7 if anchor == "start" else xy[0] - w + 7)
                out.append(f'<rect x="{x0:.1f}" y="{y - size * 0.95:.1f}" width="{w:.1f}" height="{size * 1.3:.1f}" '
                           f'rx="5" fill="{self.t["halo"]}" fill-opacity="0.82"/>')
            if halo:
                out.append(f'<text {common} fill="none" stroke="{self.t["halo"]}" stroke-width="4" '
                           f'stroke-linejoin="round" stroke-opacity="0.9">{escape(ln)}</text>')
            out.append(f'<text {common} fill="{color}" fill-opacity="{op:.2f}">{escape(ln)}</text>')
        self.add(layer, "\n".join(out))

    def face_text(self, layer, origin, txt, size, color, axis="x", weight=700, letter="1.5"):
        """Text painted on a vertical face that runs along the world x axis (or y axis)."""
        ox, oy = origin
        if axis == "x":
            m = f"matrix({COS:.4f},{SIN:.4f},0,1,{ox:.1f},{oy:.1f})"
        else:
            m = f"matrix({COS:.4f},{-SIN:.4f},0,1,{ox:.1f},{oy:.1f})"
        self.add(layer, f'<text transform="{m}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
                        f'letter-spacing="{letter}" fill="{color}">{escape(txt)}</text>')

    def top_text(self, layer, x, y, z, txt, size, color, weight=600, anchor="middle"):
        """Text lying flat on a horizontal plane, reading along the x axis."""
        px, py = self.P(x, y, z)
        m = f"matrix({COS:.4f},{SIN:.4f},{-COS:.4f},{SIN:.4f},{px:.1f},{py:.1f})"
        self.add(layer, f'<text transform="{m}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
                        f'text-anchor="{anchor}" fill="{color}">{escape(txt)}</text>')

    # shapes -------------------------------------------------------------
    def shadow(self, layer, x, y, z, w, d, spread=0.6, op=None):
        op = self.t["shadow_op"] if op is None else op
        pts = [self.P(x + spread, y + spread, z), self.P(x + w + spread, y + spread, z),
               self.P(x + w + spread, y + d + spread, z), self.P(x + spread, y + d + spread, z)]
        self.add(layer, f'<polygon points="{self.pts(pts)}" fill="{self.t["shadow"]}" fill-opacity="{op:.2f}" '
                        f'filter="url(#blur)"/>')

    def box(self, layer, x, y, z, w, d, h, color, op=1.0, stroke=None, dash=None, shadow=True, sw=1.0,
            top_color=None):
        t = self.t
        if shadow:
            self.shadow(layer, x, y, z, w, d)
        top = top_color or mix(color, t["shade_light"], 0.22)
        left = color
        right = mix(color, t["shade_dark"], 0.28)
        st = stroke or mix(color, t["shade_dark"], 0.45)
        # +y face (front left)
        self.poly(layer, [self.P(x, y + d, z + h), self.P(x + w, y + d, z + h), self.P(x + w, y + d, z),
                          self.P(x, y + d, z)], fill=left, stroke=st, sw=sw, op=op, dash=dash)
        # +x face (front right)
        self.poly(layer, [self.P(x + w, y, z + h), self.P(x + w, y + d, z + h), self.P(x + w, y + d, z),
                          self.P(x + w, y, z)], fill=right, stroke=st, sw=sw, op=op, dash=dash)
        # top
        self.poly(layer, [self.P(x, y, z + h), self.P(x + w, y, z + h), self.P(x + w, y + d, z + h),
                          self.P(x, y + d, z + h)], fill=top, stroke=st, sw=sw, op=op, dash=dash)
        return self.P(x + w / 2, y + d / 2, z + h)

    def ghost_box(self, layer, x, y, z, w, d, h, color, dash="7 5", sw=1.6, fill_op=0.08):
        """Dashed outline for pilots and plans: visible edges only, faint fill."""
        P = self.P
        top = [P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)]
        self.poly(layer, top, fill=color, op=fill_op, stroke=color, sw=sw, dash=dash)
        self.poly(layer, [P(x, y + d, z + h), P(x + w, y + d, z + h), P(x + w, y + d, z), P(x, y + d, z)],
                  fill=color, op=fill_op * 0.6, stroke=color, sw=sw, dash=dash)
        self.poly(layer, [P(x + w, y, z + h), P(x + w, y + d, z + h), P(x + w, y + d, z), P(x + w, y, z)],
                  fill=color, op=fill_op * 0.4, stroke=color, sw=sw, dash=dash)
        return P(x + w / 2, y + d / 2, z + h)

    def slab(self, layer, x, y, z, w, d, h, color, glass=True, edge_label=None, label_color=None):
        """A floor plate: tinted glass top, solid coloured edges, soft shadow under it."""
        t = self.t
        P = self.P
        edge = color
        edge_dark = mix(color, t["shade_dark"], 0.3)
        # faces
        self.poly(layer, [P(x, y + d, z + h), P(x + w, y + d, z + h), P(x + w, y + d, z), P(x, y + d, z)],
                  fill=edge, op=0.92, stroke=edge_dark, sw=1)
        self.poly(layer, [P(x + w, y, z + h), P(x + w, y + d, z + h), P(x + w, y + d, z), P(x + w, y, z)],
                  fill=edge_dark, op=0.92, stroke=edge_dark, sw=1)
        topfill = mix(t["glass"], color, 0.12) if glass else mix(color, t["shade_light"], 0.7)
        self.poly(layer, [P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)],
                  fill=topfill, op=t["glass_op"] + (0.0 if glass else 0.35), stroke=mix(color, t["shade_light"], 0.25),
                  sw=1.6, extra='filter="url(#glow)"' if glass else "")
        if edge_label:
            # baseline on the +y face, just under the top edge
            px, py = P(x + 0.8, y + d, z + h)
            self.face_text(layer, (px, py + h * self.s * 0.72), edge_label, size=max(11, h * self.s * 0.55),
                           color=label_color or "#ffffff", axis="x")

    def cylinder(self, layer, cx, cy, z, r, h, color):
        """Upright cylinder (database / store) in isometric view."""
        t = self.t
        px, py = self.P(cx, cy, z)
        rx, ry = r * self.s * 1.0, r * self.s * 0.5
        hh = h * self.s
        side = color
        top = mix(color, t["shade_light"], 0.25)
        st = mix(color, t["shade_dark"], 0.45)
        self.add(layer, f'<path d="M{px - rx:.1f},{py:.1f} L{px - rx:.1f},{py - hh:.1f} A{rx:.1f},{ry:.1f} 0 0 0 '
                        f'{px + rx:.1f},{py - hh:.1f} L{px + rx:.1f},{py:.1f} A{rx:.1f},{ry:.1f} 0 0 1 {px - rx:.1f},{py:.1f} Z" '
                        f'fill="{side}" stroke="{st}" stroke-width="1"/>')
        self.add(layer, f'<ellipse cx="{px:.1f}" cy="{py - hh:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{top}" '
                        f'stroke="{st}" stroke-width="1"/>')
        return (px, py - hh)

    def chip(self, layer, xy, txt, color, size=13, pad=7, anchor="middle", text_color=None, dash=None, outline=False):
        """Rounded label pill (flat, screen-aligned)."""
        w = len(txt) * size * 0.58 + pad * 2
        h = size + pad * 1.2
        x = xy[0] - w / 2 if anchor == "middle" else (xy[0] if anchor == "start" else xy[0] - w)
        y = xy[1] - h / 2
        d = f' stroke-dasharray="{dash}"' if dash else ""
        if outline:
            self.add(layer, f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h / 2:.1f}" '
                            f'fill="{self.t["halo"]}" fill-opacity="0.85" stroke="{color}" stroke-width="1.5"{d}/>')
            tc = text_color or color
        else:
            self.add(layer, f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h / 2:.1f}" '
                            f'fill="{color}"{d}/>')
            tc = text_color or self.t["chip_text"]
        self.add(layer, f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + size * 0.36:.1f}" font-family="{FONT}" '
                        f'font-size="{size}" font-weight="600" text-anchor="middle" fill="{tc}">{escape(txt)}</text>')
        return (x, y, w, h)

    def shield(self, layer, xy, size, color):
        x, y = xy
        s = size
        d = (f"M{x:.1f},{y - s:.1f} L{x + s * 0.8:.1f},{y - s * 0.65:.1f} L{x + s * 0.8:.1f},{y:.1f} "
             f"Q{x + s * 0.8:.1f},{y + s * 0.75:.1f} {x:.1f},{y + s:.1f} Q{x - s * 0.8:.1f},{y + s * 0.75:.1f} "
             f"{x - s * 0.8:.1f},{y:.1f} L{x - s * 0.8:.1f},{y - s * 0.65:.1f} Z")
        self.add(layer, f'<path d="{d}" fill="{color}" stroke="{self.t["halo"]}" stroke-width="1.5"/>')
        self.add(layer, f'<path d="M{x - s * 0.35:.1f},{y:.1f} L{x - s * 0.05:.1f},{y + s * 0.3:.1f} '
                        f'L{x + s * 0.4:.1f},{y - s * 0.3:.1f}" fill="none" stroke="#ffffff" stroke-width="{s * 0.18:.1f}" '
                        f'stroke-linecap="round" stroke-linejoin="round"/>')

    def cloud(self, layer, xy, size, color, label=None):
        x, y = xy
        s = size
        d = (f"M{x - s * 1.4:.1f},{y + s * 0.5:.1f} "
             f"a{s * 0.55:.1f},{s * 0.55:.1f} 0 0 1 {s * 0.25:.1f},{-s * 1.0:.1f} "
             f"a{s * 0.75:.1f},{s * 0.75:.1f} 0 0 1 {s * 1.3:.1f},{-s * 0.35:.1f} "
             f"a{s * 0.6:.1f},{s * 0.6:.1f} 0 0 1 {s * 1.1:.1f},{s * 0.45:.1f} "
             f"a{s * 0.5:.1f},{s * 0.5:.1f} 0 0 1 {s * 0.15:.1f},{s * 0.9:.1f} Z")
        self.add(layer, f'<path d="{d}" fill="{color}" fill-opacity="0.18" stroke="{color}" stroke-width="1.6"/>')
        if label:
            self.text(layer, (x - s * 0.15, y + s * 0.15), label, size=15, weight=650, color=color, halo=False)

    # output -------------------------------------------------------------
    def svg(self) -> str:
        t = self.t
        defs = f"""
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{t['bg_top']}"/>
      <stop offset="1" stop-color="{t['bg_bottom']}"/>
    </linearGradient>
    <filter id="blur" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6"/></filter>
    <filter id="glow" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="0.6"/></filter>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="{t['line']}"/>
    </marker>
    <marker id="arrow-door" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="{t['door']}"/>
    </marker>
  </defs>"""
        body = "\n".join(
            "\n".join(self.layers[k]) for k in ("bg", "base", "mid", "top", "labels")
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
            f'height="{self.h}" role="img" aria-labelledby="t d">\n'
            f'  <title id="t">{escape(self.title)}</title>\n  <desc id="d">{escape(self.desc)}</desc>\n{defs}\n'
            f'  <rect width="{self.w}" height="{self.h}" rx="18" fill="url(#bg)"/>\n{body}\n</svg>\n'
        )
