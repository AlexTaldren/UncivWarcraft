"""Classic ships (Nov 28, 2026, user's choice): every faction's warships use the angled, wooden sailing-ship
art of the earlier race ships (race_works, v0.15) instead of the side-on roster ships.

Tier I uses that faction's Longboat, tier II its Brigantine, tier III its War Galley. Runs after the race
ship step in build.py, then recuts the ship icons from the copied sprites.
"""
import os
import shutil

import roster_data as RD

SOURCE = {0: "Longboat", 1: "Brigantine", 2: "War Galley"}


def _copy(folder, src, dst):
    if not os.path.exists(os.path.join(folder, src + ".png")):
        return False
    for suf in ("", "-1", "-2"):
        s, d = os.path.join(folder, src + suf + ".png"), os.path.join(folder, dst + suf + ".png")
        if os.path.exists(s):
            shutil.copyfile(s, d)
        elif os.path.exists(d):
            os.remove(d)                                       # no stale colour layer from the side-on art
    return True


def apply(units_folder):
    """Copy the classic ship of each faction over each naval roster unit; returns the units changed."""
    changed = []
    for name, (bucket, tier, users) in RD.slots().items():
        if bucket != "naval":
            continue
        first = "Humans" if "Humans" in users else users[0]
        done = False
        for nation in users:
            done |= _copy(units_folder, "%s-%s" % (SOURCE[tier], nation), "%s-%s" % (name, nation))
        if _copy(units_folder, "%s-%s" % (SOURCE[tier], first), name) or done:
            changed.append(name)
    return changed
