"""Chipzen-ready winning bot: pot_odds_07.

Self-contained Chipzen SDK bot. The strategy is the best individual bot from
the local 495,000-hand playstyle tournament (see arena/results.json).
"""

from __future__ import annotations

import asyncio
import json
import os
import random
import sys

from chipzen import Action, Bot, GameState
from chipzen.client import run_bot

RANKS = "23456789TJQKA"
SUITS = "cdhs"
RANK_VALUE = {r: i + 2 for i, r in enumerate(RANKS)}
SUIT_INDEX = {s: i for i, s in enumerate(SUITS)}

_TABLE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "preflop_equity.json")
with open(_TABLE_PATH, "r", encoding="utf-8") as _f:
    PREFLOP_EQUITY = json.load(_f)

# Exact parameters of pot_odds_07 from arena/styles.py.
PARAMS = {
    "preflop_call": 0.5144,
    "preflop_raise": 0.6222,
    "postflop_call": 0.43,
    "postflop_raise": 0.5978,
    "aggression": 0.5556,
    "bluff": 0.1044,
    "bluff_cap": 0.4267,
    "sizing": 0.7833,
    "shove": 0.0822,
    "trap": 0.0511,
    "position": 0.0433,
    "pot_odds": 0.8222,
    "adapt": 0.0,
}

# --- fast 5-7 card evaluator (same score layout as arena/evaluator_fast.py) ---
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

_TOP5_TABLE = [0] * 8192
for _mask in range(8192):
    _vals = [r for r in range(14, 1, -1) if _mask & (1 << (r - 2))]
    _packed = 0
    for _v in _vals[:5]:
        _packed = (_packed << 4) | _v
    _TOP5_TABLE[_mask] = _packed


def _evaluate(cards) -> int:
    rank_mask = 0
    suit_masks = [0, 0, 0, 0]
    counts = [0] * 15
    for c in cards:
        rv = RANK_VALUE[c.rank]
        rank_mask |= 1 << (rv - 2)
        suit_masks[SUIT_INDEX[c.suit]] |= 1 << (rv - 2)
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


def _canonical_preflop_key(hole) -> str:
    a, b = hole
    if RANK_VALUE[a.rank] < RANK_VALUE[b.rank]:
        a, b = b, a
    if a.rank == b.rank:
        return a.rank + b.rank
    return a.rank + b.rank + ("s" if a.suit == b.suit else "o")


def _draw_bonus(hole, board, cat: int) -> float:
    if cat >= 4:
        return 0.0
    cards = list(hole) + list(board)
    suits = [0, 0, 0, 0]
    for c in cards:
        suits[SUIT_INDEX[c.suit]] += 1
    hole_suits = {SUIT_INDEX[c.suit] for c in hole}
    if any(suits[s] == 4 and s in hole_suits for s in range(4)):
        return 0.06
    mask = 0
    for c in cards:
        mask |= 1 << (RANK_VALUE[c.rank] - 2)
    outs = 0
    for rv in range(2, 15):
        bit = 1 << (rv - 2)
        if mask & bit:
            continue
        m = mask | bit
        for hi in range(5, 15):
            if hi == 5:
                need = sum(1 << (r - 2) for r in (14, 5, 4, 3, 2))
            else:
                need = sum(1 << (r - 2) for r in range(hi - 4, hi + 1))
            if (m & need) == need:
                outs += 1
                break
    if outs >= 2:
        return 0.05
    if outs == 1:
        return 0.025
    return 0.0


def hand_strength(hole, board, phase: str) -> float:
    if phase == "preflop":
        return PREFLOP_EQUITY[_canonical_preflop_key(hole)]
    score = _evaluate(list(hole) + list(board))
    cat = score >> 20
    top = (score >> 16) & 0xF
    second = (score >> 12) & 0xF
    if cat == 0:
        s = 0.08 + top * 0.012
    elif cat == 1:
        s = 0.30 + top * 0.012 + second * 0.002
    elif cat == 2:
        s = 0.55 + top * 0.008 + second * 0.002
    elif cat == 3:
        s = 0.70 + top * 0.006
    elif cat == 4:
        s = 0.80 + top * 0.004
    elif cat == 5:
        s = 0.85 + top * 0.004
    elif cat == 6:
        s = 0.90 + top * 0.003
    elif cat == 7:
        s = 0.95 + top * 0.002
    else:
        s = 0.98 + top * 0.001
    if phase != "river":
        s += _draw_bonus(hole, board, cat)
    return min(0.99, s)


