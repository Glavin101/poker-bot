"""Hand evaluator for Texas Hold'em (5-7 cards)."""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from itertools import combinations
from poker.cards import Card


RANK_ORDER = {r: i + 2 for i, r in enumerate("23456789TJQKA")}


def _rank_val(card):
    return RANK_ORDER[card.rank]


def evaluate(cards):
    """Evaluate exactly 5 cards -> (category, tiebreakers).

    category: 0=high card, 1=pair, 2=two pair, 3=trips, 4=straight,
              5=flush, 6=full house, 7=quads, 8=straight flush, 9=royal flush.
    Higher is better.
    """
    assert len(cards) == 5
    vals = sorted((_rank_val(c) for c in cards), reverse=True)
    suits = [c.suit for c in cards]

    is_flush = len(set(suits)) == 1

    # straight detection
    unique_vals = sorted(set(vals), reverse=True)
    straight_high = None
    if len(unique_vals) == 5:
        if unique_vals[0] - unique_vals[4] == 4:
            straight_high = unique_vals[0]
        elif set(unique_vals) == {14, 5, 4, 3, 2}:
            straight_high = 5  # wheel A-2-3-4-5

    # count ranks
    counts = {}
    for v in vals:
        counts[v] = counts.get(v, 0) + 1
    groups = sorted(counts.items(), key=lambda x: (x[1], x[0]), reverse=True)

    if straight_high and is_flush:
        if straight_high == 14:
            return (9, (14,))
        return (8, (straight_high,))

    # groups are (rank_value, count) sorted by (count, rank) desc
    top_count = groups[0][1]

    if top_count == 4:
        quad_val = groups[0][0]
        kicker = groups[1][0]
        return (7, (quad_val, kicker))

    if top_count == 3 and len(groups) > 1 and groups[1][1] == 2:
        return (6, (groups[0][0], groups[1][0]))

    if is_flush:
        return (5, tuple(vals))

    if straight_high:
        return (4, (straight_high,))

    if top_count == 3:
        trip_val = groups[0][0]
        kickers = sorted((v for v in vals if v != trip_val), reverse=True)
        return (3, (trip_val,) + tuple(kickers[:2]))

    if top_count == 2 and len(groups) > 1 and groups[1][1] == 2:
        hi_pair = max(groups[0][0], groups[1][0])
        lo_pair = min(groups[0][0], groups[1][0])
        kicker = [v for v in vals if v != hi_pair and v != lo_pair][0]
        return (2, (hi_pair, lo_pair, kicker))

    if top_count == 2:
        pair_val = groups[0][0]
        kickers = sorted((v for v in vals if v != pair_val), reverse=True)
        return (1, (pair_val,) + tuple(kickers[:3]))

    return (0, tuple(vals))


_CATEGORY_NAMES = {
    9: "Royal Flush",
    8: "Straight Flush",
    7: "Four of a Kind",
    6: "Full House",
    5: "Flush",
    4: "Straight",
    3: "Three of a Kind",
    2: "Two Pair",
    1: "Pair",
    0: "High Card",
}

_RANK_NAMES = {2: "Deuce", 3: "Three", 4: "Four", 5: "Five", 6: "Six",
               7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten", 11: "Jack",
               12: "Queen", 13: "King", 14: "Ace"}

_PLURAL_RANKS = {2: "Deuces", 3: "Threes", 4: "Fours", 5: "Fives",
                 6: "Sixes", 7: "Sevens", 8: "Eights", 9: "Nines",
                 10: "Tens", 11: "Jacks", 12: "Queens", 13: "Kings", 14: "Aces"}


