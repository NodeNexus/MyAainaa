"""Picks clothes from the catalogue for an occasion, a budget, and the colours and garments someone likes."""

import json
import re
from pathlib import Path

CATALOGUE = Path(__file__).parent / "data" / "catalogue.json"

# Which part of the catalogue suits each occasion
OCCASIONS = {
    "wedding": ("wedding",),
    "festival": ("festive",),
    "pooja": ("festive",),
    "office": ("office",),
    "college": ("casual",),
    "everyday": ("casual",),
}

# The shops name colours in many ways. The first word is the colour the visitor picks.
COLOURS = {
    "red": ("red",),
    "maroon": ("maroon", "wine"),
    "pink": ("pink", "rani", "peach"),
    "orange": ("orange", "rust"),
    "yellow": ("yellow", "mustard"),
    "gold": ("gold", "champagne"),
    "green": ("green", "olive", "emerald"),
    "blue": ("blue", "navy", "teal"),
    "purple": ("purple", "lavender"),
    "white": ("white", "ivory", "cream"),
    "beige": ("beige", "khaki", "fawn"),
    "black": ("black",),
    "grey": ("grey", "gray"),
}

# Checked in this order: a "kurta set" is a kurta, a "T-shirt" is not a shirt
GARMENTS = {
    "saree": ("saree", "sarees"),
    "lehenga": ("lehenga",),
    "kurta": ("kurta", "kurtas", "kurti"),
    "suit": ("suit", "sherwani"),
    "t-shirt": ("t-shirt", "tshirts", "tee"),
    "trousers": ("trousers", "jeans", "joggers", "pant", "pants"),
    "shirt": ("shirt",),
    "top": ("top",),
}

SORTS = {
    "match": lambda item: (-item["score"], item["price"]),
    "price": lambda item: item["price"],
    "rating": lambda item: (-item["rating"], item["price"]),
    "delivery": lambda item: (item["days"], item["price"]),
}


def load_catalogue(path=CATALOGUE):
    items = json.loads(Path(path).read_text(encoding="utf-8"))
    for item in items:
        words = set(re.findall(r"[a-z][a-z-]*", item["name"].lower()))
        item["colours"] = [colour for colour, names in COLOURS.items() if words & set(names)]
        item["garment"] = next((garment for garment, names in GARMENTS.items() if words & set(names)), "other")
    return items


def recommend(items, wearer, occasion, budget, colours=(), garments=(), sort="match"):
    """Returns the matching items with a score and the reasons for it, and whether anything was within the budget."""
    found = []
    for item in items:
        if item["for"] != wearer or item["occasion"] not in OCCASIONS[occasion]:
            continue
        score, reasons = 0, []
        over = item["price"] - budget
        if over <= 0:
            score += 50
            reasons.append("Within your budget")
        else:
            score += round(50 * max(0, 1 - over / budget))
            reasons.append(f"₹{over:,} over your budget")
        liked = [colour for colour in item["colours"] if colour in colours]
        if liked:
            score += 30
            reasons.append(f"Comes in {liked[0]}")
        if item["garment"] in garments:
            score += 20
            reasons.append(f"A {item['garment']}" if item["garment"] != "trousers" else "Trousers")
        found.append({**item, "score": score, "reasons": reasons})

    affordable = [item for item in found if item["price"] <= budget]
    # If nothing fits, show the few that come closest rather than an empty page
    chosen = affordable or sorted(found, key=lambda item: item["price"])[:4]
    return sorted(chosen, key=SORTS[sort]), bool(affordable)


def search(items, text, wearer=None):
    """Items that match every word, by name, shop, colour, garment or occasion."""
    words = text.lower().split()
    if not words:
        return []

    def matches(item):
        about = " ".join([item["name"], item["shop"], item["garment"], item["occasion"], *item["colours"]]).lower()
        return all(word in about for word in words)

    return [item for item in items if (wearer in (None, item["for"])) and matches(item)]
