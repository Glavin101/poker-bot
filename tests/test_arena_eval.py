"""Cross-check arena.evaluator_fast against poker.evaluator on random hands."""

import random
import sys

sys.path.insert(0, sys.path[0] + "/..")

from arena.protocol import ALL_CARDS
from arena.evaluator_fast import evaluate, category, top_rank
from poker.evaluator import evaluate_best


def _legacy_score(cards):
    cat, tb = evaluate_best(cards)
    packed = 0
    for v in tb:
        packed = (packed << 4) | v
    packed <<= (5 - len(tb)) * 4
    return (cat << 20) | packed


def main():
    rng = random.Random(12345)
    deck = list(ALL_CARDS)
    hands = []
    for _ in range(2000):
        rng.shuffle(deck)
        hand = deck[:7]
        hands.append((hand, evaluate(hand), _legacy_score(hand)))

    mismatches = 0
    for hand, fast, legacy in hands:
        if fast != legacy:
            mismatches += 1
            if mismatches <= 5:
                print("MISMATCH", [str(c) for c in hand], fast, legacy)
    assert mismatches == 0, f"{mismatches} score mismatches"

    # Ordering must match legacy ordering.
    ordered = sorted(hands, key=lambda x: x[2])
    for i in range(len(ordered) - 1):
        assert ordered[i][1] <= ordered[i + 1][1]

    # Spot checks.
    from arena.protocol import Card
    royal = [Card.from_str(s) for s in ("Ts", "Js", "Qs", "Ks", "As")]
    assert category(evaluate(royal)) == 9
    assert top_rank(evaluate(royal)) == 14
    wheel = [Card.from_str(s) for s in ("As", "2h", "3d", "4c", "5s")]
    assert category(evaluate(wheel)) == 4
    assert top_rank(evaluate(wheel)) == 5
    print("PASS: evaluator_fast matches legacy on 2000 hands")


if __name__ == "__main__":
    main()
