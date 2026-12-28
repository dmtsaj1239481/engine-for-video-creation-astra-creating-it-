"""The warren, seen through a slice of meadow at z=.68.

Static, from x=-12 to 12 and y=-6 to the turf at 0. Aim at (0,-1.38,0).
The nursery has a level bed at y=-2 and opens into a rising run on the left.
"""

from collections import defaultdict
from functools import lru_cache
from math import cos, hypot, pi, sin, sqrt, tau
from random import Random

import numpy as np

from ..mesh import Mesh, matrix

CUT = 0.68
FACE = (0, 0, 1)


class _Earth:
    """Bake the still set into one vertex array per paint colour."""

    def __init__(self):
        self.parts = defaultdict(list)
        self.rng = Random(33021)

    def quad(self, a, b, c, d, color, n=FACE):
        self.parts[color].extend((*p, *n) for p in (a, b, c, a, c, d))

    def strip(self, path, color, n=FACE):
        for (a, b), (c, d) in zip(path, path[1:]):
            self.quad(a, b, d, c, color, n)

    def stroke(self, points, widths, color, n=FACE):
        """A variable-width stroke, following a spatial path in the cut plane."""
        path = []
        for i, ((x, y, z), r) in enumerate(zip(points, widths)):
            a, b = points[max(0, i-1)], points[min(len(points)-1, i+1)]
            ux, uy = b[1]-a[1], a[0]-b[0]
            scale = r / max(1e-6, hypot(ux, uy))
            dx, dy = scale*ux, scale*uy
            path.append(((x-dx, y-dy, z), (x+dx, y+dy, z)))
        self.strip(path, color, n)

    def fleck(self, x, y, z, w, h, slope, color):
        """A chipped dab, as if made by the flat end of a brush."""
        self.quad((x-w, y-w*slope, z), (x-w*.3, y+h, z),
                  (x+w, y+w*slope+.2*h, z), (x+.2*w, y-h, z), color)

    def batches(self):
        mesh = Mesh()
        for color, vertices in self.parts.items():
            mesh._add("soil:"+color, np.asarray(vertices, np.float32), matrix((0, 0, 0)), color)
        return mesh.batches


# Cubic segments along the passage. Each pair of edges shares its x coordinates
# so that the wall, rolled lip, vault and rear wall always meet exactly.
# (x, roof, floor) at the two ends and the two controls of each bend.
_PATH = (
    (13, (-12,-.51,-1.02), (-9,-.49,-1.04), (-6,-1,-1.60), (-4,-.47,-.99)),
    (25, (-4,-.47,-.99), (-3.34,-.31,-.75), (-2.61,-.34,-.85), (-2.19,-.47,-.94)),
    (17, (-2.19,-.47,-.94), (-1.83,-.57,-1.04), (-1.62,-.67,-1.26), (-1.39,-.93,-1.59)),
    (12, (-1.39,-.93,-1.59), (-1.24,-1.10,-1.81), (-1.15,-1.26,-1.85), (-.99,-1.18,-1.92)),
    (12, (-.99,-1.18,-1.92), (-.86,-1.115,-1.98), (-.81,-.91,-2), (-.56,-.85,-2)),
    (22, (-.56,-.85,-2), (-.27,-.78,-2), (.17,-.72,-2), (.49,-.81,-2)),
    (10, (.49,-.81,-2), (.69,-.86,-2), (.84,-.93,-2), (.96,-1.055,-1.93)),
    (14, (.96,-1.055,-1.93), (1.085,-1.18,-1.86), (1.16,-1.25,-1.74), (1.16,-1.47,-1.47)),
)


def _profile():
    cols = []
    for steps, a, b, c, d in _PATH:
        for i in range(steps):
            t = i / steps
            s = 1-t
            x, top, bottom = (u*s**3 + 3*v*t*s*s + 3*w*t*t*s + q*t**3
                              for u, v, w, q in zip(a,b,c,d))
            rough = min(1, 6*(top-bottom))
            top += rough*(.013*sin(14*x) + .009*cos(31*x+2) + .004*sin(77*x))
            if abs(x) > .79:
                bottom += min(rough, 6*(abs(x)-.79))*(.014*cos(16*x) + .006*sin(41*x))
            cols.append((x,top,bottom))
    return cols + [_PATH[-1][-1]]


