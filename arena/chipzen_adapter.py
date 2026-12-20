"""Wrap a local PlaystyleBot for the real Chipzen Python SDK.

The local arena uses Chipzen-shaped Card/Action/GameState objects. When the
real chipzen package is installed, this adapter converts a live GameState into
the local shape, calls the inner bot, and returns a real chipzen.Action.
"""

from __future__ import annotations

from arena.core import PlaystyleBot
from arena.protocol import Card, GameState
from arena.styles import make_bot


def _local_card(card) -> Card:
    if isinstance(card, Card):
        return card
    if isinstance(card, str):
        return Card.from_str(card)
    return Card(card.rank, card.suit)


def _to_local_state(state) -> GameState:
    return GameState(
        hand_number=state.hand_number,
        phase=state.phase,
        hole_cards=[_local_card(c) for c in state.hole_cards],
        board=[_local_card(c) for c in state.board],
        pot=state.pot,
        your_stack=state.your_stack,
        opponent_stacks=list(state.opponent_stacks),
        your_seat=state.your_seat,
        dealer_seat=state.dealer_seat,
        to_call=state.to_call,
        min_raise=state.min_raise,
        max_raise=state.max_raise,
        valid_actions=list(state.valid_actions),
        action_history=list(state.action_history),
    )


class ChipzenAdapter:
    """Duck-typed Chipzen Bot that delegates decisions to a PlaystyleBot."""

    def __init__(self, inner: PlaystyleBot, chipzen_module=None):
        self.inner = inner
        self.name = inner.name
        self._chipzen = chipzen_module

    def _module(self):
        if self._chipzen is None:
            try:
                import chipzen
            except ImportError:
                return None
            self._chipzen = chipzen
        return self._chipzen

    def decide(self, state):
        action = self.inner.decide(_to_local_state(state))
        mod = self._module()
        if mod is None:
            return action
        if action.action == "raise":
            return mod.Action.raise_to(action.amount)
        return getattr(mod.Action, action.action)()

    def on_match_start(self, match_info: dict) -> None:
        self.inner.on_match_start(match_info)

    def on_hand_start(self, hand_number: int, hole_cards) -> None:
        self.inner.on_hand_start(hand_number, [_local_card(c) for c in hole_cards])

    def on_hand_result(self, result: dict) -> None:
        self.inner.on_hand_result(result)


def make_chipzen_bot(archetype: str, variant: int, seed: int = 0, chipzen_module=None):
    return ChipzenAdapter(make_bot(archetype, variant, seed), chipzen_module)
