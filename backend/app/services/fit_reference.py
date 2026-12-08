"""Fit reference data: what each fit means, and the ease model behind it.

Two different things live here on purpose:

1. **Editorial content** — plain-language explanations of the eight fit types
   shown in the Fit Guide.
2. **The ease model** — configurable starting heuristics describing how much
   room (ease) each fit normally leaves over the body measurements.

The ease bands are *initial heuristics*, not universal fashion standards.
Brands use the same words for different cuts, which is exactly the problem
FitMatch exists to solve: the engine always compares a garment's stated
measurements to the user's body, and uses these bands only to translate
centimetres into "does this feel slim or relaxed?".
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FitBand:
    """A tolerance band: full score between ``lo`` and ``hi``, best at ``ideal``."""

    lo: float
    ideal: float
    hi: float

    def as_dict(self) -> dict[str, float]:
        return {"lo": round(self.lo, 1), "ideal": round(self.ideal, 1), "hi": round(self.hi, 1)}


FIT_KEYS: tuple[str, ...] = (
    "skinny",
    "slim",
    "athletic",
    "regular",
    "straight",
    "relaxed",
    "boxy",
    "oversized",
)

FIT_LABELS: dict[str, str] = {
    "skinny": "Skinny Fit",
    "slim": "Slim Fit",
    "athletic": "Athletic Fit",
    "regular": "Regular Fit",
    "straight": "Straight Fit",
    "relaxed": "Relaxed Fit",
    "boxy": "Boxy Fit",
    "oversized": "Oversized Fit",
}

#: Adjacent fits — "close enough" when comparing a preference to a label.
FIT_ADJACENCY: dict[str, tuple[str, ...]] = {
    "skinny": ("slim",),
    "slim": ("skinny", "athletic"),
    "athletic": ("slim", "regular"),
    "regular": ("athletic", "straight", "relaxed"),
    "straight": ("regular", "relaxed"),
    "relaxed": ("regular", "straight", "boxy", "oversized"),
    "boxy": ("relaxed", "oversized"),
    "oversized": ("relaxed", "boxy"),
}

# --------------------------------------------------------------------------- #
# Ease model (centimetres, men's tops)
# --------------------------------------------------------------------------- #
#: Chest circumference ease: finished garment chest minus body chest.
CHEST_EASE: dict[str, FitBand] = {
    "skinny": FitBand(0, 3, 7),
    "slim": FitBand(3, 6, 10),
    "athletic": FitBand(7, 11, 16),
    "regular": FitBand(9, 13, 18),
    "straight": FitBand(10, 14, 19),
    "relaxed": FitBand(15, 20, 26),
    "boxy": FitBand(17, 22, 28),
    "oversized": FitBand(22, 28, 36),
}

#: Waist circumference ease. Athletic and skinny taper in at the waist.
WAIST_EASE: dict[str, FitBand] = {
    "skinny": FitBand(-2, 1, 4),
    "slim": FitBand(0, 3, 7),
    "athletic": FitBand(-2, 1, 5),
    "regular": FitBand(3, 7, 12),
    "straight": FitBand(4, 8, 13),
    "relaxed": FitBand(9, 14, 20),
    "boxy": FitBand(10, 15, 21),
    "oversized": FitBand(15, 21, 28),
}

#: Shoulder ease: garment shoulder width minus body shoulder width (flat).
SHOULDER_EASE: dict[str, FitBand] = {
    "skinny": FitBand(-1.5, 0, 1.5),
    "slim": FitBand(-1, 0.5, 2.5),
    "athletic": FitBand(1, 2.5, 5),
    "regular": FitBand(1, 2.5, 4.5),
    "straight": FitBand(1, 3, 5),
    "relaxed": FitBand(3, 5, 7.5),
    "boxy": FitBand(4, 6.5, 9),
    "oversized": FitBand(6, 9, 12),
}

#: Heavier garments are cut with more room by design.
CATEGORY_EASE_OFFSET: dict[str, float] = {
    "t-shirts": 0.0,
    "casual-shirts": 1.0,
    "formal-shirts": -1.0,
    "hoodies": 5.0,
    "sweatshirts": 4.0,
}

#: Expected body-to-hem length as a fraction of height, per category.
CATEGORY_LENGTH_FACTOR: dict[str, float] = {
    "t-shirts": 0.405,
    "casual-shirts": 0.435,
    "formal-shirts": 0.430,
    "hoodies": 0.445,
    "sweatshirts": 0.440,
}

#: Length a fit adds or removes relative to that expectation.
LENGTH_FIT_OFFSET: dict[str, float] = {
    "skinny": -2.0,
    "slim": -1.5,
    "athletic": -0.5,
    "regular": 0.0,
    "straight": 0.5,
    "boxy": -2.0,
    "relaxed": 2.0,
    "oversized": 3.0,
}

#: Weighted scoring model. Weights differ by category because, for example,
#: a hoodie's length and chest matter more than its waist.
CATEGORY_WEIGHTS: dict[str, dict[str, float]] = {
    "t-shirts": {"chest": 0.35, "shoulder": 0.25, "waist": 0.15, "length": 0.15, "fit": 0.10},
    "casual-shirts": {"chest": 0.30, "shoulder": 0.25, "waist": 0.20, "length": 0.15, "fit": 0.10},
    "formal-shirts": {"chest": 0.30, "shoulder": 0.28, "waist": 0.22, "length": 0.12, "fit": 0.08},
    "hoodies": {"chest": 0.34, "shoulder": 0.20, "waist": 0.11, "length": 0.20, "fit": 0.15},
    "sweatshirts": {"chest": 0.34, "shoulder": 0.22, "waist": 0.11, "length": 0.18, "fit": 0.15},
}
DEFAULT_WEIGHTS: dict[str, float] = CATEGORY_WEIGHTS["t-shirts"]

#: How much a stored recommendation is nudged by the size a user already wears
#: comfortably at the same brand. Deliberately small — reference data, not proof.
PRIOR_BONUS: dict[str, float] = {
    "perfect": 0.030,
    "comfortable": 0.030,
    "slightly_tight": 0.015,
    "slightly_loose": 0.015,
    "tight": 0.0,
    "loose": 0.0,
}

FIT_EXPERIENCE_OPTIONS: tuple[str, ...] = (
    "perfect",
    "comfortable",
    "slightly_tight",
    "tight",
    "slightly_loose",
    "loose",
)


def fit_label(key: str | None) -> str:
    if not key:
        return "Unspecified fit"
    return FIT_LABELS.get(key, key.replace("_", " ").title())


def normalise_fit_key(value: str | None) -> str:
    """Accept ``"regular"``, ``"Regular"``, ``"regular fit"`` → ``"regular"``."""
    if not value:
        return "regular"
    cleaned = value.strip().lower().replace("-", " ").replace("_", " ")
    if cleaned.endswith(" fit"):
        cleaned = cleaned[:-4]
    cleaned = cleaned.strip()
    return cleaned if cleaned in FIT_LABELS else "regular"


def fit_distance(a: str | None, b: str | None) -> int:
    """Shortest number of hops between two fit labels (0 = identical)."""
    start, goal = normalise_fit_key(a), normalise_fit_key(b)
    if start == goal:
        return 0
    seen = {start}
    frontier = [start]
    depth = 0
    while frontier:
        depth += 1
        nxt: list[str] = []
        for node in frontier:
            for neighbour in FIT_ADJACENCY.get(node, ()):
                if neighbour == goal:
                    return depth
                if neighbour not in seen:
                    seen.add(neighbour)
                    nxt.append(neighbour)
        frontier = nxt
        if depth > 4:
            break
    return 4


def fit_affinity(declared: str | None, preferred: str | None) -> float:
    """How well a garment's declared fit matches what the user wants (0–1)."""
    if not declared:
        return 0.55
    distance = fit_distance(declared, preferred)
    return {0: 1.0, 1: 0.62, 2: 0.34}.get(distance, 0.14)


