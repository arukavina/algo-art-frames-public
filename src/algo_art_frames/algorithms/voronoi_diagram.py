"""Voronoi Diagram: partition the plane into the region closest to each site.

The diagram is drawn as a map-like blob of space split into cells, one per
site. Each cell is colored with the viridis scale by how far its site sits
from the center, so the dense core glows yellow and the sparse edge fades to
purple. Cells are built the simple way the pseudocode describes it: start
from the outline and slice off everything that is closer to another site.
"""

import math
import random

from algo_art_frames.algorithms.base import AlgorithmCategory, AlgorithmPlugin
from algo_art_frames.render.canvas import RenderContext, new_canvas

TITLE = "Voronoi Diagram"
TAGLINE = "Every point joins its nearest site."

PSEUDOCODE = [
    "for each site s:",
    "    cell = boundary",
    "    for each other site o:",
    "        cell = clip(cell, closer to s than to o)",
    "    paint cell by viridis(distance to center)",
]

# Viridis color scale sampled at 11 evenly spaced stops (0.0 -> 1.0).
VIRIDIS = [
    (68, 1, 84),
    (72, 36, 117),
    (65, 68, 135),
    (53, 95, 141),
    (42, 120, 142),
    (33, 145, 140),
    (34, 168, 132),
    (68, 191, 112),
    (122, 209, 81),
    (189, 223, 38),
    (253, 231, 37),
]

SITE_COUNT = 70
BLOB_POINTS = 72
SEED = 19


def viridis(t: float) -> str:
    """Return the viridis hex color for t in [0, 1]."""
    t = min(max(t, 0.0), 1.0) * (len(VIRIDIS) - 1)
    i = min(int(t), len(VIRIDIS) - 2)
    frac = t - i
    r, g, b = (round(a + (c - a) * frac) for a, c in zip(VIRIDIS[i], VIRIDIS[i + 1], strict=True))
    return f"#{r:02x}{g:02x}{b:02x}"


def blob_radius(angle: float) -> float:
    """Wobbly outline radius (relative to 1) so the area looks like a map, not an oval."""
    return 1 + 0.07 * math.sin(3 * angle + 1.0) + 0.05 * math.sin(5 * angle + 2.0)


def clip_half_plane(poly, a, b, c):
    """Keep the part of `poly` where a*x + b*y <= c (Sutherland-Hodgman)."""
    out = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        dp = a * p[0] + b * p[1] - c
        dq = a * q[0] + b * q[1] - c
        if dp <= 0:
            out.append(p)
        if dp * dq < 0:
            t = dp / (dp - dq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def voronoi_cells(sites, boundary):
    """One polygon per site: the boundary clipped by every bisector."""
    cells = []
    for s in sites:
        cell = list(boundary)
        for o in sites:
            if o == s:
                continue
            a = 2 * (o[0] - s[0])
            b = 2 * (o[1] - s[1])
            c = o[0] ** 2 + o[1] ** 2 - s[0] ** 2 - s[1] ** 2
            cell = clip_half_plane(cell, a, b, c)
            if len(cell) < 3:
                break
        cells.append(cell)
    return cells


def make_sites(count, cx, cy, rx, ry):
    """Seeded sites that get denser toward the center, like a city."""
    rng = random.Random(SEED)
    sites = []
    attempts = 0
    while len(sites) < count and attempts < 5000:
        attempts += 1
        angle = rng.uniform(0, 2 * math.pi)
        r = rng.random() ** 0.65 * 0.97 * blob_radius(angle)
        x = cx + rx * r * math.cos(angle)
        y = cy + ry * r * math.sin(angle)
        # Keep sites from crowding: the allowed gap grows toward the edge.
        gap = 0.05 * min(rx, ry) * (0.55 + 1.2 * r)
        if all(math.hypot(x - sx, y - sy) >= gap for sx, sy in sites):
            sites.append((x, y))
    return sites


def draw(ctx: RenderContext) -> str:
    dwg, box = new_canvas(
        ctx,
        title=TITLE,
        tagline=TAGLINE,
        pseudocode=PSEUDOCODE,
    )

    cx = box.x + box.width / 2
    cy = box.y + box.height / 2
    rx = box.width / 2 / 1.12
    ry = box.height / 2 / 1.12

    boundary = []
    for i in range(BLOB_POINTS):
        angle = 2 * math.pi * i / BLOB_POINTS
        r = blob_radius(angle)
        boundary.append((cx + rx * r * math.cos(angle), cy + ry * r * math.sin(angle)))

    sites = make_sites(SITE_COUNT, cx, cy, rx, ry)
    cells = voronoi_cells(sites, boundary)

    for (sx, sy), cell in zip(sites, cells, strict=True):
        if len(cell) < 3:
            continue
        # 0 at the center (yellow end), 1 at the rim (purple end).
        d = math.hypot((sx - cx) / rx, (sy - cy) / ry)
        color = viridis(1 - min(d, 1.0) ** 0.9)
        points = [(round(x, 1), round(y, 1)) for x, y in cell]
        dwg.add(
            dwg.polygon(
                points,
                fill=color,
                stroke=ctx.theme.background,
                stroke_width=1.6,
                stroke_linejoin="round",
            )
        )

    for sx, sy in sites:
        dwg.add(dwg.circle(center=(round(sx, 1), round(sy, 1)), r=2.4, fill=ctx.theme.background))

    return dwg.tostring()


PLUGIN = AlgorithmPlugin(
    slug="voronoi-diagram",
    title=TITLE,
    tagline=TAGLINE,
    category=AlgorithmCategory.GRAPHICS,
    pseudocode=PSEUDOCODE,
    draw=draw,
    accent="#21918C",
    author="Yair Barnatan",
    date="2026-12-21",
)
