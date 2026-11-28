"""Build the UncivWarcraft base ruleset from Unciv's Gods & Kings ruleset.

usage: python3 build.py <unciv_jar_extract_dir> <output_mod_dir>
"""
import re, copy, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
import ljson
from atlas import Atlas
import wc_renames as R
import wc_factions as F
import wc_names as NG
import wc_terrain as WT
import wc_lore as LORE
import icons, race_sprites, human_sprites, tiles_art, citycenters, late_units
import race_units as RU, wc_events as WE, wc_text as TX, wc_lore_more as LM, wc_race_names as RN, legion

SRC, OUT = sys.argv[1], sys.argv[2]
GK = os.path.join(SRC, "jsons", "Civ V - Gods & Kings")
J = os.path.join(OUT, "jsons")
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(J)

files = {f[:-5]: ljson.load(os.path.join(GK, f)) for f in os.listdir(GK) if f.endswith(".json")}
files.pop("Events", None)  # base-game tutorial tasks; not needed

# ------------------------------------------------------------ 1. drop real-world civ content
files["Nations"] = [n for n in files["Nations"] if n["name"] in ("Barbarians", "Spectator")]
files["Units"] = [u for u in files["Units"] if not u.get("uniqueTo")]
files["Buildings"] = [b for b in files["Buildings"] if not b.get("uniqueTo")]
files["TileImprovements"] = [i for i in files["TileImprovements"] if not i.get("uniqueTo")]
files["UnitNameGroups"] = [g for g in files["UnitNameGroups"] if g["name"] != "Khan"]
files["Personalities"] = []
# promotions that only existed for the removed real-world unique units
DEAD_PROMOS = {"Great Generals I", "Great Generals II", "Quick Study", "Haka War Dance",
               "Slinger Withdraw", "Pictish Courage", "Home Sweet Home"}
files["UnitPromotions"] = [p for p in files["UnitPromotions"]
                           if p["name"] not in DEAD_PROMOS and not (p["name"].endswith("] ability")
                               and p["name"][1:-9] not in {u["name"] for u in files["Units"]})]
files["Religions"] = list(F.RELIGIONS)

# wonder/tech quotes are real-world quotations; drop them on everything we rename
for key in ("Techs",):
    for col in files[key]:
        for t in col["techs"]:
            t.pop("quote", None)
for b in files["Buildings"]:
    if b["name"] in R.ALL:
        b.pop("quote", None)
for t in files["Terrains"]:
    if t["name"] in R.ALL:
        t.pop("civilopediaText", None)

# ------------------------------------------------------------ 2. renames
BR = re.compile(r"\[([^\[\]]+)\]")
TYPE_KEYS = {"unitType", "unitTypes"}

def bracket(m):
    """[X] inside a unique: unit-type names win (in the base rules every such
    bracket is a unit filter), then any other renamed entity."""
    x = m.group(1)
    if x in R.UNIT_TYPES:
        return "[" + R.UNIT_TYPES[x] + "]"
    if x in R.ALL:
        return "[" + R.ALL[x] + "]"
    return m.group(0)

def rn(o, key=None, file=None):
    if isinstance(o, dict):
        return {(R.ALL.get(k, k) if isinstance(k, str) else k): rn(v, k, file) for k, v in o.items()}
    if isinstance(o, list):
        return [rn(v, key, file) for v in o]
    if isinstance(o, str):
        if key in TYPE_KEYS or (file == "UnitTypes" and key == "name"):
            return R.UNIT_TYPES.get(o, o)
        if o in R.ALL:
            return R.ALL[o]
        return BR.sub(bracket, o)
    return o

for name in list(files):
    files[name] = rn(files[name], file=name)

# ------------------------------------------------------------ 2a. Blighted Land template
# (the mod has no nuclear weapons, so Unciv's "Fallout" terrain is not needed)
_rb = next(i for i in files["TileImprovements"] if i["name"] == "Remove Blighted Land")

# ------------------------------------------------------------ 2c. Warcraft terrain and landmarks
files["Terrains"] += copy.deepcopy(WT.FEATURES) + copy.deepcopy(WT.WONDERS)
for t in files["Terrains"]:
    if t["name"] in WT.WONDER_TEXT:
        t["civilopediaText"] = [{"text": WT.WONDER_TEXT[t["name"]]}]
for feat, (tech, turns) in WT.CLEANSE.items():
    imp = copy.deepcopy(_rb)
    imp.update({"name": "Remove " + feat, "techRequired": tech, "turnsToBuild": turns})
    files["TileImprovements"].append(imp)

# v0.15b: the Giant Turtle is a surface warship: an armoured late-era melee ship that
# the Destroyer upgrades into (WC2's Horde turtle, without the diving).
for u in files["Units"]:
    if u["name"] == "Giant Turtle":
        u.update({"unitType": "Melee Water", "movement": 4, "strength": 70, "cost": 400,
                  "uniques": ["[+25]% Strength <when defending>", "[+33]% Strength <vs cities>",
                              "Can enter ice tiles", "Never appears as a Barbarian unit"],
                  "attackSound": "nonmetalhit"})
        for k in ("range", "rangedStrength"):
            u.pop(k, None)
    elif u["name"] == "Destroyer":
        u["upgradesTo"] = "Giant Turtle"
# v0.15: no submarines in Azeroth. Drop the Submarine unit type, its units (Gnomish
# Submarine, Giant Turtle), their promotions and every rule that names them.
SUBS = {u["name"] for u in files["Units"] if u["unitType"] == "Submarine"}
_gone = SUBS | {"Submarine"}
def _names_gone(q):
    return any("[%s]" % g in q for g in _gone)
files["Units"] = [u for u in files["Units"] if u["name"] not in SUBS]
for u in files["Units"]:
    if u.get("upgradesTo") in SUBS:
        del u["upgradesTo"]
    if "uniques" in u:
        u["uniques"] = [q for q in u["uniques"] if not _names_gone(q)]
