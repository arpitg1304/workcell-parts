"""Original workcell components. CAD in mm, +Z up, origin on the support plane."""

from dataclasses import dataclass, field
from math import cos, sin, pi, tan
import cadquery as cq

# sRGB, metallic, roughness, nominal density (kg/m³)
MATERIALS = {
    "bronze": ("c98546", 0.83, 0.31, 8800),
    "steel": ("aebbc6", 0.88, 0.24, 7800),
    "polished": ("e1e7ed", 0.94, 0.17, 7800),
    "alloy": ("b2c0cb", 0.74, 0.36, 2700),
    "seal": ("172532", 0.03, 0.44, 1150),
    "blue": ("1054a5", 0.53, 0.33, 2700),
    "polymer": ("e3e1d9", 0.0, 0.39, 1360),
    "key": ("f16719", 0.02, 0.35, 1300),
    "gold": ("efb94f", 0.85, 0.24, 8500),
}


@dataclass
class Part:
    id: str
    family: str
    grip: float
    center: tuple
    symmetry: int  # rotational order about +Z, 0 means continuous
    features: dict
    limitation: str
    solids: list = field(default_factory=list)
    boxes: list = field(default_factory=list)

    def add(self, material, wp):
        self.solids.append((material, wp.val()))

    def box(self, center, size, yaw=0):
        self.boxes.append(
            dict(
                center_m=[v / 1000 for v in center],
                size_m=[v / 1000 for v in size],
                yaw_rad=yaw,
            )
        )


def ring(outer, bore, height, edge, z=0):
    blank = cq.Workplane("XY", origin=(0, 0, z)).circle(outer / 2)
    if bore:
        blank = blank.circle(bore / 2)
    return blank.extrude(height).edges("%Circle").chamfer(edge)


def shell(part, diameter, bore, height, segments=32, z=0):
    """Tangent boxes preserve the minimum aperture. Adjacent corners overlap."""
    a, b = bore / 2, diameter / 2
    for i in range(segments):
        theta = i * 2 * pi / segments
        r = (a + b) / 2
        part.box(
            (r * cos(theta), r * sin(theta), z + height / 2),
            (b - a, 2 * b * tan(pi / segments), height),
            theta,
        )


def spacer(d, bore, h):
    p = Part(
        f"spacer-{d}-{bore}-{h}",
        "spacer",
        d,
        (0, 0, h * 0.83),
        0,
        dict(bore_m=bore / 1000, outer_m=d / 1000),
        "Tangent prism shell. Cosmetic edge breaks and waist omitted.",
    )
    # Turned waist between two full-diameter lands.
    profile = [
        (bore / 2 + 0.4, 0),
        (d / 2 - 0.4, 0),
        (d / 2, 0.4),
        (d / 2, h * 0.32),
        (d / 2 - 0.35, h * 0.32 + 0.35),
        (d / 2 - 0.35, h * 0.68 - 0.35),
        (d / 2, h * 0.68),
        (d / 2, h - 0.4),
        (d / 2 - 0.4, h),
        (bore / 2 + 0.4, h),
        (bore / 2, h - 0.4),
        (bore / 2, 0.4),
    ]
    p.add("alloy", cq.Workplane("XZ").polyline(profile).close().revolve())
    shell(p, d, bore, h)
    return p


def bearing(d, bore, h):
    p = Part(
        f"bearing-{d}-{bore}-{h}",
        "sealed-bearing",
        d,
        (0, 0, h / 2),
        0,
        dict(bore_m=bore / 1000, outer_m=d / 1000),
        "Rigid handling model. No rolling dynamics. Seal and race internals simplified.",
    )
    inner, outer = bore + (d - bore) * 0.29, d - (d - bore) * 0.26
    p.add("steel", ring(d, outer, h, 0.32))
    p.add("polished", ring(inner, bore, h, 0.28))
    for z in (0.42, h - 1.22):
        p.add("seal", ring(outer, inner, 0.8, 0.09, z))
        p.add(
            "seal",
            ring(
                outer - 0.52, outer - 1.18, 0.15, 0.04, z - 0.15 if z < 1 else z + 0.8
            ),
        )
    # Hidden steel annulus approximates the rolling elements for mass only.
    p.add(
        "steel", ring(outer, inner, (h - 2.44) * 0.55, 0.15, 1.22 + (h - 2.44) * 0.225)
    )
    shell(p, d, bore, h)
    return p


def pin(d, h=32):
    p = Part(
        f"pin-{round(d * 10)}-{h}",
        "locating-pin",
        d,
        (0, 0, h * 0.58),
        0,
        dict(shaft_m=d / 1000),
        "Straight shaft envelope omits lead-in chamfers.",
    )
    p.add("polished", ring(d, 0, h, 0.6))
    shell(p, d, 0, h)
    return p


def block(x, y, z, w, l, h):
    return cq.Workplane("XY", origin=(x, y, z)).box(
        w, l, h, centered=(True, True, False)
    )


