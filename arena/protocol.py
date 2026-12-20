"""Chipzen-compatible local protocol types for the playstyle arena.

These mirror the public surface of the Chipzen Python SDK (Card, Action,
GameState, Bot) so a bot written here can be wrapped for Chipzen later.
"""

from __future__ import annotations

from dataclasses import dataclass, field

RANKS = "23456789TJQKA"
SUITS = "cdhs"

_RANK_VALUE = {r: i + 2 for i, r in enumerate(RANKS)}
_SUIT_INDEX = {s: i for i, s in enumerate(SUITS)}


class Card:
    """A two-character Chipzen card string, e.g. Ah."""

    __slots__ = ("rank", "suit", "rank_val", "suit_idx")

    def __init__(self, rank: str, suit: str):
        if rank not in _RANK_VALUE:
            raise ValueError(f"Invalid rank: {rank!r}")
        if suit not in _SUIT_INDEX:
            raise ValueError(f"Invalid suit: {suit!r}")
        self.rank = rank
        self.suit = suit
        self.rank_val = _RANK_VALUE[rank]
        self.suit_idx = _SUIT_INDEX[suit]

    @classmethod
    def from_str(cls, text: str) -> "Card":
        if len(text) != 2:
            raise ValueError(f"Invalid card string: {text!r}")
        return cls(text[0], text[1])

    def __str__(self) -> str:
        return self.rank + self.suit

    def __repr__(self) -> str:
        return f"Card({self.rank!r}, {self.suit!r})"

    def __eq__(self, other) -> bool:
        return isinstance(other, Card) and self.rank == other.rank and self.suit == other.suit

    def __hash__(self) -> int:
        return self.suit_idx * 13 + (self.rank_val - 2)


ALL_CARDS = tuple(Card(r, s) for r in RANKS for s in SUITS)


@dataclass(frozen=True, slots=True)
class Action:
    action: str
    amount: int = 0

    @classmethod
    def fold(cls) -> "Action":
        return cls("fold")

    @classmethod
    def check(cls) -> "Action":
        return cls("check")

    @classmethod
    def call(cls) -> "Action":
        return cls("call")

    @classmethod
    def raise_to(cls, amount: int) -> "Action":
        return cls("raise", amount)

    @classmethod
    def all_in(cls) -> "Action":
        return cls("raise", 0)  # resolved to max_raise by the engine


@dataclass(slots=True)
class GameState:
    hand_number: int = 0
    phase: str = "preflop"
    hole_cards: list[Card] = field(default_factory=list)
    board: list[Card] = field(default_factory=list)
    pot: int = 0
    your_stack: int = 0
    opponent_stacks: list[int] = field(default_factory=list)
    your_seat: int = 0
    dealer_seat: int = 0
    to_call: int = 0
    min_raise: int = 0
    max_raise: int = 0
    valid_actions: list[str] = field(default_factory=list)
    action_history: list[dict] = field(default_factory=list)

    @property
    def is_all_in_only_raise(self) -> bool:
        return "raise" in self.valid_actions and self.max_raise < self.min_raise


class Bot:
    """Minimal Chipzen Bot surface used by the arena."""

    name = "Bot"

    def decide(self, state: GameState) -> Action:
        raise NotImplementedError

    def on_match_start(self, match_info: dict) -> None:
        pass

    def on_hand_start(self, hand_number: int, hole_cards: list[Card]) -> None:
        pass

    def on_hand_result(self, result: dict) -> None:
        pass
