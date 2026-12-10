"""Card and Deck types for Texas Hold'em."""

import random


RANKS = "23456789TJQKA"
SUITS = "shdc"


class Card:
    """A single playing card."""

    __slots__ = ("rank", "suit")

    def __init__(self, rank: str, suit: str):
        self.rank = rank
        self.suit = suit

    def __str__(self) -> str:
        return f"{self.rank}{self.suit}"

    def __repr__(self) -> str:
        return f"Card({self.rank!r}, {self.suit!r})"

    def __eq__(self, other):
        return self.rank == other.rank and self.suit == other.suit

    def __hash__(self):
        return hash((self.rank, self.suit))


class Deck:
    """A 52-card deck with shuffle, deal, and reset."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.cards = [Card(r, s) for r in RANKS for s in SUITS]
        self._idx = 0

    def shuffle(self):
        random.shuffle(self.cards)
        self._idx = 0

    def deal(self, n: int = 1) -> list[Card]:
        result = self.cards[self._idx : self._idx + n]
        self._idx += n
        return result