_sub_promos = {p["name"] for p in files["UnitPromotions"] if p.get("unitTypes") and
               all(t == "Submarine" for t in p["unitTypes"])}
files["UnitPromotions"] = [p for p in files["UnitPromotions"] if p["name"] not in _sub_promos]

# No nuclear weapons in Azeroth: drop the Mana Bomb and Arcane Annihilator, the Mana
# Bomber unit type, and every rule that names them. The two nuclear-era buildings are
# given new jobs: Unciv's Manhattan Project becomes The Violet Hold, a Kirin Tor vault
# for dangerous magic, and the Bomb Shelter becomes the Burrow, a siege shelter.
NUKES = {u["name"] for u in files["Units"]
         if any(q.startswith("Nuclear weapon of Strength") for q in u.get("uniques", []))}
_nuke_types = {u["unitType"] for u in files["Units"] if u["name"] in NUKES} - \
              {u["unitType"] for u in files["Units"] if u["name"] not in NUKES}
_gone_n = NUKES | _nuke_types
def _names_nuke(q):
    return any("[%s]" % g in q for g in _gone_n)
files["Units"] = [u for u in files["Units"] if u["name"] not in NUKES]
for u in files["Units"]:
    if u.get("upgradesTo") in NUKES:
        del u["upgradesTo"]
    if "uniques" in u:
        u["uniques"] = [q for q in u["uniques"] if not _names_nuke(q)]
files["UnitTypes"] = [t for t in files["UnitTypes"] if t["name"] not in _nuke_types]
for p in files["UnitPromotions"]:
    if p.get("unitTypes"):
        p["unitTypes"] = [t for t in p["unitTypes"] if t not in _nuke_types]
files["UnitPromotions"] = [p for p in files["UnitPromotions"] if p.get("unitTypes", [None])]
_nuclear_rule = re.compile(r"nuclear", re.I)
for b in files["Buildings"]:
    if b["name"] == "The Violet Hold":
        b["uniques"] = ["Provides [4] [Mana]", "[+10]% [Science] [in all cities]", "Cannot be hurried"]
    elif b["name"] == "Burrow":
        b["uniques"] = []
        b.update({"cityStrength": 10, "cityHealth": 100})
    if "uniques" in b:
        b["uniques"] = [q for q in b["uniques"] if not _nuclear_rule.search(q) and not _names_nuke(q)]
for b in files["Buildings"]:
    if b["name"] == "Burrow" and not b["uniques"]:
        del b["uniques"]
for p in files["UnitPromotions"]:
    if "prerequisites" in p:
        p["prerequisites"] = [x for x in p["prerequisites"] if x not in _sub_promos]
for k in ("Buildings", "Nations", "Techs", "Policies", "Beliefs", "UnitPromotions", "Events"):
    for x in files.get(k, []):
        if isinstance(x, dict) and "uniques" in x:
            x["uniques"] = [q for q in x["uniques"] if not _names_gone(q)]
print("submarines removed:", sorted(SUBS), "promotions:", sorted(_sub_promos))

# ------------------------------------------------------------ 2b. text clean-up
# Drop Unciv's legacy unit types that no unit uses (AtomicBomber, WaterSubmarine, ...)
used_types = {u["unitType"] for u in files["Units"]}
files["UnitTypes"] = [t for t in files["UnitTypes"] if t["name"] in used_types]
for p in files["UnitPromotions"]:
    if "unitTypes" in p:
        p["unitTypes"] = [t for t in p["unitTypes"] if t in used_types]

import wc_endings   # victory/defeat texts per victory type (Oct 2026)
wc_endings.apply_victories(files["VictoryTypes"])

