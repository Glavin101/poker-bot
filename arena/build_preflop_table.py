"""Generate arena/preflop_equity.json by Monte Carlo against a random hand."""

import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from arena.protocol import ALL_CARDS, Card
from arena.evaluator_fast import evaluate

SAMPLES = 5000
RANKS = "23456789TJQKA"


def canonical_key(c1: Card, c2: Card) -> str:
    a, b = (c1, c2) if c1.rank_val >= c2.rank_val else (c2, c1)
    if a.rank == b.rank:
        return a.rank + b.rank
    return a.rank + b.rank + ("s" if a.suit == b.suit else "o")


def representative(key: str):
    if len(key) == 2:
        r = key[0]
        return Card(r, "c"), Card(r, "d")
    hi, lo, kind = key[0], key[1], key[2]
    return Card(hi, "c"), Card(lo, "c" if kind == "s" else "d")


def main():
    rng = random.Random(20261220)
    keys = []
    for i, hi in enumerate(RANKS):
        for j, lo in enumerate(RANKS[: i + 1]):
            if hi == lo:
                keys.append(hi + lo)
            else:
                keys.append(hi + lo + "s")
                keys.append(hi + lo + "o")

    table = {}
    for key in keys:
        h1, h2 = representative(key)
        hero = (h1, h2)
        remaining = [c for c in ALL_CARDS if c not in hero]
        wins = ties = 0
        for _ in range(SAMPLES):
            dealt = rng.sample(remaining, 7)
            opp = (dealt[0], dealt[1])
            board = dealt[2:]
            s_hero = evaluate((h1, h2, board[0], board[1], board[2], board[3], board[4]))
            s_opp = evaluate((opp[0], opp[1], board[0], board[1], board[2], board[3], board[4]))
            if s_hero > s_opp:
                wins += 1
            elif s_hero == s_opp:
                ties += 1
        table[key] = round((wins + 0.5 * ties) / SAMPLES, 4)

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "preflop_equity.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(table, f, indent=2, sort_keys=True)
    print(f"Wrote {len(table)} entries to {out}")
    print("AA", table["AA"], "AKs", table["AKs"], "72o", table["72o"])


if __name__ == "__main__":
    main()
