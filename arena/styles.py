"""Ten playstyle archetypes with ten interpolated parameter variants each."""

from __future__ import annotations

from arena.core import PlaystyleBot, StyleParams

_FIELDS = (
    "preflop_call", "preflop_raise", "postflop_call", "postflop_raise",
    "aggression", "bluff", "bluff_cap", "sizing", "shove", "trap",
    "position", "pot_odds", "adapt",
)

# Each archetype is a pair of endpoint dicts for variant 0 and variant 9.
_ENDPOINTS = {
    "nit": (
        dict(preflop_call=0.56, preflop_raise=0.64, postflop_call=0.46, postflop_raise=0.62,
             aggression=0.18, bluff=0.02, bluff_cap=0.32, sizing=0.45, shove=0.00, trap=0.00,
             position=0.02, pot_odds=0.55, adapt=0.00),
        dict(preflop_call=0.64, preflop_raise=0.72, postflop_call=0.54, postflop_raise=0.70,
             aggression=0.32, bluff=0.06, bluff_cap=0.36, sizing=0.60, shove=0.02, trap=0.02,
             position=0.04, pot_odds=0.65, adapt=0.00),
    ),
    "tight_aggressive": (
        dict(preflop_call=0.47, preflop_raise=0.58, postflop_call=0.39, postflop_raise=0.54,
             aggression=0.62, bluff=0.05, bluff_cap=0.36, sizing=0.60, shove=0.02, trap=0.00,
             position=0.04, pot_odds=0.40, adapt=0.00),
        dict(preflop_call=0.55, preflop_raise=0.66, postflop_call=0.47, postflop_raise=0.62,
             aggression=0.84, bluff=0.14, bluff_cap=0.42, sizing=0.90, shove=0.12, trap=0.03,
             position=0.07, pot_odds=0.50, adapt=0.00),
    ),
    "loose_aggressive": (
        dict(preflop_call=0.40, preflop_raise=0.50, postflop_call=0.32, postflop_raise=0.45,
             aggression=0.62, bluff=0.12, bluff_cap=0.40, sizing=0.70, shove=0.05, trap=0.00,
             position=0.05, pot_odds=0.30, adapt=0.00),
        dict(preflop_call=0.47, preflop_raise=0.56, postflop_call=0.39, postflop_raise=0.53,
             aggression=0.84, bluff=0.24, bluff_cap=0.48, sizing=1.10, shove=0.20, trap=0.02,
             position=0.08, pot_odds=0.40, adapt=0.00),
    ),
    "calling_station": (
        dict(preflop_call=0.38, preflop_raise=0.62, postflop_call=0.28, postflop_raise=0.58,
             aggression=0.14, bluff=0.02, bluff_cap=0.32, sizing=0.40, shove=0.00, trap=0.08,
             position=0.02, pot_odds=0.80, adapt=0.00),
        dict(preflop_call=0.46, preflop_raise=0.70, postflop_call=0.37, postflop_raise=0.67,
             aggression=0.28, bluff=0.07, bluff_cap=0.38, sizing=0.55, shove=0.02, trap=0.20,
             position=0.04, pot_odds=0.95, adapt=0.00),
    ),
    "maniac": (
        dict(preflop_call=0.36, preflop_raise=0.45, postflop_call=0.26, postflop_raise=0.40,
             aggression=0.84, bluff=0.26, bluff_cap=0.45, sizing=0.90, shove=0.15, trap=0.00,
             position=0.06, pot_odds=0.20, adapt=0.00),
        dict(preflop_call=0.44, preflop_raise=0.52, postflop_call=0.34, postflop_raise=0.48,
             aggression=0.97, bluff=0.45, bluff_cap=0.55, sizing=1.40, shove=0.38, trap=0.00,
             position=0.09, pot_odds=0.30, adapt=0.00),
    ),
    "balanced": (
        dict(preflop_call=0.45, preflop_raise=0.55, postflop_call=0.35, postflop_raise=0.50,
             aggression=0.45, bluff=0.07, bluff_cap=0.38, sizing=0.55, shove=0.02, trap=0.02,
             position=0.03, pot_odds=0.50, adapt=0.00),
        dict(preflop_call=0.51, preflop_raise=0.61, postflop_call=0.43, postflop_raise=0.59,
             aggression=0.66, bluff=0.16, bluff_cap=0.44, sizing=0.85, shove=0.12, trap=0.08,
             position=0.06, pot_odds=0.60, adapt=0.00),
    ),
    "trappy": (
        dict(preflop_call=0.45, preflop_raise=0.57, postflop_call=0.33, postflop_raise=0.50,
             aggression=0.48, bluff=0.04, bluff_cap=0.36, sizing=0.60, shove=0.02, trap=0.25,
             position=0.02, pot_odds=0.55, adapt=0.00),
        dict(preflop_call=0.52, preflop_raise=0.64, postflop_call=0.41, postflop_raise=0.60,
             aggression=0.70, bluff=0.13, bluff_cap=0.44, sizing=1.00, shove=0.12, trap=0.72,
             position=0.05, pot_odds=0.65, adapt=0.00),
    ),
    "positional": (
        dict(preflop_call=0.45, preflop_raise=0.55, postflop_call=0.35, postflop_raise=0.50,
             aggression=0.45, bluff=0.06, bluff_cap=0.38, sizing=0.55, shove=0.02, trap=0.02,
             position=0.04, pot_odds=0.50, adapt=0.00),
        dict(preflop_call=0.53, preflop_raise=0.64, postflop_call=0.45, postflop_raise=0.60,
             aggression=0.72, bluff=0.18, bluff_cap=0.46, sizing=0.95, shove=0.15, trap=0.08,
             position=0.14, pot_odds=0.65, adapt=0.00),
    ),
    "adaptive": (
        dict(preflop_call=0.45, preflop_raise=0.55, postflop_call=0.35, postflop_raise=0.50,
             aggression=0.45, bluff=0.07, bluff_cap=0.38, sizing=0.55, shove=0.02, trap=0.02,
             position=0.03, pot_odds=0.50, adapt=0.20),
        dict(preflop_call=0.51, preflop_raise=0.61, postflop_call=0.43, postflop_raise=0.59,
             aggression=0.66, bluff=0.16, bluff_cap=0.44, sizing=0.85, shove=0.12, trap=0.08,
             position=0.06, pot_odds=0.60, adapt=1.00),
    ),
    "pot_odds": (
        dict(preflop_call=0.46, preflop_raise=0.56, postflop_call=0.36, postflop_raise=0.52,
             aggression=0.40, bluff=0.05, bluff_cap=0.38, sizing=0.55, shove=0.02, trap=0.02,
             position=0.02, pot_odds=0.20, adapt=0.00),
        dict(preflop_call=0.53, preflop_raise=0.64, postflop_call=0.45, postflop_raise=0.62,
             aggression=0.60, bluff=0.12, bluff_cap=0.44, sizing=0.85, shove=0.10, trap=0.06,
             position=0.05, pot_odds=1.00, adapt=0.00),
    ),
}

ARCHETYPES = tuple(_ENDPOINTS.keys())
VARIANTS_PER_ARCHETYPE = 10


def make_params(archetype: str, variant: int) -> StyleParams:
    low, high = _ENDPOINTS[archetype]
    t = variant / (VARIANTS_PER_ARCHETYPE - 1)
    values = {f: round(low[f] + (high[f] - low[f]) * t, 4) for f in _FIELDS}
    return StyleParams(archetype=archetype, variant=variant, **values)


def make_bot(archetype: str, variant: int, seed: int = 0) -> PlaystyleBot:
    return PlaystyleBot(make_params(archetype, variant), seed)


def all_bots(seed: int = 0) -> list[PlaystyleBot]:
    bots = []
    idx = 0
    for archetype in ARCHETYPES:
        for variant in range(VARIANTS_PER_ARCHETYPE):
            bots.append(make_bot(archetype, variant, seed + idx))
            idx += 1
    return bots