class BestBot(Bot):
    """pot_odds_07: odds-aware, moderately aggressive, value-focused."""

    name = "pot_odds_07"

    def __init__(self):
        self.rng = random.Random(20261227)

    def _roll(self) -> float:
        return self.rng.random()

    def _raise(self, state: GameState, sizing: float) -> Action:
        lo = min(state.min_raise, state.max_raise)
        desired = state.min_raise + int(sizing * state.pot)
        amount = max(lo, min(desired, state.max_raise))
        return Action.raise_to(amount)

    def _fallback(self, state: GameState) -> Action:
        valid = state.valid_actions or []
        if "check" in valid:
            return Action.check()
        if "fold" in valid:
            return Action.fold()
        if "call" in valid:
            return Action.call()
        if "raise" in valid:
            return Action.raise_to(state.max_raise)
        return Action.fold()

    def _ensure_legal(self, state: GameState, action: Action) -> Action:
        valid = state.valid_actions or []
        if action.action not in valid:
            return self._fallback(state)
        if action.action == "raise":
            lo = min(state.min_raise, state.max_raise)
            if lo <= action.amount <= state.max_raise:
                return action
            return Action.raise_to(max(lo, min(action.amount, state.max_raise)))
        return action

    def decide(self, state: GameState) -> Action:
        try:
            action = self._decide(state)
        except Exception:
            return self._fallback(state)
        return self._ensure_legal(state, action)

    def _decide(self, state: GameState) -> Action:
        p = PARAMS
        strength = hand_strength(state.hole_cards, state.board, state.phase)
        preflop = state.phase == "preflop"
        ip = (state.your_seat != state.dealer_seat) if preflop else (state.your_seat == state.dealer_seat)

        call_thr = p["preflop_call"] if preflop else p["postflop_call"]
        raise_thr = p["preflop_raise"] if preflop else p["postflop_raise"]
        call_thr -= p["position"] * (1.0 if ip else -0.5)
        raise_thr -= p["position"] * (1.0 if ip else -0.5)

        if state.to_call > 0:
            odds = state.to_call / (state.pot + state.to_call)
            call_thr += p["pot_odds"] * (odds - 0.33)
            can_raise = "raise" in state.valid_actions
            if strength >= raise_thr and can_raise and self._roll() >= p["trap"]:
                if self._roll() < p["shove"]:
                    return Action.raise_to(state.max_raise)
                return self._raise(state, p["sizing"])
            if strength >= call_thr:
                if can_raise and strength >= raise_thr - 0.04 and self._roll() < p["aggression"] * 0.45:
                    return self._raise(state, p["sizing"])
                return Action.call()
            if can_raise and strength <= p["bluff_cap"] and self._roll() < p["bluff"]:
                return self._raise(state, p["sizing"])
            return Action.fold()

        can_raise = "raise" in state.valid_actions
        if strength >= raise_thr:
            if can_raise and self._roll() >= p["trap"]:
                if self._roll() < p["shove"]:
                    return Action.raise_to(state.max_raise)
                return self._raise(state, p["sizing"])
            return Action.check()
        if can_raise and strength >= raise_thr - 0.10 and self._roll() < p["aggression"] * 0.6:
            return self._raise(state, p["sizing"])
        if can_raise and strength <= p["bluff_cap"] and self._roll() < p["bluff"]:
            return self._raise(state, p["sizing"])
        return Action.check()


def main() -> None:
    url = os.environ.get("CHIPZEN_WS_URL") or (sys.argv[1] if len(sys.argv) > 1 else None)
    if not url:
        print("error: CHIPZEN_WS_URL not set and no URL passed on the command line", file=sys.stderr)
        sys.exit(1)
    asyncio.run(
        run_bot(
            url,
            BestBot(),
            token=os.environ.get("CHIPZEN_TOKEN"),
            ticket=os.environ.get("CHIPZEN_TICKET"),
        )
    )


if __name__ == "__main__":
    main()
