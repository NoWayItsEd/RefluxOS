"""Colour themes and layouts for RefluxOS Home, chosen in Settings > Look."""
import json
import os

CONFIG = os.path.expanduser("~/.config/refluxos/home.json")

# name: (first accent, second accent, background, cards)
THEMES = [
    ("Reflux", (150, 84, 255), (238, 86, 196), (16, 14, 26), (34, 30, 52)),
    ("Ocean", (40, 110, 240), (30, 180, 210), (10, 16, 28), (24, 36, 58)),
    ("Ember", (240, 110, 40), (225, 55, 75), (24, 14, 12), (52, 32, 28)),
    ("Forest", (30, 150, 100), (90, 180, 80), (12, 20, 16), (26, 44, 36)),
    ("Crimson", (190, 35, 70), (245, 85, 110), (22, 12, 16), (50, 28, 36)),
    ("Steel", (95, 102, 125), (150, 158, 182), (14, 14, 17), (36, 37, 44)),
]
LAYOUTS = [("games", "Games first"), ("watch", "Watch first"), ("gamesonly", "Games only")]


def _config():
    try:
        with open(CONFIG, encoding="utf-8") as f:
            config = json.load(f)
        return config if isinstance(config, dict) else {}
    except (OSError, ValueError):
        return {}


def names():
    return [theme[0] for theme in THEMES]


def current():
    """The chosen colours: {name, a, b, bg, card}."""
    wanted = os.environ.get("REFLUXOS_HOME_THEME") or _config().get("theme")
    for name, a, b, bg, card in THEMES:
        if name == wanted:
            break
    else:
        name, a, b, bg, card = THEMES[0]
    return {"name": name, "a": a, "b": b, "bg": bg, "card": card}


def layout():
    wanted = os.environ.get("REFLUXOS_HOME_LAYOUT") or _config().get("layout")
    return wanted if wanted in dict(LAYOUTS) else "games"