# --------------------------------------------------------------------------- #
# Editorial content for the Fit Guide page
# --------------------------------------------------------------------------- #
FIT_GUIDE: tuple[dict, ...] = (
    {
        "key": "slim",
        "name": "Slim Fit",
        "tagline": "Close to the body without pulling",
        "description": (
            "Cut closer to the torso than a regular fit, following the chest and "
            "waist rather than falling straight down. It should skim the body, not "
            "grip it: fabric wrinkles at the sides mean it is one size too small."
        ),
        "sits_on_body": "Skims the chest and waist, with a gentle taper toward the hem.",
        "chest": "Roughly 3–10 cm of ease over the chest — enough to move, not enough to drape.",
        "waist": "Tapers in; typically 0–7 cm of ease, so the waist follows your shape.",
        "shoulder": "Shoulder seam sits at or just inside the shoulder bone.",
        "use_cases": ["Layering under jackets", "Smart-casual shirts", "Leaner silhouettes"],
        "differs_from": (
            "Warmer than Regular Fit and much tighter than Relaxed. Compared with "
            "Athletic Fit it has less room in the chest and does not taper as sharply."
        ),
        "silhouette": "slim",
    },
    {
        "key": "regular",
        "name": "Regular Fit",
        "tagline": "The balanced default",
        "description": (
            "The reference cut most brands build their size charts around: straight "
            "through the body, comfortable at the chest, and neither tight nor loose. "
            "If you have no strong preference, start here."
        ),
        "sits_on_body": "Falls straight from the chest with a little room at the waist.",
        "chest": "Around 9–18 cm of ease — the middle of the road for woven and knit tops.",
        "waist": "Straight or very slightly tapered, about 3–12 cm of ease.",
        "shoulder": "Seam lands just outside the shoulder bone, about 1–4.5 cm wider than you.",
        "use_cases": ["Everyday wear", "Office basics", "First purchase from a new brand"],
        "differs_from": (
            "The middle point of the scale: slimmer than Relaxed, roomier than Slim, "
            "and without the intentional volume of Boxy or Oversized."
        ),
        "silhouette": "regular",
    },
    {
        "key": "relaxed",
        "name": "Relaxed Fit",
        "tagline": "Easy through the body",
        "description": (
            "Deliberately roomier than regular, with a dropped shoulder and a body "
            "that hangs away from the waist. It reads as comfortable, not oversized — "
            "the difference is proportion, not volume."
        ),
        "sits_on_body": "Hangs away from the torso with visible drape at the sides.",
        "chest": "About 15–26 cm of ease, so the fabric moves independently of you.",
        "waist": "Straight and wide, roughly 9–20 cm of ease.",
        "shoulder": "Seam sits off the shoulder bone by 3–7.5 cm.",
        "use_cases": ["Weekend wear", "Layering over a tee", "Warm climates"],
        "differs_from": (
            "Roomier than Regular but shorter and less voluminous than Oversized; "
            "unlike Boxy it still follows a normal body line."
        ),
        "silhouette": "relaxed",
    },
    {
        "key": "oversized",
        "name": "Oversized Fit",
        "tagline": "Intentionally large",
        "description": (
            "Designed to look a size or two big: dropped shoulders, a wide body and "
            "often extra length. The intent is the look, so the garment should feel "
            "loose everywhere rather than tight in one place."
        ),
        "sits_on_body": "Drapes well past the body line, with sleeves past the wrist bone.",
        "chest": "22–36 cm of ease — the widest band in the model.",
        "waist": "Wide and straight, about 15–28 cm of ease.",
        "shoulder": "Dropped 6–12 cm past the shoulder bone.",
        "use_cases": ["Streetwear styling", "Layering", "Deliberately slouchy looks"],
        "differs_from": (
            "Larger in every dimension than Relaxed, and longer than Boxy, which is "
            "wide but cropped."
        ),
        "silhouette": "oversized",
    },
    {
        "key": "boxy",
        "name": "Boxy Fit",
        "tagline": "Wide and short",
        "description": (
            "A square silhouette: generous through the chest and waist with a shorter "
            "body and a straight hem. The width comes from the cut, not from sizing up."
        ),
        "sits_on_body": "Wide through the torso, ending higher on the hip.",
        "chest": "17–28 cm of ease, similar to Oversized.",
        "waist": "Straight and wide — 10–21 cm — with no taper at all.",
        "shoulder": "Dropped 4–9 cm, giving a squared-off top line.",
        "use_cases": ["Cropped streetwear looks", "High-waisted trousers", "Boxy layering"],
        "differs_from": (
            "As wide as Oversized but noticeably shorter, and much squarer than Relaxed."
        ),
        "silhouette": "boxy",
    },
    {
        "key": "athletic",
        "name": "Athletic Fit",
        "tagline": "Room at the chest, taper at the waist",
        "description": (
            "Built for a V-shaped torso: extra room across the chest, shoulders and "
            "upper back, then a pronounced taper to the waist. It is the one fit where "
            "a large chest and a narrow waist are both expected."
        ),
        "sits_on_body": "Roomy across the chest and shoulders, close at the waist.",
        "chest": "7–16 cm of ease, concentrated across the chest and back.",
        "waist": "Tapered — often only 0–5 cm of ease, so it follows the waist closely.",
        "shoulder": "Cut slightly wider than regular, 1–5 cm past the shoulder bone.",
        "use_cases": ["Athletic builds", "Shirts for broad shoulders", "Tapered silhouettes"],
        "differs_from": (
            "Similar chest room to Regular, but a much tighter waist; wider in the "
            "shoulders than Slim and without its narrow chest."
        ),
        "silhouette": "athletic",
    },
    {
        "key": "skinny",
        "name": "Skinny Fit",
        "tagline": "The closest cut",
        "description": (
            "The tightest silhouette in the model, following the body with almost no "
            "spare fabric. In tops it is rare outside knitwear; in trousers it is a "
            "common label, and the same ease logic applies."
        ),
        "sits_on_body": "Follows the body contour closely throughout.",
        "chest": "0–7 cm of ease — the fabric sits on the body.",
        "waist": "Tight, often with no ease at all.",
        "shoulder": "Seam sits on or inside the shoulder bone.",
        "use_cases": ["Stretch knitwear", "Layering under slim outerwear", "Fitted looks"],
        "differs_from": "Tighter everywhere than Slim Fit, which leaves a little more room to move.",
        "silhouette": "skinny",
    },
    {
        "key": "straight",
        "name": "Straight Fit",
        "tagline": "The same width top to bottom",
        "description": (
            "Cut straight from chest to hem with no taper, so the garment keeps a "
            "consistent width. Often used for trousers and workwear-style shirts where "
            "a clean, unchanging line matters."
        ),
        "sits_on_body": "Falls straight, with no waist definition.",
        "chest": "About 10–19 cm of ease, close to Regular.",
        "waist": "The same width as the chest — 4–13 cm of ease, no taper.",
        "shoulder": "Seam sits just outside the shoulder bone.",
        "use_cases": ["Workwear", "Unstructured shirts", "Trousers with a clean line"],
        "differs_from": (
            "Close to Regular at the chest, but where Regular nips in slightly, "
            "Straight keeps the same width all the way down."
        ),
        "silhouette": "straight",
    },
)

FIT_GUIDE_MAP: dict[str, dict] = {entry["key"]: entry for entry in FIT_GUIDE}

CATEGORY_NOTE = (
    "Fit names are not standardised. Two brands can label the same measurements "
    "differently, so FitMatch always compares garment measurements to your body "
    "instead of trusting the label."
)
