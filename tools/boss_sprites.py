"""Raid boss map sprites (Nov 2026) in the hand-placed pixel style of the rest of the roster.

Each boss is drawn as a plain creature of its kind (a black dragon, a fire giant, a tentacled horror),
built from the roster's own flyer, golem and caster drawings plus two original horrors. No likenesses.
Bosses belong to no faction, so the nation-colour layers are flattened into fixed colours.
"""
import os

from PIL import Image, ImageChops

import unit_art as UA
import unit_art_humans as UH
import unit_art_machines   # noqa: F401  (loads the race and roster modules)
import unit_art_races as UR
import unit_art_roster as URO
import unit_art_beasts as UB
import roster_data as RD
from unit_art import lit, line

UNIT_DIR = "TileSets/AbsoluteUnits/Units"
OBSIDIAN = ((120, 110, 130), (74, 66, 86), (44, 38, 54))
MAGMA = ((120, 90, 84), (80, 56, 56), (50, 34, 40))
BLOOD = ((230, 120, 100), (180, 60, 60), (112, 34, 50))
VOID = ((170, 120, 190), (116, 74, 142), (70, 44, 96))
FEL = ((200, 255, 140), (130, 220, 80), (70, 150, 60))
EYE = ((255, 240, 150), (250, 190, 70), (200, 110, 40))

UB.FLYERS.update({
    "boss_black": dict(body=OBSIDIAN, wing="bat", wing_r=VOID, head="dragon", glow=UH.FLAME, big=True),
    "boss_lava": dict(body=MAGMA, wing="bat", wing_r=MAGMA, head="dragon", glow=UH.FLAME, big=True, long=True),
    "boss_frost": dict(body=UB.BONE, wing="bat", wing_r=UB.FROST, head="dragon", glow=UB.FROST, big=True),
    "boss_serpent": dict(body=BLOOD, wing="feather", wing_r=UH.FLAME, head="dragon", long=True, glow=UH.FLAME),
})