def fix_text(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "text" and isinstance(v, str):
                o[k] = (v.replace("Apollo Program", "Titan Ascension Project")
                         .replace("spaceship parts", "Titan vessel parts")
                         .replace("Who knows what the future holds?", "What secrets lie beyond the Void?"))
            else:
                fix_text(v)
    elif isinstance(o, list):
        for v in o:
            fix_text(v)
for name in files:
    fix_text(files[name])

# Eras: always start with the Peasant (not the fishing skiff) as worker
for e in files["Eras"]:
    e["startingWorkerUnit"] = "Peasant"

# ------------------------------------------------------------ 3. great people names
for g in files["UnitNameGroups"]:
    if g["name"] in NG.GREAT_PEOPLE:
        g["unitNames"] = NG.GREAT_PEOPLE[g["name"]]

# ------------------------------------------------------------ 4. Human unique content
def apply_overrides(obj, ov):
    ov = copy.deepcopy(ov)
    renames, drop, add = ov.pop("renameUniques", {}), ov.pop("dropUniques", []), ov.pop("addUniques", [])
    for stat, amt in ov.pop("addStats", {}).items():
        obj[stat] = obj.get(stat, 0) + amt
    for k, v in ov.items():
        if v is None: obj.pop(k, None)
        else: obj[k] = v
    uq = obj.get("uniques", [])
    for old, new in renames.items():
        assert old in uq, (obj["name"], old)
        uq = [new if u == old else u for u in uq]
    uq = [u for u in uq if u not in drop] + add
    if uq: obj["uniques"] = uq
    else: obj.pop("uniques", None)
    return obj

units = {u["name"]: u for u in files["Units"]}
for base, ov in F.HUMAN_UNITS:
    files["Units"].append(apply_overrides(copy.deepcopy(units[base]), ov))

bld = {b["name"]: b for b in files["Buildings"]}
for base, ov in F.HUMAN_BUILDINGS:
    files["Buildings"].append(apply_overrides(copy.deepcopy(bld[base]) if base else {}, ov))

# v0.11: two unique units and one unique building for each of the other 13 races
units = {u["name"]: u for u in files["Units"]}
for race, base, ov in RU.UNITS:
    ov = dict(ov, replaces=base, uniqueTo=race)
    files["Units"].append(apply_overrides(copy.deepcopy(units[base]), ov))
bld = {b["name"]: b for b in files["Buildings"]}
for race, base, ov in RU.BUILDINGS:
    ov = dict(ov, replaces=base, uniqueTo=race)
    b = apply_overrides(copy.deepcopy(bld[base]), ov)
    b.pop("quote", None)
    files["Buildings"].append(b)

# Human-only Great Person name lists
for group, names in NG.HUMAN_GROUPS.items():
    files["UnitNameGroups"].append({"name": group, "unitNames": names})

# "Call to Arms": 2 free infantry of the current era when war is declared on the Humans.
# Walk the basic-infantry upgrade line from Militia, using the Humans' own versions.
units = {u["name"]: u for u in files["Units"]}
human_eq = {u["replaces"]: u["name"] for u in files["Units"] if u.get("uniqueTo") == "Humans" and u.get("replaces")}
chain, u = [], "Militia"
while u:
    chain.append(human_eq.get(u, u))
    u = units[u].get("upgradesTo")
CALL_TO_ARMS = []
for i, name in enumerate(chain):
    cond = "<upon being declared war on by [All] Civilizations>"
    if i > 0: cond += " <after discovering [%s]>" % units[name]["requiredTech"]
    if i + 1 < len(chain): cond += " <before discovering [%s]>" % units[chain[i + 1]]["requiredTech"]
    CALL_TO_ARMS.append("[2] free [%s] units appear %s" % (name, cond))
print("call to arms:", chain)

# ------------------------------------------------------------ 5. nations, personalities, city-states
src_pers = {p["name"]: p for p in ljson.load(os.path.join(GK, "Personalities.json"))}
majors = []
for n in F.NATIONS:
    n = dict(n)
    n.pop("_basis")
    p = {"name": n["leaderName"], **rn(copy.deepcopy(F.PERSONALITIES[n["name"]]))}
    if n["name"] == "Humans":
        extra = []
        for x in F.HUMAN_ABILITY_EXTRA:
            extra += CALL_TO_ARMS if x == "{CALL_TO_ARMS}" else [x]
        n["uniques"] = n["uniques"] + extra
        n["uniqueText"] = F.HUMAN_ABILITY_TEXT
    files["Personalities"].append(p)
    majors.append(n)
import wc_dialogue
wc_dialogue.apply(majors)       # leader lines in each faction's own voice

minors = []
for name, cstype, outer, inner in F.CITY_STATES:
    war, attacked, defeated, intro = TX.CS_DIALOGUE[name]
    minors.append({
        "name": name, "adjective": [name], "cityStateType": cstype,
        "declaringWar": war, "attacked": attacked, "defeated": defeated, "introduction": intro,
        "outerColor": outer, "innerColor": inner, "cities": [name]})

barb = [n for n in files["Nations"] if n["name"] == "Barbarians"]
spec = [n for n in files["Nations"] if n["name"] == "Spectator"]
files["Nations"] = spec + majors + minors + barb

# ------------------------------------------------------------ 5b. Warcraft lore in the civilopedia
def add_lore(obj, text):
    if text and not obj.get("civilopediaText"):
        obj["civilopediaText"] = [{"text": text}]
for u in files["Units"]:
    add_lore(u, LORE.UNITS.get(u["name"]))
for b in files["Buildings"]:
    add_lore(b, LORE.WONDERS.get(b["name"]))
for col in files["Techs"]:
    for t in col["techs"]:
        add_lore(t, LORE.TECHS.get(t["name"]))
missing = [u["name"] for u in files["Units"] if not u.get("civilopediaText")] + \
          [t["name"] for c in files["Techs"] for t in c["techs"] if not t.get("civilopediaText")] + \
          [b["name"] for b in files["Buildings"] if (b.get("isWonder") or b.get("isNationalWonder")) and not b.get("civilopediaText")]
print("lore missing:", missing)

# ------------------------------------------------------------ 5c. v0.10: events, Legion, text, lore
# Burning Legion demons: unbuildable, only spawned by the Legion Incursion event
units = {u["name"]: u for u in files["Units"]}
for name, base, stats in legion.UNITS:
    u = copy.deepcopy(units[base])
    for k in ("upgradesTo", "obsoleteTech", "replaces", "uniqueTo", "promotions", "civilopediaText", "requiredResource"):
        u.pop(k, None)
    u.update(stats)
    u["name"] = name
    u["uniques"] = ["Unbuildable", "Cannot be purchased"]
    u["civilopediaText"] = [{"text": legion.LORE[name]}]
    files["Units"].append(u)

files["Events"] = WE.json_events()
# triggered for major civs only (city-states would otherwise roll events too), hidden in the civilopedia
for n in majors:
    n["uniques"] = n.get("uniques", []) + [t + " <hidden from users>" for t in WE.triggers(n["name"])]

# ------------------------------------------------------------ 5d. v0.12: play styles, heroes, travel, Mana
import wc_playstyles as PS
units = {u["name"]: u for u in files["Units"]}
for base, ov in PS.UNITS:
    u = apply_overrides(copy.deepcopy(units[base]), ov)
    for k in ("upgradesTo", "obsoleteTech", "replaces") if "replaces" not in ov else ():
        u.pop(k, None)
    files["Units"].append(u)
units = {u["name"]: u for u in files["Units"]}
for name, extra in PS.UNIT_EXTRA_UNIQUES.items():
    units[name]["uniques"] = units[name].get("uniques", []) + extra

# heroes: their own unit type and promotion line
files["UnitTypes"].append(dict(PS.HERO_TYPE))
for race, (hname, title, sig, lore) in PS.HEROES.items():
    h = copy.deepcopy(units[PS.HERO_BASE])
    for k in ("upgradesTo", "obsoleteTech", "replaces", "promotions", "civilopediaText"):
        h.pop(k, None)
    h.update({k: v for k, v in PS.HERO_STATS.items() if v is not None})
    h.pop("requiredResource", None)
    h.update(name=hname, unitType="Hero", uniqueTo=race,
             uniques=PS.HERO_COMMON + sig + PS.HERO_SCALING,
             civilopediaText=[{"text": "%s, %s. %s" % (hname, title, lore)},
                              {"text": "A hero of the %s: only one can serve at a time. Inspires nearby units (+15%%), heals on kills, gains strength in later ages and has its own line of hero promotions." % race}])
    files["Units"].append(h)
for i, p in enumerate(PS.HERO_PROMOTIONS):
    p = dict(p, unitTypes=["Hero"], column=30 + (i % 3), row=i // 3)
    base_name = re.sub(r" (I|II|III)$", "", p["name"])
    p["civilopediaText"] = [{"text": PS.HERO_PROMO_LORE[base_name]}]
    files["UnitPromotions"].append(p)
files["UnitPromotions"] += [dict(p) for p in PS.TRAVEL_PROMOTIONS]

# cleansing: only Clerics (and each race's own version) can remove plague and fel
files["Units"].append(copy.deepcopy(PS.CLERIC))
for race, (cname, clore) in PS.CLERICS.items():
    c = copy.deepcopy(PS.CLERIC)
    c.update(name=cname, replaces="Cleric", uniqueTo=race)
    c["uniques"] = [q for q in c["uniques"] if not q.startswith("Unavailable")]
    c["civilopediaText"] = [{"text": clore}, PS.CLERIC["civilopediaText"][1]]
    files["Units"].append(c)
WORKER_FILTER = "Can build [{Land} %s] improvements on tiles" % " ".join("{non-[%s]}" % t for t in PS.CORRUPT_TILES)
for u in files["Units"]:
    if "Can build [Land] improvements on tiles" in u.get("uniques", []):
        u["uniques"] = [WORKER_FILTER if q == "Can build [Land] improvements on tiles" else q for q in u["uniques"]]

# buildings: the Pandaren paths; portals in Mage Towers; Mana
files["Buildings"] += copy.deepcopy(PS.BUILDINGS)
files["TileResources"].append(dict(PS.MANA))
for b in files["Buildings"]:
    if b["name"] == "Mage Tower":
        b["uniques"] = b.get("uniques", []) + [PS.MAGE_TOWER_PORTALS]
    if b["name"] in PS.MANA_SOURCES:
        b["uniques"] = b.get("uniques", []) + ["Provides [%d] [Mana]" % PS.MANA_SOURCES[b["name"]]]
    if b["name"] in PS.MANA_WITH_CRYSTALS:
        b["uniques"] = b.get("uniques", []) + ["Provides [%d] [Mana] <with [Arcane Crystals]>" % PS.MANA_WITH_CRYSTALS[b["name"]]]
    if b["name"] in PS.BUILDING_MANA_COSTS:
        b["uniques"] = b.get("uniques", []) + ["Costs [%d] [Mana]" % PS.BUILDING_MANA_COSTS[b["name"]]]
hero_names = {h[0] for h in PS.HEROES.values()}
for u in files["Units"]:
    cost = PS.MANA_COSTS.get(u["name"]) or (PS.HERO_MANA if u["name"] in hero_names else None)
    if cost:
        u["uniques"] = u.get("uniques", []) + ["Costs [%d] [Mana]" % cost]

# improvements: blight, the Dwarves' Deep Mine, race restrictions
files["TileImprovements"] += copy.deepcopy(PS.IMPROVEMENTS)
imps = {i["name"]: i for i in files["TileImprovements"]}
files["TileImprovements"].append(apply_overrides(copy.deepcopy(imps["Mine"]), PS.DEEP_MINE))
for name, uq in PS.RESTRICT_IMPROVEMENTS:
    imps[name]["uniques"] = imps[name].get("uniques", []) + [uq]
files["Ruins"] += copy.deepcopy(PS.RUINS)

# nations: faction tags, rivalry and play styles
for n in majors:
    tags = PS.TAGS.get(n["name"], [])
    if tags:
        n["uniques"] = [q for q in n["uniques"] if not q.startswith("Comment [Faction:")]
    extra, text = PS.PLAYSTYLE.get(n["name"], ([], None))
    n["uniques"] = tags + [PS.RIVALRY[t] for t in tags if t in PS.RIVALRY] + n["uniques"] + extra
    if n["name"] == "Humans":
        n["uniqueText"] += " Alliance: +10% Strength against the Horde."

# per-race Great Person names: each race's GP takes names from its own list
GP_TAG = re.compile(r"^\[This Unit\] gets a name from the \[(\w+)\] group$")
for u in files["Units"]:
    out = []
    for q in u.get("uniques", []):
        m = GP_TAG.match(q)
        if not m or m.group(1) not in NG.GREAT_PEOPLE:
            out.append(q)
            continue
        kind = m.group(1)
        for race, kinds in RN.RACE_GP.items():
            if kind in kinds:
                out.append("[This Unit] gets a name from the [%s %s] group <for [%s] Civilizations> <hidden from users>" % (race, kind, race))
        out.append(q + " <for [City-States] Civilizations> <hidden from users>")
    if "uniques" in u:
        u["uniques"] = out
for race, kinds in RN.RACE_GP.items():
    for kind, names in kinds.items():
        files["UnitNameGroups"].append({"name": "%s %s" % (race, kind), "unitNames": names})

# ancient ruins and city-state quests in Warcraft terms
for r in files["Ruins"]:
    if r["name"] in TX.RUINS:
        r["notification"] = TX.RUINS[r["name"]]
for q in files["Quests"]:
    if q["name"] in TX.QUESTS:
        q["description"] = TX.QUESTS[q["name"]]

# city-state types (only where the engine doesn't name them) and specialists
def rekey(d, m):
    return {m.get(k, k): v for k, v in d.items()}
for t in files["CityStateTypes"]:
    t["name"] = TX.CS_TYPES.get(t["name"], t["name"])
for n in files["Nations"] + minors:
    if "cityStateType" in n:
        n["cityStateType"] = TX.CS_TYPES.get(n["cityStateType"], n["cityStateType"])
for q in files["Quests"]:
    if "weightForCityStateType" in q:
        q["weightForCityStateType"] = rekey(q["weightForCityStateType"], TX.CS_TYPES)
for sp in files["Specialists"]:
    sp["name"] = TX.SPECIALISTS.get(sp["name"], sp["name"])
SPEC_BR = re.compile(r"\[(%s)\]" % "|".join(TX.SPECIALISTS))
for b in files["Buildings"]:
    if "specialistSlots" in b:
        b["specialistSlots"] = rekey(b["specialistSlots"], TX.SPECIALISTS)
for name in ("Buildings", "Policies", "Beliefs", "Nations", "Techs"):
    def fix(o):
        if isinstance(o, dict):
            if "uniques" in o:
                o["uniques"] = [SPEC_BR.sub(lambda m: "[" + TX.SPECIALISTS[m.group(1)] + "]", q) for q in o["uniques"]]
            for v in o.values(): fix(v)
        elif isinstance(o, list):
            for v in o: fix(v)
    fix(files[name])

# civilopedia lore for everything else
for b in files["Buildings"]:
    add_lore(b, LM.BUILDINGS.get(b["name"]))
for r in files["TileResources"]:
    add_lore(r, LM.RESOURCES.get(r["name"]))
for i in files["TileImprovements"]:
    add_lore(i, LM.IMPROVEMENTS.get(i["name"]))
for b in files["Beliefs"]:
    add_lore(b, LM.BELIEFS.get(b["name"]))
for br in files["Policies"]:
    add_lore(br, LM.BRANCHES.get(br["name"]))
    for p in br["policies"]:
        add_lore(p, LM.POLICIES.get(p["name"]))
PROMO_LVL = re.compile(r" (I|II|III)$")
for p in files["UnitPromotions"]:
    add_lore(p, LM.PROMOTIONS.get(PROMO_LVL.sub("", p["name"])))
missing2 = [x["name"] for k in ("TileResources", "TileImprovements", "Beliefs") for x in files[k] if not x.get("civilopediaText")] + \
           [b["name"] for b in files["Buildings"] if not b.get("civilopediaText")] + \
           [p["name"] for br in files["Policies"] for p in br["policies"] if not p.get("civilopediaText") and not p["name"].endswith("Complete")] + \
           [p["name"] for p in files["UnitPromotions"] if not p.get("civilopediaText")]
print("lore missing (v0.10):", missing2)

# v0.16: original synthesised sounds (tools/wc_sounds.py) replace the modern stock ones
import wc_sounds
for u in files["Units"]:
    if u["name"] in wc_sounds.UNIT_SOUNDS:
        u["attackSound"] = wc_sounds.UNIT_SOUNDS[u["name"]]
_missing_snd = set(wc_sounds.UNIT_SOUNDS) - {u["name"] for u in files["Units"]}
assert not _missing_snd, _missing_snd

# Oct 2026 unit lines (user request): melee without guns, Hunter > Ranger or Rifleman, the Humans' magic line
import wc_lines
wc_lines.apply(files)

# Oct 2026 depth pass: raids, new victories, stealth/auras, fateful choices, hero classes,
# national wonders, openings, ages and guide pages (tools/wc_depth.py)
import wc_depth
wc_depth.apply(files, majors)
# Oct 2026 systems pass: spells, landmarks, politics, barbarians, spies, purchasing, head starts
import wc_systems
wc_systems.apply(files, majors)

# every unit sprite is drawn for the AbsoluteUnits unit set, so games with this mod use it
# whatever unit set the player picked in Options (other sets would show stock art)
files["ModOptions"] = {"isBaseRuleset": True, "unitset": "AbsoluteUnits",
                       "uniques": ["Mod preselects map [Azeroth Huge]"]}

# Nov 2026: the unit roster redesign (twelve buckets, three tiers, one line per faction)
import wc_roster
wc_roster.apply(files)

# v0.18: make each AI favour its own race's unique units (they were rarely built)
_leader_nation = {n["leaderName"]: n["name"] for n in files["Nations"] if n.get("leaderName")}
for p in files["Personalities"]:
    nat = _leader_nation.get(p["name"])
    own = [u["name"] for u in files["Units"] if u.get("uniqueTo") == nat
           and "Unbuildable" not in u.get("uniques", []) and u.get("unitType") not in ("Hero",)
           and "Hero" not in u.get("uniques", [])]   # Faith-only clerics are already Unbuildable
    p.setdefault("uniques", [])
    p["uniques"] += ["[+50]%% weight to [%s] for AI decisions" % u for u in own]
import wc_quotes   # tech quotes in Warcraft voices (content pass, Oct 2026)
print("tech quotes:", wc_quotes.apply(files["Techs"]))
# content pass, balance round 2: science victories came around turn 245. The Titan vessel
# now takes longer to build and the last two eras' research costs more, so the endgame
# armies get time on the field before someone launches.
SS_COST, PROJECT_COST, LATE_TECH = 1300, 1500, {12: 1.1, 13: 1.15, 14: 1.15, 15: 1.3, 16: 1.35, 17: 1.4}
for _u in files["Units"]:
    if "Spaceship part" in _u.get("uniques", []):
        _u["cost"] = SS_COST
for _b in files["Buildings"]:
    if _b["name"] == "Titan Ascension Project":
        _b["cost"] = PROJECT_COST
for _col in files["Techs"]:
    if _col.get("columnNumber") in LATE_TECH and "techCost" in _col:
        _col["techCost"] = int(round(_col["techCost"] * LATE_TECH[_col["columnNumber"]], -1))
print("late-game pacing: Titan vessel parts", SS_COST, "| project", PROJECT_COST, "| late tech costs", LATE_TECH)
import wc_depth as _wcd   # Nov 2026: the shared unit rules ride on one free promotion (phone memory)
_wcd.finish_wayfarer(files)
import re as _re
for _u in files["Units"]:   # faction lock-outs are rules, not reading matter: keep them out of unit descriptions
    if _u.get("uniques"):
        _u["uniques"] = [q + " <hidden from users>" if _re.fullmatch(r"Unavailable <for \[[^\]]*\] Civilizations>", q) else q
                         for q in _u["uniques"]]
for name, data in files.items():
    ljson.dump(data, os.path.join(J, name + ".json"))

# ------------------------------------------------------------ 6. tileset layering rules
MODERN_ERAS = ("Industrial era", "Modern era", "Atomic era", "Information era", "Future era")

def rename_leaf(leaf):
    """Rename an image name like "Truffles+Camp-Pillaged" token by token."""
    def one(tok):
        for old, new in R.ALL.items():
            if tok == old or tok.startswith(old + "-"):
                return new + tok[len(old):]
        return tok
    out = "+".join(one(t) for t in leaf.split("+"))
    for old, new in R.ERAS.items():   # era-specific variants, e.g. "Great Artist-Industrial era"
        out = out.replace("-" + old, "-" + new)
    return out

# tileset layering rules for renamed things
TS = os.path.join(SRC, "jsons", "TileSets")
os.makedirs(os.path.join(J, "TileSets"), exist_ok=True)
for f in os.listdir(TS):
    cfg = ljson.load(os.path.join(TS, f))
    extra = {}
    for key, layers in cfg.get("ruleVariants", {}).items():
        toks = key.split("+")
        if any(t in R.ALL for t in toks):
            # layer images are renamed token by token too, so our own art is used
            extra["+".join(R.ALL.get(t, t) for t in toks)] = [rename_leaf(l) for l in layers]
        if "Mine" in toks:      # the Dwarves' Deep Mine looks like a Mine
            extra["+".join("Deep Mine" if t == "Mine" else R.ALL.get(t, t) for t in toks)] = [rename_leaf(l) for l in layers]
    if extra:
        ljson.dump({"ruleVariants": extra}, os.path.join(J, "TileSets", f))

if os.environ.get("WC_JSON_ONLY"):          # quick rules-only build for testing (no art)
    sys.exit(0)

# ------------------------------------------------------------ 7. re-key Unciv's art under the new names
IMG = os.path.join(OUT, "Images")
atlases = [Atlas(os.path.join(SRC, f)) for f in os.listdir(SRC) if f.endswith(".atlas")]
count = 0
for a in atlases:
    for region in a.regions:
        folder, _, leaf = region.rpartition("/")
        if folder not in R.IMAGE_FOLDERS:
            continue
        # map tiles keep their pre-industrial look in every era (no bunkers or glass towers)
        if folder.endswith("/Tiles") and any(e in leaf for e in MODERN_ERAS):
            continue
        newleaf = rename_leaf(leaf)
        if folder.endswith("/Tiles") and (leaf == "Mine" or leaf.startswith("Mine-")):
            path = os.path.join(IMG, folder, "Deep " + leaf + ".png")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            a.crop(region).save(path)
        if newleaf != leaf:
            path = os.path.join(IMG, folder, newleaf + ".png")
            if not os.path.exists(path):
                os.makedirs(os.path.dirname(path), exist_ok=True)
                a.crop(region).save(path)
                count += 1
print("re-keyed images:", count)

# ------------------------------------------------------------ 8. original Warcraft art
icons.write_all(IMG)
import icon_set
print("warcraft icons:", icon_set.write_all(IMG))
import air_icons   # Oct 2026: lore icons for the 15 flying units (replace the generic ones)
print("flying unit icons:", air_icons.write_all(IMG))
print("depth pass icons:", wc_depth.write_icons(IMG))
print("systems pass icons:", wc_systems.write_icons(IMG))
print("unit line icons:", wc_lines.write_icons(IMG))

# Icons for techs, buildings and policies in their own pack so "game" stays one page.
for _f in ("TechIcons", "BuildingIcons", "PolicyIcons", "UnitPromotionIcons"):   # promotions: Oct 2026 spells
    shutil.move(os.path.join(IMG, _f), os.path.join(OUT, "Images.WarcraftIcons", _f))
import tech_icons   # Nov 2026: pixel-art tech emblems replace the composed symbols
tech_icons.write_all(os.path.join(OUT, "Images.WarcraftIcons", "TechIcons"))
import building_icons   # Nov 2026: building icons in the same hand
building_icons.write_all(os.path.join(OUT, "Images.WarcraftIcons", "BuildingIcons"))
import misc_icons   # Nov 2026: policy, branch and promotion icons
misc_icons.write_all(OUT)
import resource_icons   # Nov 2026: coloured resource and improvement icons
resource_icons.write_all(OUT)
# Map art (unit sprites, tiles) goes in its own texture pack so nothing spills into a 2nd page.
shutil.move(os.path.join(IMG, "TileSets"), os.path.join(OUT, "Images.WarcraftMap", "TileSets"))
# Warcraft replacements for the modern-era unit sprites (every civ)
_lu = Atlas(os.path.join(SRC, "AbsoluteUnits.atlas"))
for src in late_units.SOURCES:
    for suf, im in zip(("", "-1", "-2"), late_units.source_layers(_lu, src)):
        path = os.path.join(OUT, "Images.WarcraftMap", late_units.P, R.ALL.get(src, src) + suf + ".png")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im.save(path)
print("late-era sprites:", len(late_units.SOURCES))
# Race-specific versions of every person unit ("Swordsman-Orcs" ...), in their own texture pack
n = race_sprites.write_all(Atlas(os.path.join(SRC, "AbsoluteUnits.atlas")),
                           os.path.join(OUT, "Images.RaceUnits"), R.ALL, R.ERAS)
print("race sprites:", n)
n = human_sprites.write_all(os.path.join(SRC, "AbsoluteUnits.atlas"), os.path.join(OUT, "Images.WarcraftMap"),
                            os.path.join(OUT, "Images.RaceUnits"), R.ALL, R.ERAS)
print("human sprites:", n)
# Barbarian raiders: murlocs, gnolls and the Defias Brotherhood ("<Unit>-Barbarians")
n = race_sprites.write_barbarians(_lu, os.path.join(OUT, "Images.WarcraftMap"), R.ALL)
print("barbarian sprites:", n)
n = RU.write_all(_lu, os.path.join(OUT, "Images.WarcraftMap"))
print("race unique-unit sprites:", n)
for name, fn in legion.SPRITES.items():
    for suf, im in zip(("", "-1", "-2"), fn()):
        path = os.path.join(OUT, "Images.WarcraftMap", late_units.P, name + suf + ".png")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im.save(path)
# Oct 2026 unit lines: move each old sprite to the unit that now carries its weapon, and give the new
# units a canvas (the pixel-art steps below redraw them all)
print("unit line sprites moved:", wc_lines.rename_art([os.path.join(OUT, "Images.RaceUnits"), os.path.join(OUT, "Images.WarcraftMap")], _lu))
# Painted-style Human and Orc sprites (closer to the Warcraft look); drawn last so they win
import wc_style_units
n = wc_style_units.write_all([os.path.join(OUT, "Images.RaceUnits"), os.path.join(OUT, "Images.WarcraftMap")])
print("painted Human/Orc sprites:", n)
import wc_style_more
n = wc_style_more.write_all([os.path.join(OUT, "Images.RaceUnits"), os.path.join(OUT, "Images.WarcraftMap")])
print("painted Human/Orc sprites (rest of the roster):", n)
# The other 16 races in the same pixel-art style (race bodies, faces, gear and mounts)
import wc_style_races
n = wc_style_races.write_all([os.path.join(OUT, "Images.RaceUnits"), os.path.join(OUT, "Images.WarcraftMap")])
print("pixel-art race sprites:", n)
import unit_art, unit_art_humans, unit_art_machines   # trial: hand-placed pixel sprites (Human units, ships, machines), drawn straight on the art-pixel grid
print("hand-placed unit sprites (trial):", unit_art.write_all([os.path.join(OUT, "Images.RaceUnits"), os.path.join(OUT, "Images.WarcraftMap")]))
import unit_icons   # Nov 2026: unit icons cut crisply from the finished sprites
print("unit icons:", unit_icons.write_all(OUT))
import boss_art   # Oct 2026 depth pass: the eight raid bosses
print("raid boss sprites:", boss_art.write_all(os.path.join(OUT, "Images.WarcraftMap")))
import boss_sprites   # Nov 2026: raid bosses redrawn in the roster's pixel style
print("raid boss sprites (new):", boss_sprites.write_all(os.path.join(OUT, "Images.WarcraftMap")))
import barbarian_art   # Oct 2026 systems pass: themed barbarians
print("barbarian sprites:", barbarian_art.write_all(os.path.join(OUT, "Images.WarcraftMap"),
                                                    [os.path.join(OUT, "Images.RaceUnits"), os.path.join(OUT, "Images.WarcraftMap")],
                                                    Atlas(os.path.join(SRC, "AbsoluteUnits.atlas"))))
# Warcraft terrain features and landmarks (overrides re-keyed real-world wonder art)
n = tiles_art.write_all(Atlas(os.path.join(SRC, "Tilesets.atlas")), os.path.join(OUT, "Images.WarcraftMap"))
print("tile art:", n)
import tile_art_humans   # trial: hand-placed Human city centers and improvements (swapped into citycenters / improvement_art)
n = citycenters.write_all(os.path.join(OUT, "Images.WarcraftMap"), R.ERAS, [x["name"] for x in F.NATIONS],
                          [c[0] for c in F.CITY_STATES])
print("city centers:", n)
# v0.15: race ships, hunting camps and forts
import race_works as RW
_roster_names = {u["name"] for u in files["Units"]}
for name, ls in RW.ship_sprites(_lu).items():
    for suf, im in zip(("", "-1", "-2"), ls):
        path = os.path.join(OUT, "Images.RaceUnits", RW.P_UNITS, name + suf + ".png")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path) and name.split("-")[0] in _roster_names:   # the roster's own ship art wins over the old race ships
            continue
        im.save(path)
print("race ships:", (len(RW.SHIPS) + len(RW.STEAM_SHIPS)) * len(RW.SHIP_STYLE))
import classic_ships   # Nov 2026: the user prefers the angled wooden sailing ships for every faction
_ships = classic_ships.apply(os.path.join(OUT, "Images.RaceUnits", RW.P_UNITS))
print("classic ships:", len(_ships), "icons:", unit_icons.write_all(OUT, only=_ships))
with open(os.path.join(J, "TileSets", "HexaRealm.json")) as f:
    _rv = json.load(f).get("ruleVariants", {})
n = RW.write_tiles(os.path.join(OUT, "Images.WarcraftMap"), Atlas(os.path.join(SRC, "Tilesets.atlas")),
                   [x["name"] for x in F.NATIONS], [c[0] for c in F.CITY_STATES], R.ALL, _rv)
print("race camps and forts:", n)
import race_improvements
n = race_improvements.write_tiles(os.path.join(OUT, "Images.WarcraftMap"), [x["name"] for x in F.NATIONS],
                                  [c[0] for c in F.CITY_STATES], Atlas(os.path.join(SRC, "Tilesets.atlas")), R.ALL)
print("race farms, mines, lumber mills, trading posts, pastures, plantations, quarries, fishing boats:", n)
import fh_improvements   # content pass: the same race improvements for the FantasyHex tile set
print("FantasyHex race improvements:", fh_improvements.write_all(os.path.join(OUT, "Images.WarcraftMap"),
                                                                 [x["name"] for x in F.NATIONS]))
print("English text for built-in messages:", wc_endings.write_english(J))
print("original attack sounds:", wc_sounds.write_all(os.path.join(OUT, "sounds")))
# no art for the removed submarines and nuclear weapons (renamed stock sprites, icons, promotion icons)
_dead = tuple(sorted(SUBS | NUKES | _nuke_types | {p.rsplit(" ", 1)[0] for p in _sub_promos}))
_live = tuple(sorted(u["name"] for u in files["Units"] if u["name"].startswith(_dead)))
_n = 0
for root, _, fs in os.walk(OUT):
    for fn in fs:
        if fn.endswith(".png") and fn.startswith(_dead) and not fn.startswith(_live):   # "Mana Bomb" must not take the Mana Bomb Launcher with it
            os.remove(os.path.join(root, fn)); _n += 1
print("submarine and nuclear images dropped:", _n)
with open(os.path.join(OUT, "Images.RaceUnits", "TexturePacker.settings"), "w") as f:
    # thin padding: these are ~2,000 small pixel-art frames, so the default 8px wastes pages
    f.write(json.dumps({"fast": True, "combineSubdirectories": True, "maxWidth": 2048,
                        "maxHeight": 2048, "paddingX": 2, "paddingY": 2, "duplicatePadding": True,
                        "filterMin": "MipMapLinearLinear", "filterMag": "MipMapLinearLinear"}, indent=1))
shutil.copy(os.path.join(os.path.dirname(__file__), "README.md"), OUT)
def _re_mood(m):
    import re
    return re.compile(rf"(^|[\s_\-(\[]){m}([\s_\-)\]]|$)", re.I)


# music: royalty-free fantasy tracks played for every faction (Ambient/Peace/Menu moods)
MUSIC = os.path.join(os.path.dirname(__file__), "music")
if not os.path.isdir(MUSIC):          # in the repo, the tracks live at the root, not in tools/
    MUSIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "music")