def hand_name(cards):
    """Return a human-readable name for the best hand from cards."""
    if len(cards) > 5:
        score = evaluate_best(cards)
    else:
        score = evaluate(cards)
    cat, tb = score

    if cat == 9:
        return "Royal Flush"
    if cat == 8:
        high_rank = _RANK_NAMES[tb[0]]
        return f"Straight Flush to the {high_rank}"
    if cat == 7:
        return f"Four of a Kind, {_PLURAL_RANKS.get(tb[0], str(tb[0]))}"
    if cat == 6:
        trips = _PLURAL_RANKS.get(tb[0], str(tb[0]))
        pair = _PLURAL_RANKS.get(tb[1], str(tb[1]))
        return f"Full House ({trips} over {pair})"
    if cat == 5:
        return "Flush"
    if cat == 4:
        high_rank = _RANK_NAMES[tb[0]]
        return f"Straight to the {high_rank}"
    if cat == 3:
        trips = _PLURAL_RANKS.get(tb[0], str(tb[0]))
        return f"Three of a Kind, {trips}"
    if cat == 2:
        hi = _PLURAL_RANKS.get(tb[0], str(tb[0]))
        lo = _PLURAL_RANKS.get(tb[1], str(tb[1]))
        return f"Two Pair ({hi} and {lo})"
    if cat == 1:
        pair_rank = _PLURAL_RANKS.get(tb[0], str(tb[0]))
        return f"Pair of {pair_rank}"
    high = _RANK_NAMES[tb[0]]
    return f"High Card ({high})"


def evaluate_best(cards):
    """Evaluate best 5-card hand from 5-7 cards."""
    if len(cards) == 5:
        return evaluate(cards)
    best = None
    for combo in combinations(cards, 5):
        score = evaluate(list(combo))
        if best is None or score > best:
            best = score
    return best


if __name__ == "__main__":
    from poker.cards import Card

    # Royal flush (A-K-Q-J-T same suit)
    royal = [Card("T", "s"), Card("J", "s"), Card("Q", "s"),
             Card("K", "s"), Card("A", "s")]
    assert evaluate(royal) == (9, (14,))

    # Straight flush (9-8-7-6-5 same suit)
    sf = [Card("5", "h"), Card("6", "h"), Card("7", "h"),
          Card("8", "h"), Card("9", "h")]
    assert evaluate(sf) == (8, (9,))

    # Quads
    quads = [Card("A", "s"), Card("A", "h"), Card("A", "d"),
             Card("A", "c"), Card("K", "s")]
    assert evaluate(quads)[0] == 7

    # Full house
    fh = [Card("K", "s"), Card("K", "h"), Card("K", "d"),
          Card("2", "c"), Card("2", "s")]
    assert evaluate(fh) == (6, (13, 2))

    # Flush
    fl = [Card("A", "s"), Card("J", "s"), Card("9", "s"),
          Card("7", "s"), Card("4", "s")]
    assert evaluate(fl)[0] == 5

    # Straight (high) T-J-Q-K-A
    hi_str = [Card("T", "s"), Card("J", "h"), Card("Q", "d"),
              Card("K", "c"), Card("A", "s")]
    assert evaluate(hi_str) == (4, (14,))

    # Straight (wheel) A-2-3-4-5
    wheel = [Card("A", "s"), Card("2", "h"), Card("3", "d"),
             Card("4", "c"), Card("5", "s")]
    assert evaluate(wheel) == (4, (5,))

    # Royal > quads > full house > flush > straight
    assert evaluate(royal) > evaluate(quads)
    assert evaluate(quads) > evaluate(fh)
    assert evaluate(fh) > evaluate(fl)
    assert evaluate(fl) > evaluate(hi_str)

    # Pair of kings
    pair = [Card("K", "s"), Card("K", "h"), Card("2", "d"),
            Card("5", "c"), Card("9", "s")]
    assert evaluate(pair)[0] == 1

    # Two pair
    two_pair = [Card("K", "s"), Card("K", "h"), Card("2", "d"),
                Card("2", "c"), Card("9", "s")]
    assert evaluate(two_pair)[0] == 2

    # Trips
    trips = [Card("7", "s"), Card("7", "h"), Card("7", "d"),
             Card("2", "c"), Card("9", "s")]
    assert evaluate(trips)[0] == 3

    # High card
    high = [Card("A", "s"), Card("J", "h"), Card("9", "d"),
            Card("5", "c"), Card("3", "s")]
    assert evaluate(high)[0] == 0

    # Wheel A2345 straight works
    wheel_score = evaluate(wheel)
    assert wheel_score[0] == 4 and wheel_score[1] == (5,)

    # evaluate_best with 7 cards picks the best 5
    seven = royal + [Card("2", "h"), Card("3", "d")]
    assert evaluate_best(seven) == (9, (14,))

    # hand_name checks
    assert hand_name(royal) == "Royal Flush"
    assert "Pair" in hand_name(pair)
    assert "Two Pair" in hand_name(two_pair)

    print("All evaluator tests passed.")
