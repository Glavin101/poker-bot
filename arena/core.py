"""Shared equity/evaluator core and the parameterized playstyle bot."""

from __future__ import annotations

import json
import os
import random
from dataclasses import dataclass

from arena.evaluator_fast import evaluate, category, top_rank
from arena.protocol import Action, Card, GameState, Bot

_TABLE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "preflop_equity.json")
with open(_TABLE_PATH, "r", encoding="utf-8") as _f:
    PREFLOP_EQUITY = json.load(_f)


def canonical_preflop_key(hole: list[Card]) -> str:
    a, b = hole
    if a.rank_val < b.rank_val:
        a, b = b, a
    if a.rank == b.rank:
        return a.rank + b.rank
    return a.rank + b.rank + ("s" if a.suit == b.suit else "o")


def _draw_bonus(hole: list[Card], board: list[Card], cat: int) -> float:
    if cat >= 4:
        return 0.0
    cards = hole + board
    # Flush draw: exactly four of a suit and at least one hole card in it.
    suits = [0, 0, 0, 0]
    for c in cards:
        suits[c.suit_idx] += 1
    hole_suits = {c.suit_idx for c in hole}
    if any(suits[s] == 4 and s in hole_suits for s in range(4)):
        return 0.06
    # Straight draw: count ranks that complete five in a row.
    mask = 0
    for c in cards:
        mask |= 1 << (c.rank_val - 2)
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


def hand_strength(hole: list[Card], board: list[Card], phase: str) -> float:
    """Return strength in [0, 1]: preflop equity or postflop made-hand/draw score."""
    if phase == "preflop":
        return PREFLOP_EQUITY[canonical_preflop_key(hole)]
    score = evaluate(hole + board)
    cat = category(score)
    top = top_rank(score)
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


@dataclass(frozen=True)
class StyleParams:
    archetype: str
    variant: int
    preflop_call: float
    preflop_raise: float
    postflop_call: float
    postflop_raise: float
    aggression: float
    bluff: float
    bluff_cap: float
    sizing: float
    shove: float
    trap: float
    position: float
    pot_odds: float
    adapt: float


class PlaystyleBot(Bot):
    """A bot whose decisions are driven by one shared core plus style knobs."""

    def __init__(self, params: StyleParams, seed: int = 0):
        self.params = params
        self.name = f"{params.archetype}_{params.variant:02d}"
        self.rng = random.Random(seed)
        self.seat = 0
        self._hands = 0
        self._opp_vol = 0
        self._opp_agg = 0

    def _roll(self) -> float:
        return self.rng.random()

    def on_hand_result(self, result: dict) -> None:
        p = self.params
        if p.adapt <= 0:
            return
        self._hands += 1
        opp = 1 - self.seat
        for entry in result.get("action_history", []):
            if entry.get("seat") != opp:
                continue
            act = entry.get("action")
            if entry.get("phase") == "preflop" and act in ("call", "raise"):
                self._opp_vol += 1
            if act == "raise":
                self._opp_agg += 1

    def _raise(self, state: GameState, sizing: float) -> Action:
        lo = min(state.min_raise, state.max_raise)
        desired = state.min_raise + int(sizing * state.pot)
        amount = max(lo, min(desired, state.max_raise))
        return Action.raise_to(amount)

    def decide(self, state: GameState) -> Action:
        self.seat = state.your_seat
        p = self.params
        strength = hand_strength(state.hole_cards, state.board, state.phase)
        preflop = state.phase == "preflop"
        # In heads-up the non-dealer is last preflop; the dealer is last postflop.
        ip = (state.your_seat != state.dealer_seat) if preflop else (state.your_seat == state.dealer_seat)

        call_thr = p.preflop_call if preflop else p.postflop_call
        raise_thr = p.preflop_raise if preflop else p.postflop_raise
        call_thr -= p.position * (1.0 if ip else -0.5)
        raise_thr -= p.position * (1.0 if ip else -0.5)

        bluff = p.bluff
        aggro = p.aggression
        if p.adapt > 0 and self._hands >= 10:
            vpip = self._opp_vol / self._hands
            opp_agg = self._opp_agg / max(1, self._opp_vol)
            call_thr -= p.adapt * (vpip - 0.5) * 0.25
            call_thr -= p.adapt * (opp_agg - 0.3) * 0.15
            raise_thr -= p.adapt * (vpip - 0.5) * 0.15
            bluff = max(0.0, min(0.6, bluff + p.adapt * (0.5 - vpip) * 0.2))
            aggro = max(0.05, min(0.98, aggro + p.adapt * (opp_agg - 0.3) * 0.1))

        if state.to_call > 0:
            odds = state.to_call / (state.pot + state.to_call)
            call_thr += p.pot_odds * (odds - 0.33)
            can_raise = "raise" in state.valid_actions
            if strength >= raise_thr and can_raise and self._roll() >= p.trap:
                if self._roll() < p.shove:
                    return Action.raise_to(state.max_raise)
                return self._raise(state, p.sizing)
            if strength >= call_thr:
                if can_raise and strength >= raise_thr - 0.04 and self._roll() < aggro * 0.45:
                    return self._raise(state, p.sizing)
                return Action.call()
            if can_raise and strength <= p.bluff_cap and self._roll() < bluff:
                return self._raise(state, p.sizing)
            return Action.fold()

        can_raise = "raise" in state.valid_actions
        if strength >= raise_thr:
            if can_raise and self._roll() >= p.trap:
                if self._roll() < p.shove:
                    return Action.raise_to(state.max_raise)
                return self._raise(state, p.sizing)
            return Action.check()
        if can_raise and strength >= raise_thr - 0.10 and self._roll() < aggro * 0.6:
            return self._raise(state, p.sizing)
        if can_raise and strength <= p.bluff_cap and self._roll() < bluff:
            return self._raise(state, p.sizing)
        return Action.check()
