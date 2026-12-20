"""Fast 5-7 card hand evaluator returning an integer comparable score.

Score layout: category in bits 20+, tiebreakers in 4-bit nibbles below.
Categories match poker.evaluator: 0 high card .. 9 royal flush.
"""

from __future__ import annotations

# Straight masks indexed by rank bit (rank_val - 2): 0=2 .. 12=A.
_STRAIGHT_MASKS = []
for _hi in range(5, 15):
    if _hi == 5:
        _m = sum(1 << (r - 2) for r in (14, 5, 4, 3, 2))
    else:
        _m = sum(1 << (r - 2) for r in range(_hi - 4, _hi + 1))
    _STRAIGHT_MASKS.append((_m, _hi))

_STRAIGHT_TABLE = [0] * 8192
for _mask in range(8192):
    for _m, _hi in reversed(_STRAIGHT_MASKS):
        if (_mask & _m) == _m:
            _STRAIGHT_TABLE[_mask] = _hi
            break

# Pack top five ranks from a 13-bit mask into 20 bits (4 bits each).
_TOP5_TABLE = [0] * 8192
for _mask in range(8192):
    _vals = [r for r in range(14, 1, -1) if _mask & (1 << (r - 2))]
    _packed = 0
    for _v in _vals[:5]:
        _packed = (_packed << 4) | _v
    _TOP5_TABLE[_mask] = _packed


def evaluate(cards) -> int:
    """Evaluate 5-7 cards into an integer score; higher is better."""
    rank_mask = 0
    suit_masks = [0, 0, 0, 0]
    counts = [0] * 15
    for c in cards:
        rv = c.rank_val
        rank_mask |= 1 << (rv - 2)
        suit_masks[c.suit_idx] |= 1 << (rv - 2)
        counts[rv] += 1

    flush_mask = 0
    for sm in suit_masks:
        if sm.bit_count() >= 5:
            flush_mask = sm
            break

    if flush_mask:
        sh = _STRAIGHT_TABLE[flush_mask]
        if sh:
            return ((9 if sh == 14 else 8) << 20) | (sh << 16)
        return (5 << 20) | _TOP5_TABLE[flush_mask]

    sh = _STRAIGHT_TABLE[rank_mask]
    if sh:
        return (4 << 20) | (sh << 16)

    # Rank multiplicities, highest rank first.
    quad = 0
    trips = []
    pairs = []
    for rv in range(14, 1, -1):
        n = counts[rv]
        if n == 4:
            quad = rv
        elif n == 3:
            trips.append(rv)
        elif n == 2:
            pairs.append(rv)

    if quad:
        kicker = 0
        for rv in range(14, 1, -1):
            if rv != quad and counts[rv]:
                kicker = rv
                break
        return (7 << 20) | (quad << 16) | (kicker << 12)

    if len(trips) >= 2:
        return (6 << 20) | (trips[0] << 16) | (trips[1] << 12)

    if trips and pairs:
        return (6 << 20) | (trips[0] << 16) | (pairs[0] << 12)

    if trips:
        trip = trips[0]
        kickers = [rv for rv in range(14, 1, -1) if rv != trip and counts[rv]]
        return (3 << 20) | (trip << 16) | (kickers[0] << 12) | (kickers[1] << 8)

    if len(pairs) >= 2:
        hi, lo = pairs[0], pairs[1]
        kicker = 0
        for rv in range(14, 1, -1):
            if rv != hi and rv != lo and counts[rv]:
                kicker = rv
                break
        return (2 << 20) | (hi << 16) | (lo << 12) | (kicker << 8)

    if pairs:
        pair = pairs[0]
        kickers = [rv for rv in range(14, 1, -1) if rv != pair and counts[rv]][:3]
        return (1 << 20) | (pair << 16) | (kickers[0] << 12) | (kickers[1] << 8) | (kickers[2] << 4)

    return _TOP5_TABLE[rank_mask]


def category(score: int) -> int:
    return score >> 20


def top_rank(score: int) -> int:
    return (score >> 16) & 0xF