def _strata(x):
    """Cut soil, including narrow, interrupted seams of coarser material."""
    a = .068*sin(2.9*x-.4) + .025*cos(9*x) + .014*sin(19*x+1) + .008*cos(37*x)
    b = .085*cos(2.2*x+.5) + .039*sin(5*x-2) + .020*cos(13*x) + .008*sin(32*x)
    c = .126*sin(1.94*x-1.5) + .044*sin(7*x) + .016*cos(19*x+1) + .008*cos(47*x)
    return (
        0,
        -.076+.39*a,
        -.105+.42*a+.011*cos(23*x),
        -.22+.68*a,
        -.38+a,
        -.50+.67*a+.33*b,
        -.65+.71*b+.016*sin(21*x),
        -.69+b,
        -.98+b,
        -1.35+c,
        -1.68+c+.055*cos(3*x+1),
        -1.98+.8*c+.2*a,
        -2.29+b-.55*c,
        -2.36+.76*b-.7*c+.018*sin(12*x),
        -2.66-.75*c-.51*b,
        -2.97-.88*c,
        -3.38+.7*a+.6*b,
        -3.87+b,
        -4.49+c,
        -5.18+1.2*b,
        -6,
    )


_CLAY = (
    "#623637", "#794035", "#8b4330", "#9c4d32", "#af5736", "#b9603a",
    "#a44e31", "#be633b", "#ca6a3e", "#cf7244", "#d57d48", "#da8650",
    "#e69854", "#d67d44", "#ca6e40", "#d8804b", "#d07648", "#bd623c",
    "#b45a36", "#9f4a34",
)


def _front(g, cols):
    extra = [(x, -1.47, -1.47) for x in (*np.linspace(1.2, 3.4, 48), 4.3, 6, 9, 12)]
    prev = None
    for x, top, bottom in cols + extra:
        layers = _strata(x)
        if prev:
            x0, top0, bottom0, old = prev
            for i, color in enumerate(_CLAY):
                for hi, lo, h, l in ((0,top0,0,top), (bottom0,-6,bottom,-6)):
                    a, b = min(old[i],hi), max(old[i+1],lo)
                    c, d = min(layers[i],h), max(layers[i+1],l)
                    if a <= b and c <= d:
                        continue
                    # Clamp both edges to the vault, keeping the mouth watertight.
                    a, b = max(a,lo), min(b,hi)
                    c, d = max(c,l), min(d,h)
                    g.quad((x0,a,CUT), (x0,b,CUT), (x,d,CUT), (x,c,CUT), color)
        prev = x, top, bottom, layers


def _vault(g, cols):
    # Round the entrance into the earth and warm the clay toward the bedding.
    # Each row gives z, recession, relative half-height, roof and floor paint.
    courses = (
        (CUT, 0, 1, "#e78b50", "#a95032"),
        (.665, .007, .987, "#ae5435", "#f8a257"),
        (.615, .019, .964, "#8f422f", "#e68a49"),
        (.51, .01, .99, "#874034", "#c57843"),
        (.28, 0, 1, "#803b32", "#ba693e"),
        (-.21, .018, 1, "#71332d", "#9e5338"),
        (-.43, .06, .964, "#69312c", "#904931"),
        (-.59, .105, .89, "#602b2b", "#823c2e"),
        (-.71, .158, .793, "#632e2d", "#6d312c"),
        (-.82, .235, .676, "#73392d", "#73392d"),
        (-.85, .283, .594, "#7b3e30", "#7b3e30"),
    )
    for side in (1, -1):
        prev = None
        for z, inset, scale, roof, floor in courses:
            curve = []
            for x, top, bottom in cols:
                u = x - inset*max(0, min(1, x+.1))
                mid = .5*(top+bottom)
                y = mid + side*.5*(top-bottom)*scale
                ripple = (.008*sin(x*21+z*14)+.015*sin(x*6-z*7))*min(1,top-bottom)
                if -.83 < z < .58 and (side>0 or abs(x)>.85):
                    y += ripple
                curve.append((u,y,z))
            if prev:
                old, color = prev
                for a,b,c,d in zip(old, old[1:], curve, curve[1:]):
                    # Shallow bevels catch the light. Keep the floor level.
                    dx,dy = b[0]-a[0], b[1]-a[1]
                    norm = max(hypot(dx,dy),1e-8)
                    nz = (1 if z>.6 else .3 if z<-.55 else .09)
                    g.quad(a,b,d,c,color,(side*dy/norm,-side*dx/norm,nz))
            prev = curve, roof if side>0 else floor
        if side > 0:
            ceiling = curve
    g.strip(list(zip(ceiling,curve)), "#7b3e30")
    # Small curved scrape marks in the clay left by digging.
    r = g.rng
    for _ in range(85):
        x, y = r.uniform(-.94,.71), r.uniform(-1.73,-1.10)
        if ((x+.07)/.84)**2 + ((y+1.415)/.345)**2 > .92:
            continue
        w = r.uniform(.01,.068)
        h = r.uniform(.003,.009)
        slope = -.36*x + r.uniform(-.2,.2)
        g.fleck(x,y,-.839,w,h,slope,r.choice(("#6e342d","#904632","#83412d")))
