# Arch Letters

An Inkscape 1.x extension that lines up a group of letters, spaces them, and arches them
with a vertical-only distortion (like Envelope Deformation with an arc on top/bottom).

## Install
Copy (or symlink) `arch_letters.inx` and `arch_letters.py` into Inkscape's user extensions folder
(Edit → Preferences → System → "User extensions"; on macOS:
`~/Library/Application Support/org.inkscape.Inkscape/config/inkscape/extensions/`), then restart Inkscape.

## Use
1. Put your letters in one group. Each letter is either a single path, or a group
   (e.g. a white outline path + a red fill path) so both layers move together.
2. Select that outer group.
3. Run **Extensions → Text → Arch Letters** and set:
   - **Letter spacing (mm)** – gap between neighbouring letters (negative overlaps them).
   - **Arch radius (mm)** – radius of the arch; `0` = no arch (just pack and space). Must be larger than half the text width.
   - **Align letters on vertical center** – centers every letter on a common line (so letters with overshoot, like O or S, don't sit off the others).

## What it does
1. Sorts letters left to right and slides each one left until its outline touches the previous letter's outline (so an A and a Y tuck together), not just the bounding boxes.
2. Adds the spacing gap between each letter.
3. Arches the whole group: every point keeps its x and drops by the circle's height at that x, so
   verticals stay vertical and nothing is stretched. The group's centre stays put.

## Notes
- Paths are edited in place (transforms are baked in); node count is unchanged.
- Arches upward only; flip vertically for a smile curve.
- Text must be converted to paths first (Path → Object to Path). Live path effects are not supported.
