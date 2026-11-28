#!/usr/bin/env python3
"""Pack selected letter paths left-to-right, add spacing, arch them (vertical shift only)."""
import math
import inkex
from inkex import Transform
from inkex.paths import CubicSuperPath

def warp(path, f):
    """Map every existing node/handle through f (no subdivision, node count unchanged)."""
    return CubicSuperPath([[[f(p) for p in n] for n in sub] for sub in CubicSuperPath(path)]).to_path()


class ArchLetters(inkex.EffectExtension):
    def add_arguments(self, pars):
        pars.add_argument("--spacing", type=float, default=0)
        pars.add_argument("--radius", type=float, default=200)
        pars.add_argument("--baseline", type=inkex.Boolean, default=True)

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
        base = max(bb.bottom for _, bb in units)

        # 1+2: butt each letter against the previous one, plus spacing
        cursor = units[0][1].left
        laid = []  # (element, path) for every path, letters moved as a whole
        for parts, bb in units:
            dx = cursor - bb.left
            dy = base - bb.bottom if self.options.baseline else 0
            t = Transform(translate=(dx, dy))
            laid += [(e, p.transform(t)) for e, p in parts]
            cursor = bb.right + dx + self.options.spacing * mm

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