def horror(ramp, eyes=1, maw=False):
    """A mound of flesh and tentacles risen from the ground."""
    def f(cv, cx=UA.MID_X, fy=UA.FY):
        cv.shadow(cx, 15)
        for k, (x0, top, lean) in enumerate(((cx - 15, fy - 16, -1), (cx - 9, fy - 24, -1), (cx + 8, fy - 25, 1), (cx + 14, fy - 15, 1))):
            t = cv.part()
            pts = []
            for i in range(fy - top):
                y = fy - i
                x = x0 + (lean * (i * i) // 60 if k in (1, 2) else lean * i // 5)
                w = 2 if i < (fy - top) * 2 // 3 else 1
                pts += [(x + d, y) for d in range(w)]
            cv.pix(t, pts, lit(ramp, dark_from=x0 + 1))
            cv.pix(t, [(pts[-1][0] + lean, top), (pts[-1][0] + 2 * lean, top + 1)], ramp[1])
            s = cv.part(sep=False)
            cv.pix(s, [(x0, fy - 3 - 4 * j) for j in range(1, (fy - top) // 5)], ramp[0])
        b = cv.part()
        rows = [(fy - 17, cx - 3, cx + 3), (fy - 16, cx - 5, cx + 5), (fy - 15, cx - 6, cx + 6)]
        rows += [(y, cx - 7 - (y - (fy - 14)) // 3, cx + 7 + (y - (fy - 14)) // 3) for y in range(fy - 14, fy + 1)]
        cv.rows(b, rows, lit(ramp, dark_from=cx + 6, light_to=cx - 5, light_rows=fy - 12))
        d = cv.part(sep=False)
        cv.pix(d, [(cx - 6, fy - 4), (cx + 4, fy - 6), (cx - 2, fy - 2), (cx + 8, fy - 2), (cx - 9, fy - 1)], ramp[2])
        e = cv.part(sep=False)
        if eyes == 1:
            cv.rows(e, [(fy - 13, cx - 2, cx + 2), (fy - 12, cx - 3, cx + 3), (fy - 11, cx - 3, cx + 3), (fy - 10, cx - 2, cx + 2)], EYE[1])
            cv.rect(e, cx - 1, fy - 12, cx + 1, fy - 11, EYE[0])
            cv.rect(e, cx, fy - 12, cx, fy - 11, UA.DARK)
        else:
            for ex, ey in ((cx - 4, fy - 13), (cx + 2, fy - 14), (cx - 1, fy - 9), (cx + 5, fy - 9), (cx - 6, fy - 7), (cx + 1, fy - 5)):
                cv.rect(e, ex, ey, ex + 1, ey, EYE[1])
                cv.put(e, ex + 1, ey, UA.DARK)
        if maw:
            m = cv.part(sep=False)
            cv.rect(m, cx - 4, fy - 5, cx + 4, fy - 3, UA.DARK)
            cv.pix(m, [(x, fy - 5) for x in range(cx - 3, cx + 4, 2)] + [(x, fy - 3) for x in range(cx - 4, cx + 5, 2)], UB.BONE[0])
    return f


def demon(skin=BLOOD, wing=MAGMA):
    """A towering horned demon with bat wings and burning eyes."""
    def f(cv, cx=UA.MID_X, fy=UA.FY):
        cv.shadow(cx, 13)
        g = fy + 3                                                         # everything above the legs sits three rows lower
        for sgn in (-1, 1):                                                # wings, spread behind
            w = cv.part()
            rows = []
            for i in range(13):
                y = g - 31 + i
                inner = cx + sgn * 5
                outer = cx + sgn * (17 - max(0, i - 6) * 2 + (1 if i in (8, 10) else 0))
                rows.append((y, min(inner, outer), max(inner, outer)))
            cv.rows(w, rows, lit(wing, dark_from=cx + 9, light_to=cx - 12, light_rows=g - 26))
            b = cv.part(sep=False)
            cv.pix(b, [(cx + sgn * (6 + j), g - 31 + j // 2) for j in range(0, 11)], wing[2])
        t = cv.part()                                                      # tail
        cv.pix(t, line(cx + 5, g - 6, cx + 13, g - 2) + [(cx + 14, g - 3), (cx + 15, g - 4)], skin[2])
        for x0 in (cx - 6, cx + 2):                                        # legs and hooves
            l = cv.part()
            cv.rect(l, x0, g - 9, x0 + 4, fy - 1, lit(skin, dark_from=x0 + 4, light_to=x0))
            h = cv.part()
            cv.rect(h, x0 - 1, fy - 1, x0 + 5, fy, UA.DARK)
        for x0 in (cx - 12, cx + 9):                                       # arms and claws
            a = cv.part()
            cv.rect(a, x0, g - 22, x0 + 3, g - 11, lit(skin, dark_from=x0 + 3, light_to=x0))
            c = cv.part(sep=False)
            cv.pix(c, [(x0, g - 10), (x0 + 2, g - 10), (x0 + 3, g - 10)], UB.BONE[0])
        b = cv.part()                                                      # torso
        cv.rows(b, [(g - 23, cx - 8, cx + 8)] + [(y, cx - 9, cx + 9) for y in range(g - 22, g - 16)] +
                [(y, cx - 7, cx + 7) for y in range(g - 16, g - 9)], lit(skin, dark_from=cx + 6, light_to=cx - 5, light_rows=g - 18))
        r = cv.part(sep=False)                                             # burning sigil
        cv.pix(r, [(cx - 3, g - 20), (cx - 2, g - 19), (cx - 1, g - 18), (cx, g - 17), (cx + 1, g - 18), (cx + 2, g - 19), (cx + 3, g - 20)], FEL[1])   # a burning chevron
        k = cv.part()                                                      # loincloth
        cv.rows(k, [(g - 10, cx - 7, cx + 7), (g - 9, cx - 3, cx + 3), (g - 8, cx - 2, cx + 2), (g - 7, cx - 1, cx + 1)], UA.DARK)
        hd = cv.part()                                                     # head
        cv.rows(hd, [(g - 30, cx - 2, cx + 2)] + [(y, cx - 3, cx + 3) for y in range(g - 29, g - 24)] + [(g - 24, cx - 2, cx + 2)], lit(skin, dark_from=cx + 2, light_to=cx - 2))
        e = cv.part(sep=False)
        cv.pix(e, [(cx - 2, g - 27), (cx + 1, g - 27)], FEL[0])
        cv.rect(e, cx - 1, g - 25, cx + 1, g - 25, UA.DARK)
        for sgn in (-1, 1):                                                # horns
            hn = cv.part()
            cv.pix(hn, [(cx + sgn * 4, g - 29), (cx + sgn * 5, g - 30), (cx + sgn * 6, g - 31), (cx + sgn * 6, g - 32), (cx + sgn * 5, g - 33)], UB.BONE[0])
    return f


# ---------------------------------------------------------------- shapes rasterised on the art grid
def _mask(draw):
    from PIL import Image as _I, ImageDraw as _D
    m = _I.new("L", (UA.GW, UA.GH), 0)
    draw(_D.Draw(m))
    px = m.load()
    return [(x, y) for y in range(UA.GH) for x in range(UA.GW) if px[x, y]]


def _fill(cv, pts, ramp, layer=0, sep=True, top=0.3, bottom=0.25, right=0.2):
    """One part, shaded by its own bounding box: light on top, dark underneath and at the back edge."""
    if not pts:
        return None
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    h, w = max(1, y1 - y0), max(1, x1 - x0)
    part = cv.part(layer, sep)
    def col(x, y):
        if (y - y0) / h >= 1 - bottom or (x - x0) / w >= 1 - right:
            return ramp[2]
        if (y - y0) / h <= top:
            return ramp[0]
        return ramp[1]
    for x, y in pts:
        cv.put(part, x, y, col(x, y))
    return part


def _wing(shoulder, wrist, tips):
    """A bat wing: arm from shoulder to wrist, membrane fanning to the finger tips, scalloped between them."""
    def draw(d):
        pts = [shoulder, wrist] + tips
        d.polygon(pts, fill=255)
        for (ax, ay), (bx, by) in zip(tips, tips[1:]):                    # scallops between finger tips
            mx, my = (ax + bx) / 2.0, (ay + by) / 2.0
            vx, vy = shoulder[0] - mx, shoulder[1] - my
            n = max(1.0, (vx * vx + vy * vy) ** 0.5)
            cx, cy = mx + vx / n * 1.0, my + vy / n * 1.0
            r = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 / 2.1
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=0)
    return _mask(draw)


def _bones(shoulder, wrist, tips):
    pts = line(shoulder[0], shoulder[1], wrist[0], wrist[1])
    for t in tips:
        pts += line(wrist[0], wrist[1], t[0], t[1])
    return pts


def dragon(body, membrane, glow, kind="black"):
    """A great dragon in profile, wings raised and spread: black (horned), lava (burning cracks) or frost (bare bone, torn wings)."""
    def f(cv, cx=UA.MID_X, fy=UA.FY):
        cv.shadow(cx - 2, 17)
        bone = UB.BONE
        # far wing, peeking behind
        fw = dict(shoulder=(19, 15), wrist=(8, 0), tips=[(0, 4), (0, 11), (3, 17), (10, 19)])
        pts = _wing(**fw)
        if kind == "frost":
            pts = [p for p in pts if not _torn(p, [(1, 8), (4, 16)])]
        _fill(cv, pts, tuple(shade(c, 0.7) for c in membrane), top=0.0, bottom=0.0, right=0.0)
        b = cv.part(sep=False)
        cv.pix(b, [p for p in _bones(**fw) if p in set(pts)], shade(membrane[2], 0.6))
        # tail, sweeping back to a spade
        tail = _mask(lambda d: (d.line([(12, 22), (6, 25), (2, 28), (1, 30)], fill=255, width=3), d.polygon([(0, 31), (4, 29), (3, 33)], fill=255)))
        _fill(cv, tail, body, top=0.0, bottom=0.4)
        # hind leg (far side, darker)
        hl = _mask(lambda d: d.polygon([(11, 21), (17, 21), (18, 26), (16, 31), (12, 31), (13, 26)], fill=255))
        _fill(cv, hl, tuple(shade(c, 0.85) for c in body), right=0.35)
        # body
        bd = _mask(lambda d: (d.ellipse([9, 14, 31, 25], fill=255), d.ellipse([23, 13, 32, 23], fill=255)))
        _fill(cv, bd, body, top=0.35, bottom=0.3, right=0.1)
        bl = cv.part(sep=False)
        if kind == "frost":                                                 # ribs showing through
            for x in range(14, 28, 3):
                cv.pix(bl, [(x, y) for y in range(19, 24)], UA.DARK)
        elif kind == "lava":                                                # burning cracks
            cv.pix(bl, line(12, 20, 16, 22) + line(16, 22, 20, 19) + line(20, 19, 24, 22) + line(24, 22, 28, 18) + [(18, 23), (26, 16), (14, 17)], glow[1])
        else:                                                               # pale belly plates
            cv.pix(bl, [(x, 24) for x in range(13, 27)] + [(x, 23) for x in range(15, 29)], UA.TAN[1])
            cv.pix(bl, [(x, 24) for x in range(14, 27, 3)], UA.TAN[2])
        sp = cv.part(sep=False)                                             # back spines
        cv.pix(sp, [(x, 14 if x < 24 else 13) for x in range(12, 27, 3)], glow[1] if kind == "lava" else bone[1])
        # fore leg (near side)
        fl = _mask(lambda d: d.polygon([(25, 20), (30, 20), (30, 26), (29, 31), (25, 31), (26, 26)], fill=255))
        _fill(cv, fl, body, right=0.3)
        cl = cv.part(sep=False)
        cv.pix(cl, [(24, 31), (26, 31), (28, 31), (11, 31), (13, 31), (15, 31)], bone[0])
        # neck and head
        nk = _mask(lambda d: d.line([(27, 18), (31, 13), (34, 9)], fill=255, width=5))
        _fill(cv, nk, body, top=0.25, right=0.3)
        hd = _mask(lambda d: d.polygon([(31, 7), (35, 4), (40, 5), (45, 7), (46, 9), (42, 10), (37, 11), (33, 11)], fill=255))
        _fill(cv, hd, body, top=0.35, bottom=0.2, right=0.15)
        jw = _mask(lambda d: d.polygon([(35, 11), (44, 11), (42, 13), (36, 13)], fill=255))
        _fill(cv, jw, tuple(shade(c, 0.8) for c in body), top=0.0)
        fc = cv.part(sep=False)
        cv.pix(fc, [(38, 11), (40, 11), (42, 11)], bone[0])                  # teeth
        cv.pix(fc, [(37, 7), (38, 7)], glow[0])                              # eye
        cv.put(fc, 45, 8, UA.DARK)                                           # nostril
        if kind == "lava":
            cv.pix(fc, [(39, 12), (41, 12)], glow[1])
        hn = cv.part()
        horns = line(33, 6, 28, 2) + line(34, 5, 31, 0) if kind != "frost" else line(33, 6, 29, 3) + line(35, 5, 34, 2)
        if kind == "black":
            horns += [(36, 4), (36, 3)]
        cv.pix(hn, horns, bone[0] if kind != "lava" else shade(body[2], 0.8))
        # near wing, raised high
        nw = dict(shoulder=(23, 15), wrist=(22, 0), tips=[(11, 2), (8, 8), (10, 14), (16, 18)])
        pts = _wing(**nw)
        if kind == "frost":
            pts = [p for p in pts if not _torn(p, [(9, 11), (13, 16)])]
        _fill(cv, pts, membrane, top=0.0, bottom=0.0, right=0.0)
        sh = cv.part(sep=False)                                             # membrane shading: lighter near the arm
        cv.pix(sh, [(x, y) for (x, y) in pts if x - (22 - (y * 1) // 15) >= -3], membrane[0])
        nb = cv.part(sep=False)
        set_pts = set(pts)
        for t in nw["tips"]:
            cv.pix(nb, [p for p in line(nw["wrist"][0], nw["wrist"][1], t[0], t[1]) if p in set_pts], membrane[2])
        arm = cv.part()
        cv.pix(arm, line(23, 15, 22, 0) + line(24, 15, 23, 1), bone[1] if kind != "lava" else body[0])
        cv.pix(arm, [(21, 0), (22, -1)], bone[0])
        if kind == "lava":
            cv.pix(nb, [(15, 8), (17, 12), (13, 11), (19, 6)], glow[1])
    return f


def _torn(p, holes):
    """Ragged tears in a wing: small wedges near the trailing edge."""
    return any(abs(p[0] - hx) + abs(p[1] - hy) <= 2 for hx, hy in holes)


def shade(c, k):
    return UA.shade(c, k)


DRAGON_RAMPS = {
    "black": (OBSIDIAN, ((150, 110, 170), (104, 70, 128), (66, 44, 86)), ((200, 255, 140), (150, 230, 90), (80, 160, 60))),
    "lava": (((110, 84, 80), (74, 54, 54), (46, 32, 38)), ((170, 70, 50), (122, 44, 40), (76, 28, 34)), UH.FLAME),
    "frost": (UB.BONE, UB.FROST, ((200, 240, 255), (130, 200, 250), (70, 140, 210))),
}


ROBE_FEL = ((110, 84, 130), (78, 56, 100), (50, 34, 70))
ROBE_ICE = ((96, 110, 160), (64, 74, 120), (40, 46, 84))
FEL_SKIN = ((170, 190, 120), (120, 150, 90), (80, 104, 70))


def warlock_lord():
    """A hunched fel warlock towering over the field: hood, skull staff, a fel orb in his fist."""
    def f(cv, cx=UA.MID_X, fy=UA.FY):
        cv.shadow(cx, 14)
        st = cv.part()                                                      # staff
        cv.pix(st, [(9, y) for y in range(5, fy + 1)] + [(10, y) for y in range(5, fy + 1)], lit(UA.WOOD, dark_from=10))
        sk = _mask(lambda d: d.ellipse([7, 1, 12, 6], fill=255))
        _fill(cv, sk, UB.BONE, top=0.3)
        e = cv.part(sep=False)
        cv.pix(e, [(8, 3), (10, 3)], FEL[1])
        cv.pix(e, [(9, 0), (10, -1), (8, 0)], FEL[0])
        rb = _mask(lambda d: d.polygon([(15, 10), (29, 10), (34, fy), (11, fy)], fill=255))
        _fill(cv, rb, ROBE_FEL, top=0.15, bottom=0.15, right=0.25)
        tr = cv.part(sep=False)                                             # fel trim and runes
        cv.pix(tr, [(22, y) for y in range(12, fy + 1)] + [(23, y) for y in range(12, fy + 1)], FEL[2])
        cv.pix(tr, [(x, fy) for x in range(11, 35)], FEL[2])
        cv.pix(tr, [(17, 18), (16, 22), (18, 26), (27, 17), (28, 22), (27, 27)], FEL[1])
        for sx in (14, 30):                                                 # bone shoulder spikes
            sp = cv.part()
            cv.pix(sp, [(sx, 9), (sx, 8), (sx - 1 if sx < 20 else sx + 1, 7), (sx + 2 if sx < 20 else sx - 2, 9), (sx + 2 if sx < 20 else sx - 2, 8)], UB.BONE[0])
        hd = _mask(lambda d: d.polygon([(18, 1), (26, 1), (29, 6), (29, 11), (15, 11), (15, 6)], fill=255))
        _fill(cv, hd, ROBE_FEL, top=0.3, right=0.3)
        fc = _mask(lambda d: d.polygon([(19, 5), (25, 5), (26, 10), (18, 10)], fill=255))
        _fill(cv, fc, ((40, 34, 40), (28, 24, 30), (20, 16, 22)), top=0.0)
        ey = cv.part(sep=False)
        cv.pix(ey, [(20, 7), (21, 7), (24, 7), (23, 7)], FEL[0])
        cv.pix(ey, [(21, 9), (22, 10), (23, 9)], FEL_SKIN[2])                # beard of a gaunt face
        la = _mask(lambda d: d.polygon([(15, 12), (18, 13), (12, 18), (10, 16)], fill=255))
        _fill(cv, la, ROBE_FEL)
        hl = cv.part()
        cv.pix(hl, [(9, 15), (10, 15), (11, 15), (9, 16), (11, 16)], FEL_SKIN[1])
        ra = _mask(lambda d: d.polygon([(28, 12), (31, 12), (38, 15), (37, 17), (29, 16)], fill=255))
        _fill(cv, ra, ROBE_FEL, top=0.4)
        hr = cv.part()
        cv.pix(hr, [(38, 14), (38, 15), (38, 16), (39, 15)], FEL_SKIN[1])
        orb = _mask(lambda d: d.ellipse([39, 11, 45, 17], fill=255))
        _fill(cv, orb, FEL, top=0.35, right=0.3)
        gl = cv.part(sep=False)
        cv.pix(gl, [(41, 12), (42, 13)], (240, 255, 220))
        mo = cv.part()                                                      # floating fel motes
        cv.pix(mo, [(36, 6), (37, 6), (43, 22), (4, 20), (5, 19), (41, 4)], FEL[1])
    return f


def lich_lord():
    """A lich drifting above the ground: ice-spiked crown, great spiked pauldrons, robes trailing into mist, a frost orb."""
    def f(cv, cx=UA.MID_X, fy=UA.FY):
        cv.shadow(cx, 9)
        rb = _mask(lambda d: d.polygon([(16, 12), (28, 12), (32, 24), (30, 28), (27, 25), (25, 29), (22, 25), (19, 29), (17, 25), (14, 28), (12, 24)], fill=255))
        _fill(cv, rb, ROBE_ICE, top=0.15, bottom=0.2, right=0.25)
        tr = cv.part(sep=False)
        cv.pix(tr, line(17, 13, 14, 25) + line(27, 13, 30, 25), UB.FROST[1])      # frosted hems down both edges
        gm = cv.part(sep=False)                                              # phylactery at the chest
        cv.pix(gm, [(21, 16), (22, 16), (21, 17), (22, 17)], UB.FROST[0])
        cv.pix(gm, [(22, 16)], (255, 255, 255))
        wisp = cv.part(sep=False)                                            # mist where legs should be
        cv.pix(wisp, [(18, 29), (24, 30), (29, 29), (21, 31), (27, 31), (15, 30)], UB.FROST[1])
        for x0, sgn in ((12, -1), (27, 1)):                                   # pauldrons with ice spikes
            pd = _mask(lambda d, x0=x0: d.ellipse([x0, 9, x0 + 7, 15], fill=255))
            _fill(cv, pd, UB.FROST if False else ((200, 210, 230), (140, 150, 180), (90, 96, 130)), top=0.35)
            sp = cv.part()
            bx = x0 + 3
            cv.pix(sp, [(bx + sgn * k, 8 - k) for k in range(4)] + [(bx + sgn * k + 1, 8 - k) for k in range(3)], UB.FROST[0])
        sk = _mask(lambda d: (d.ellipse([18, 3, 26, 10], fill=255), d.rectangle([20, 9, 24, 11], fill=255)))
        _fill(cv, sk, ((240, 240, 230), (200, 200, 190), (140, 140, 146)), top=0.35, bottom=0.15, right=0.25)
        ey = cv.part(sep=False)
        cv.pix(ey, [(19, 6), (20, 6), (21, 6), (19, 7), (20, 7), (21, 7), (23, 6), (24, 6), (25, 6), (23, 7), (24, 7), (25, 7)], UA.DARK)   # deep sockets
        cv.pix(ey, [(20, 7), (24, 7)], UB.FROST[0])
        cv.pix(ey, [(22, 9)], UA.DARK)                                        # nose hole
        cv.pix(ey, [(20, 11), (22, 11), (24, 11)], UA.DARK)                   # teeth
        cr = cv.part()                                                       # crown of ice spikes
        cv.pix(cr, [(x, 2) for x in range(18, 27)] + [(18, 1), (18, 0), (20, 1), (20, 0), (22, 1), (22, 0), (22, -1), (24, 1), (24, 0), (26, 1), (26, 0)], UB.FROST[1])
        la = _mask(lambda d: d.polygon([(14, 14), (16, 15), (11, 9), (9, 10)], fill=255))
        _fill(cv, la, ROBE_ICE)
        hl = cv.part()                                                       # raised bony hand, shards above it
        cv.pix(hl, [(9, 8), (10, 7), (8, 7), (11, 8)], UB.BONE[0])
        sh = cv.part(sep=False)
        cv.pix(sh, [(7, 4), (8, 3), (11, 3), (12, 2), (9, 1)], UB.FROST[0])
        ra = _mask(lambda d: d.polygon([(29, 14), (31, 13), (37, 16), (36, 18)], fill=255))
        _fill(cv, ra, ROBE_ICE, top=0.4)
        hr = cv.part()
        cv.pix(hr, [(37, 15), (38, 15), (38, 16), (38, 17)], UB.BONE[0])
        orb = _mask(lambda d: d.ellipse([38, 11, 45, 18], fill=255))
        _fill(cv, orb, ((220, 245, 255), (150, 210, 250), (80, 140, 210)), top=0.35, right=0.3)
        gl = cv.part(sep=False)
        cv.pix(gl, [(40, 12), (41, 13)], (255, 255, 255))
    return f


def _humans():
    return UR.RACES.get("Humans", URO.HUMANS)


def _air(kind):
    return lambda: UR.render(UB.flyer(kind), _humans(), "Catapult")


def _machine(fn):
    return lambda: UR.render(fn, _humans(), "Catapult")


def _unit(name, nation):
    def f():
        b, t, _ = RD.slots()[name]
        return URO.render(name, b, t, nation)
    return f


# name -> (layers function, inner colour, outer colour)
BOSSES = {
    "Onyxia": (_machine(dragon(*DRAGON_RAMPS["black"], kind="black")), (90, 60, 110), (60, 40, 80)),
    "Deathwing the Destroyer": (_machine(dragon(*DRAGON_RAMPS["lava"], kind="lava")), (240, 120, 40), (90, 50, 50)),
    "Sapphiron": (_machine(dragon(*DRAGON_RAMPS["frost"], kind="frost")), (150, 200, 240), (110, 160, 220)),
    "Hakkar the Soulflayer": (_air("boss_serpent"), (230, 150, 60), (200, 70, 60)),
    "Ragnaros the Firelord": (_machine(UB.golem(core=UH.FLAME, ramp=MAGMA, crown=True)), (250, 150, 50), (230, 90, 40)),
    "Kil'jaeden the Deceiver": (_machine(demon()), (120, 220, 80), (150, 40, 50)),
    "Gul'dan the Destroyer": (_machine(warlock_lord()), (110, 200, 80), (70, 60, 90)),
    "Kel'Thuzad": (_machine(lich_lord()), (150, 210, 250), (90, 80, 140)),
    "C'Thun": (_machine(horror(VOID, eyes=1)), (150, 100, 180), (110, 70, 140)),
    "N'Zoth the Corruptor": (_machine(horror(((120, 130, 170), (76, 84, 130), (46, 50, 90)), eyes=6, maw=True)), (100, 110, 160), (70, 80, 130)),
}


def render(name):
    make, inner, outer = BOSSES[name]
    base, l1, l2 = make()
    out = base.copy()
    for layer, rgb in ((l1, inner), (l2, outer)):
        tint = Image.new("RGBA", layer.size, rgb + (255,))
        out.alpha_composite(ImageChops.multiply(layer, tint))
    return out


def write_all(images_dir):
    folder = os.path.join(images_dir, UNIT_DIR)
    if not os.path.isdir(folder):
        return 0
    for name in BOSSES:
        for suf in ("-1", "-2"):
            p = os.path.join(folder, name + suf + ".png")
            if os.path.exists(p):
                os.remove(p)
        render(name).save(os.path.join(folder, name + ".png"))
    return len(BOSSES)
