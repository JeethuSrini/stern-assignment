#!/usr/bin/env python3
"""Brand + product-feature detection for shopping AI responses.
Mirrors the heuristic detectors in ai_shopping_study.py, with no third-party
imports so the Task 3 scripts stay self-contained.
"""
import re

# ---------------------------------------------------------------------------
# Curated brand dictionary across the product categories the prompts cover.
# Heuristic, word-boundary, case-insensitive. Multi-word brands supported.
# ---------------------------------------------------------------------------
BRANDS = [
    # Laptops / computing
    "Apple", "MacBook", "Dell", "HP", "Lenovo", "ThinkPad", "Asus", "Acer",
    "Microsoft", "Surface", "Razer", "MSI", "Chromebook", "Google", "Framework",
    # Phones
    "iPhone", "Samsung", "Galaxy", "Pixel", "OnePlus", "Xiaomi", "Motorola", "Sony",
    # Robot vacuums
    "Roomba", "iRobot", "Roborock", "Eufy", "Shark", "Ecovacs", "Deebot",
    "Dyson", "Neato", "Wyze", "Tineco",
    # Air fryers
    "Ninja", "Cosori", "Instant Pot", "Instant", "Philips", "Cuisinart",
    "Dash", "Chefman", "Gourmia", "Breville", "Typhur",
    # Running shoes
    "Nike", "Adidas", "Brooks", "Hoka", "ASICS", "New Balance", "Saucony",
    "Mizuno", "On Running", "Altra", "Skechers",
    # TVs
    "LG", "TCL", "Hisense", "Vizio", "Roku", "Panasonic", "Sony",
    # Laundry detergent
    "Tide", "Persil", "Gain", "Seventh Generation", "Method", "Dropps",
    "Ecover", "Arm & Hammer", "Charlie's Soap", "Branch Basics", "Molly's Suds",
    "Dr. Bronner", "Blueland", "Earth Breeze", "Nellie's", "Puracy",
    # Sodas
    "Olipop", "Poppi", "Coca-Cola", "Coke", "Pepsi", "Spindrift",
    "Culture Pop", "Health-Ade", "Simply Pop",
    # Mattresses
    "Casper", "Purple", "Tempur-Pedic", "Tempurpedic", "Tempur", "Saatva",
    "Nectar", "Leesa", "Tuft & Needle", "Avocado", "DreamCloud", "Helix",
    "Sealy", "Serta", "WinkBed", "Bear", "Brooklyn Bedding",
    # Gardening
    "Fiskars", "Burpee", "Gardena", "Felco",
]
_BRAND_OVERRIDES = {
    "Apple": re.compile(
        r"(?<![\w-])Apple(?![\w-])(?!\s+(?:cider|juice|sauce|pie|picking|tree))",
        re.IGNORECASE),
}
_BRAND_PATTERNS = [
    (b, _BRAND_OVERRIDES.get(
        b, re.compile(r"(?<![\w-])" + re.escape(b) + r"(?![\w-])", re.IGNORECASE)))
    for b in sorted(set(BRANDS), key=len, reverse=True)
]

# ---------------------------------------------------------------------------
# Product-feature dictionary. The six named features (price, size, battery
# life, material, rating, warranty) plus category-relevant extras.
# ---------------------------------------------------------------------------
FEATURE_KEYWORDS = {
    "price": [r"\bprice", r"\bcost", r"\baffordab", r"\bbudget", r"\bcheap",
              r"\bexpensive", r"\bvalue\b", r"\$\d"],
    "size": [r"\bsize", r"\bdimension", r"\binch", r"\bcapacity", r"\bquart",
             r"\bliter", r"\bweight", r"\blightweight", r"\bcompact"],
    "battery life": [r"\bbattery"],
    "material": [r"\bmaterial", r"\bfabric", r"\bcotton", r"\bfoam", r"\blatex",
                 r"\bstainless steel", r"\bleather", r"\bmesh", r"\bcoil"],
    "rating": [r"\brating", r"\breview", r"\bstar(s| rating)", r"\brated\b"],
    "warranty": [r"\bwarranty", r"\bguarantee", r"\btrial period",
                 r"\breturn policy", r"\bsleep trial"],
    "display": [r"\bscreen", r"\bdisplay", r"\bresolution", r"\brefresh rate",
                r"\bOLED", r"\bQLED", r"\bHDR", r"\b4K\b"],
    "performance": [r"\bperformance", r"\bprocessor", r"\bRAM\b", r"\bspeed",
                    r"\bsuction"],
    "comfort": [r"\bcomfort", r"\bsupport", r"\bcushion", r"\barch support"],
    "camera": [r"\bcamera", r"\bmegapixel", r"\blens", r"\bzoom"],
    "sustainability": [r"\bsustainab", r"\beco", r"\bbiodegradab", r"\bnon-toxic",
                       r"\bingredient", r"\bplant-based", r"\bplastic-free"],
    "health": [r"\bsugar", r"\bcalorie", r"\bprebiotic", r"\bfiber",
               r"\bhealth", r"\bnutrition"],
}
_FEATURE_PATTERNS = {
    feat: [re.compile(p, re.IGNORECASE) for p in pats]
    for feat, pats in FEATURE_KEYWORDS.items()
}


def count_words(text: str) -> int:
    return len(text.split())


def find_brands(text: str):
    found = [b for b, pat in _BRAND_PATTERNS if pat.search(text)]
    return sorted(set(found))


def find_features(text: str):
    found = [feat for feat, pats in _FEATURE_PATTERNS.items()
             if any(p.search(text) for p in pats)]
    return sorted(set(found))
