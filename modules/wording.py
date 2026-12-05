# modules/wording.py
"""Wording used in the messy storms. Two separate banks, so the hazard model is always
tested on wording it never saw while training. All phrases are invented for this project."""
from config import DESCRIPTIONS, HAZARD_WORDS

# TRAIN wording: used by the storms the model learns from. Includes the 6 original phrases.
HAZARD_TRAIN = [
    "Sparks seen near pole", "Line down across road",
    "Wire hanging low near the school", "Sparking at the transformer",
    "Cable on the ground, kids nearby", "Tree fell on the power line",
    "Smell of burning from the pole", "Flash and bang from the transformer",
    "Pole is on fire", "Live wire in the road", "Electric line broke and is lying in the yard",
    "Fire at the top of the pole", "Pole snapped in half", "Wires down on the main road",
    "Sparkin at the pole!!", "Power line fell on a car", "Crackling noise from the wires",
    "Transformer exploded", "Dangling cable by the bus stop", "Wire hanging into the gully",
]
NORMAL_TRAIN = [
    "No power since evening", "Lights flickering then off", "Loud bang then power lost",
    "Whole street is dark", "Power went out around 7", "Lights out in my house only",
    "Fridge off, no light", "Whole community without light", "Light gone since the rain started",
    "Power cut again", "No light since morning", "Dark on our road",
    "Lights off and the fan stopped", "Blackout in the whole lane", "No current",
    "Our power keeps tripping", "Everything went off at once", "No electricity at the shop",
    "Street lights are out", "Power gone, neighbours too",
]

# TEST wording: different words, used only by the storms we score on.
HAZARD_TEST = [
    "Electrical cable lying across the sidewalk", "Saw a big spark when the wind blew",
    "Burning smell coming from the utility box", "Power pole leaning over the road",
    "Branch pulled the wire down", "Flames on the pole after a loud pop",
    "Lines hanging down near the market", "Transformer is smoking",
    "A wire is touching the fence", "Pole collapsed after the wind",
]
NORMAL_TEST = [
    "Electricity went off during the storm", "We have no light since afternoon",
    "Power outage in our area", "The lights died suddenly",
    "No power at the clinic and the houses around it", "Light just went",
    "The whole district is without electricity", "Fans and fridge stopped working",
    "Brownout then total loss of power", "Nothing works, power is off",
    "No sparks, no fire, just no power",       # hard case: says 'sparks' but is NOT a hazard
]

ALL_HAZARD = set(HAZARD_TRAIN) | set(HAZARD_TEST) | {
    d for d in DESCRIPTIONS if any(w in d.lower() for w in HAZARD_WORDS)}


def true_hazard(description):
    """The answer key for hazard wording: was this phrase written as a hazard?"""
    return description in ALL_HAZARD


def bank(kind):
    """(hazard phrases, normal phrases) for 'train' or 'test' wording."""
    return (HAZARD_TRAIN, NORMAL_TRAIN) if kind == "train" else (HAZARD_TEST, NORMAL_TEST)