if os.path.isdir(MUSIC):
    shutil.copytree(MUSIC, os.path.join(OUT, "music"), dirs_exist_ok=True)
    # faction music slots: a track dropped in music/factions/<Nation>/ is renamed to
    # "<Nation> - <title> - <Mood>" so Unciv plays it for that nation (the file name must start
    # with the nation's name and end with the mood). The mood is read from the file name;
    # a track with no mood word in its name becomes that nation's Theme.
    MOODS = ("Theme", "Peace", "War", "Golden", "Ambient", "Victory", "Defeat")
    fdir = os.path.join(OUT, "music", "factions")
    if os.path.isdir(fdir):
        nation_names = {n["name"]: n["name"] for n in files["Nations"]}
        nation_names.update({n.lower(): n for n in list(nation_names)})
        for folder in sorted(os.listdir(fdir)):
            src = os.path.join(fdir, folder)
            if not os.path.isdir(src):
                continue
            nation = nation_names.get(folder) or nation_names.get(folder.lower())
            if not nation:
                print(f"music: WARNING folder factions/{folder} matches no nation; its tracks are skipped")
                continue
            for name in sorted(os.listdir(src)):
                stem, ext = os.path.splitext(name)
                if ext.lower() not in (".mp3", ".ogg", ".m4a"):
                    continue
                mood = next((m for m in MOODS if _re_mood(m).search(stem)), "Theme")
                title = _re_mood(mood).sub("", stem).strip(" -_") or "Track"
                dest = f"{nation} - {title} - {mood}{ext.lower()}"
                shutil.copy(os.path.join(src, name), os.path.join(OUT, "music", dest))
                print(f"music: factions/{folder}/{name} -> {dest}")
        shutil.rmtree(fdir)
    print("music tracks:", len([n for n in os.listdir(os.path.join(OUT, "music")) if not n.endswith(".md")]))
    # keep every track at a gentle background level (about -23 LUFS), so tracks added later
    # are no louder than the rest; tracks already at that level are left untouched
    import subprocess, re as _re
    MUSIC_LUFS = -23.0
    if shutil.which("ffmpeg"):
        for name in sorted(os.listdir(os.path.join(OUT, "music"))):
            path = os.path.join(OUT, "music", name)
            ext = os.path.splitext(name)[1].lower()
            if ext not in (".mp3", ".ogg"):
                continue
            log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af",
                                  "loudnorm=print_format=summary", "-f", "null", "-"],
                                 capture_output=True, text=True).stderr
            m = _re.search(r"Input Integrated:\s*(-?[\d.]+) LUFS", log)
            if not m or float(m.group(1)) <= MUSIC_LUFS + 1.0:
                continue
            gain = MUSIC_LUFS - float(m.group(1))
            br = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                                 "stream=bit_rate", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
            codec = ["-c:a", "libmp3lame"] if ext == ".mp3" else ["-c:a", "libvorbis"]
            tmp = path + ".tmp" + ext
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", path, "-af", f"volume={gain:.1f}dB",
                            *codec, "-b:a", br if br.isdigit() else "128000", "-map_metadata", "0", tmp], check=True)
            os.replace(tmp, path)
            print(f"music: {name} lowered by {-gain:.1f} dB to about {MUSIC_LUFS:.0f} LUFS")
print("nations:", len(majors), "city-states:", len(minors), "units:", len(files["Units"]),
      "buildings:", len(files["Buildings"]))
