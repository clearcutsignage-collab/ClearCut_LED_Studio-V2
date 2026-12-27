import json
from presets import fire as f, indoor as i, border as b
PRESETS = {
 "Realistic Fire Flicker": f.flicker, "Warm Forge Pulse": f.forge, "Ember Chase": f.embers,
 "Soft Breathing Warm White": i.breathe, "Aurora Gradient": i.aurora, "Velvet Gold Sweep": i.velvet,
 "Slow Neon Wave": i.neon, "Candlelight Glow": i.candle,
 "Comet Chase": b.chase, "Wipe Reveal": b.wipe, "Police/Strobe Accent": b.strobe,
 "Rainbow Runner": b.rainbow, "Meteor Trail": b.meteor, "Dual Wave": b.dual_wave}

def clip(preset="Comet Chase", start=0.0, duration=0.0, **kw):
    return dict(preset=preset, start=start, duration=duration, speed=1.0,
                brightness=1.0, gamma=2.2, offset=0.0, media="") | kw

from presets import extra as x
PRESETS |= {"Ember Drift": x.drift, "Lava Wipe": x.lava, "Soft Gold Sheen": x.sheen,
            "Pastel Aurora": x.pastel, "Edge Wipe-to-Fill": x.wipefill, "Dual Runner": x.dual}
CATEGORIES = {
 "Fire & Ember": ["Realistic Fire Flicker", "Ember Drift", "Warm Forge Pulse", "Lava Wipe", "Ember Chase"],
 "Indoor / Inner Body": ["Soft Breathing Warm White", "Soft Gold Sheen", "Pastel Aurora", "Candlelight Glow",
                         "Slow Neon Wave", "Aurora Gradient", "Velvet Gold Sweep"],
 "Border / Outer": ["Comet Chase", "Edge Wipe-to-Fill", "Dual Runner", "Rainbow Runner", "Meteor Trail",
                    "Police/Strobe Accent", "Wipe Reveal", "Dual Wave"]}

# combos: [Port 1 track, Port 2 track]
COMBOS = {
 "Fire Inner + Gold Border Chase": [[clip("Comet Chase")], [clip("Realistic Fire Flicker")]],
 "Wipe Reveal to Dual Wave": [[clip("Wipe Reveal", 0, 4), clip("Dual Wave", 4)],
                              [clip("Wipe Reveal", 3, 4), clip("Dual Wave", 7)]],
 "Indoor Luxury Pulse": [[clip("Velvet Gold Sweep")], [clip("Soft Breathing Warm White")]]}

def save_preset(path, c): json.dump(c, open(path, "w"), indent=2)
def load_preset(path): return clip() | json.load(open(path))

from presets.pack import GROUPS
for _name, _group in GROUPS.items():
    PRESETS |= _group
    CATEGORIES[_name] = list(_group)

from presets.library2 import EXTRA, BASIC_NAMES
PRESETS |= EXTRA
CATEGORIES["Basic Extras"] = list(EXTRA)
BASIC = [n for n in PRESETS if n in BASIC_NAMES or n.endswith((" Solid", " Breathe"))]
ADVANCE = [n for n in PRESETS if n not in BASIC]
