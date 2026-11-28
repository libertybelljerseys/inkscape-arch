#!/usr/bin/env python3
"""Pack selected letter paths left-to-right, add spacing, arch them (vertical shift only)."""
import math
import inkex
from inkex import Transform
from inkex.paths import CubicSuperPath

def warp(path, f):
    """Map every existing node/handle through f (no subdivision, node count unchanged)."""
    return CubicSuperPath([[[f(p) for p in n] for n in sub] for sub in CubicSuperPath(path)]).to_path()


ROWS = 300  # ponytail: scanline resolution for letter contact, raise for finer kerning


def profile(paths, y0, step):
    """Leftmost/rightmost x of the outlines on each of ROWS scanlines (None where empty)."""
    L, R = [None] * ROWS, [None] * ROWS
    for p in paths:
        for sub in CubicSuperPath(p):
            pts = []
            for a, b in zip(sub, sub[1:]):
                c = [a[1], a[2], b[0], b[1]]
                for k in range(16):
                    t = k / 16
                    w = [(1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3]
                    pts.append((sum(w[j] * c[j][0] for j in range(4)), sum(w[j] * c[j][1] for j in range(4))))
            for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
                if ya == yb:
                    continue
                lo, hi = sorted((ya, yb))
                for i in range(max(0, math.ceil((lo - y0) / step)), min(ROWS - 1, math.floor((hi - y0) / step)) + 1):
                    x = xa + (xb - xa) * (y0 + i * step - ya) / (yb - ya)
                    L[i] = x if L[i] is None else min(L[i], x)
                    R[i] = x if R[i] is None else max(R[i], x)
    return L, R


class ArchLetters(inkex.EffectExtension):
    def add_arguments(self, pars):
        pars.add_argument("--spacing", type=float, default=0)
        pars.add_argument("--radius", type=float, default=200)
        pars.add_argument("--align", type=inkex.Boolean, default=True)

    def effect(self):
        sel = list(self.svg.selection.values())
        # a letter = one child of the selected group (or one selected item); it may hold
        # several paths (outline + fill) that must move together
        if len(sel) == 1 and isinstance(sel[0], inkex.Group):
            sel = [c for c in sel[0] if isinstance(c, inkex.ShapeElement)]
        units = []
        for u in sel:
            parts = [(e, e.path.transform(e.composed_transform()))
                     for e in u.descendants().filter(inkex.PathElement)]
            if parts:
                bb = sum((p.bounding_box() for _, p in parts[1:]), parts[0][1].bounding_box())
                units.append((parts, bb))
        if not units:
            raise inkex.AbortExtension("Select a group of letters (each letter a path or group).")
        units.sort(key=lambda u: u[1].left)
        mm = self.svg.unittouu("1mm")
        mid = sum((bb.top + bb.bottom) / 2 for _, bb in units) / len(units)  # common center line

        # 1+2: slide each letter left until its outline touches the previous letter's
        # outline (not just its bounding box), plus spacing
        lowered = []
        for parts, bb in units:
            dy = mid - (bb.top + bb.bottom) / 2 if self.options.align else 0
            t = Transform(translate=(0, dy))
            lowered.append(([(e, p.transform(t)) for e, p in parts], bb.top + dy, bb.bottom + dy, bb))
        y0 = min(u[1] for u in lowered)
        step = (max(u[2] for u in lowered) - y0) / ROWS or 1
        gap = self.options.spacing * mm
        laid, prevR, prevRight = [], None, None
        for parts, _, _, bb in lowered:
            L, R = profile([p for _, p in parts], y0, step)
            if prevR is None:
                dx = 0
            else:
                d = [pr + gap - l for pr, l in zip(prevR, L) if pr is not None and l is not None]
                dx = max(d) if d else prevRight + gap - bb.left  # no shared rows: bbox rule
            t = Transform(translate=(dx, 0))
            laid += [(e, p.transform(t)) for e, p in parts]
            prevR = [None if r is None else r + dx for r in R]
            prevRight = bb.right + dx

        # 3-5: vertical-only arch: each point drops by the circle's sagitta at its x
        R = self.options.radius * mm
        if R > 0:
            left = min(p.bounding_box().left for _, p in laid)
            right = max(p.bounding_box().right for _, p in laid)
            cx = (left + right) / 2
            if (right - left) / 2 >= R:
                raise inkex.AbortExtension("Radius must be larger than half the text width.")
            f = lambda pt: (pt[0], pt[1] + R - math.sqrt(R * R - (pt[0] - cx) ** 2))
            laid = [(e, warp(p, f)) for e, p in laid]

        for e, p in laid:
            # undo parent transform so the result lands in document space
            e.transform = Transform()
            e.path = p.transform(-e.getparent().composed_transform())


if __name__ == "__main__":
    ArchLetters().run()