def housing(n):
    pitch, h, depth = 5, 18, 16
    w = pitch * n + 5
    p = Part(
        f"socket-2x{n}",
        "keyed-housing",
        w,
        (0, 0, 10),
        1,
        dict(columns=n, rows=2, pitch_m=0.005, key_side="+Y"),
        "Handling only. Pin cavities filled in collision. Key projects from rear.",
    )
    body = (
        block(0, 0, 0, w, depth, h)
        .edges("|Z")
        .fillet(1.1)
        .edges("not |Z")
        .chamfer(0.35)
    )
    for i in range(n):
        x = (i - (n - 1) / 2) * pitch
        for y in (-3, 3):
            cavity = block(x, y, 5, 3.7, 4.2, 14).edges("|Z").fillet(0.42)
            body = body.cut(cavity)
            contact = block(x, y, 5, 1, 1, 10).edges(">Z").chamfer(0.32)
            p.add("gold", contact)
    p.add("polymer", body)
    p.add("key", block(0, 9.5, 4, 9, 3, 12).edges("|X").chamfer(0.45))
    for x in (-w / 2 + 2, w / 2 - 2):
        p.add("polymer", block(x, -8.5, 1, 1.4, 1, 14).edges(">Z").chamfer(0.28))
        p.box((x, -8.5, 8), (1.4, 1, 14))
    p.box((0, 0, h / 2), (w, depth, h))
    p.box((0, 9.5, 10), (9, 3, 12))
    return p


def bracket(w):
    h = 30
    p = Part(
        f"angle-{w}-30",
        "angle-bracket",
        w,
        (0, 10, 18),
        1,
        dict(foot_depth_m=0.026, wall_m=0.006, slot_width_m=0.0055),
        "L-shaped collision profile. Slots and counterbores are visual only in simulation.",
    )
    solid = block(0, 0, 0, w, 26, 5).union(block(0, 10, 5, w, 6, h - 5))
    solid = solid.edges("|X").fillet(1.4).edges("not |X").chamfer(0.42)
    for x in (-w * 0.29, w * 0.29):
        solid = solid.cut(
            cq.Workplane("XY", origin=(x, -3, -1)).slot2D(13, 5.5, 90).extrude(8)
        )
        for r, y, length in [(2.7, 14, 9), (4.5, 9, 3)]:
            solid = solid.cut(
                cq.Workplane("XZ", origin=(x, y, 19)).circle(r).extrude(length)
            )
    p.add("blue", solid)
    p.box((0, 0, 2.5), (w, 26, 5))
    p.box((0, 10, 17.5), (w, 6, 25))
    return p


def square_peg(side):
    h = 32
    p = Part(
        f"square-peg-{side}-{h}", "square-peg", side, (0, 0, 22), 4,
        dict(side_m=side / 1000, mate_id=f"square-guide-{side}"),
        "Full square collision envelope omits the lead-in and edge breaks.",
    )
    shaft = block(0, 0, 0, side, side, h).edges("<Z").chamfer(0.65)
    p.add("steel", shaft.edges(">Z").chamfer(0.25).edges("|Z").fillet(0.12))
    p.box((0, 0, h / 2), (side, side, h))
    return p


def square_guide(side):
    opening, wall, h = side + 0.2, 6, 10
    width = opening + 2 * wall
    p = Part(
        f"square-guide-{side}", "square-guide", width, (0, 0, h / 2), 4,
        dict(opening_m=opening / 1000, mate_id=f"square-peg-{side}-32"),
        "Straight square through-hole. Collision omits the entry bevel and rounded exterior.",
    )
    guide = block(0, 0, 0, width, width, h).edges("|Z").fillet(2)
    guide = guide.cut(block(0, 0, -1, opening, opening, h + 2))
    p.add("blue", guide.edges(">Z").chamfer(0.7).edges("<Z").chamfer(0.25))
    for sign in (-1, 1):
        offset = sign * (opening + wall) / 2
        p.box((offset, 0, h / 2), (wall, width, h))
        p.box((0, offset, h / 2), (opening, wall, h))
    return p


def flanged_bushing(bore, barrel, flange, h, lip):
    shoulder = h - lip
    p = Part(
        f"bushing-{bore}-{barrel}-{h}", "flanged-bushing",
        flange, (0, 0, h - lip / 2), 0,
        dict(bore_m=bore / 1000, barrel_m=barrel / 1000,
             flange_m=flange / 1000, flange_thickness_m=lip / 1000),
        "Rigid bronze sleeve. Two tangent shells preserve the bore and flange step. No edge breaks in collision.",
    )
    a, b, c = bore / 2, barrel / 2, flange / 2
    profile = [
        (a + 0.25, 0), (b - 0.35, 0), (b, 0.35), (b, shoulder),
        (c - 0.2, shoulder), (c, shoulder + 0.2), (c, h - 0.3),
        (c - 0.3, h), (a + 0.35, h), (a, h - 0.35), (a, 0.25),
    ]
    p.add("bronze", cq.Workplane("XZ").polyline(profile).close().revolve())
    shell(p, barrel, bore, shoulder)
    shell(p, flange, bore, lip, z=shoulder)
    return p


def catalog():
    for d, bore, h in [(16, 8, 12), (20, 10, 16), (24, 12, 20)]:
        yield spacer(d, bore, h)
    for d, bore, h in [(22, 8, 7), (26, 10, 8), (32, 12, 10)]:
        yield bearing(d, bore, h)
    for d in (7.8, 8.2, 9.8, 10.2, 11.8, 12.2):
        yield pin(d)
    for n in (2, 3, 4):
        yield housing(n)
    for w in (36, 48):
        yield bracket(w)
    for side in (5, 10, 15, 20):
        yield square_peg(side)
        yield square_guide(side)
    for dims in [(8, 14, 18, 8, 3), (10, 16, 20, 10, 3), (12, 18, 22, 10, 3)]:
        yield flanged_bushing(*dims)
