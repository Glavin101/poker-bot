"""Tests for the shared core, 100 styles, engine legality and Chipzen adapter."""

import random
import sys

sys.path.insert(0, sys.path[0] + "/..")

from arena.core import hand_strength, StyleParams
from arena.engine import play_hand
from arena.protocol import Action, Bot, Card, GameState
from arena.styles import ARCHETYPES, VARIANTS_PER_ARCHETYPE, all_bots, make_bot
from arena.tournament import _play_pair
from arena.chipzen_adapter import make_chipzen_bot


def test_100_distinct_bots():
    bots = all_bots(0)
    assert len(bots) == 100
    assert len(ARCHETYPES) == 10
    assert len({b.name for b in bots}) == 100
    assert len({repr(b.params) for b in bots}) == 100


def test_preflop_equity_order():
    aa = hand_strength([Card("A", "s"), Card("A", "h")], [], "preflop")
    kk = hand_strength([Card("K", "s"), Card("K", "h")], [], "preflop")
    ak_s = hand_strength([Card("A", "s"), Card("K", "s")], [], "preflop")
    ak_o = hand_strength([Card("A", "s"), Card("K", "h")], [], "preflop")
    seven_two = hand_strength([Card("7", "s"), Card("2", "h")], [], "preflop")
    assert aa > kk > ak_s > ak_o > seven_two
    assert 0.0 < seven_two < aa < 1.0


def test_postflop_strength_order_and_draws():
    board = [Card("A", "s"), Card("K", "d"), Card("7", "c")]
    pair = hand_strength([Card("A", "h"), Card("2", "d")], board, "flop")
    high = hand_strength([Card("Q", "h"), Card("J", "d")], board, "flop")
    assert pair > high
    # Four spades in hole+board with one hole spade is a flush draw bonus.
    flush_draw = hand_strength([Card("A", "s"), Card("2", "s")],
                               [Card("K", "s"), Card("7", "s"), Card("3", "d")], "flop")
    no_draw = hand_strength([Card("A", "s"), Card("2", "d")],
                            [Card("K", "s"), Card("7", "s"), Card("3", "d")], "flop")
    assert flush_draw > no_draw


def test_decisions_are_legal_and_raise_amounts_clamped():
    rng = random.Random(42)
    deck = [Card(r, s) for r in "23456789TJQKA" for s in "cdhs"]
    for bot in all_bots(0)[::7]:
        for _ in range(20):
            rng.shuffle(deck)
            hole = deck[:2]
            board = deck[2:5] if rng.random() < 0.7 else []
            to_call = rng.choice([0, 0, 10, 20, 60])
            valid = ["check"] if to_call == 0 else ["fold", "call"]
            if rng.random() < 0.7:
                valid.append("raise")
            state = GameState(
                hand_number=1, phase="flop" if board else "preflop",
                hole_cards=hole, board=board, pot=100, your_stack=500,
                opponent_stacks=[500], your_seat=0, dealer_seat=0,
                to_call=to_call, min_raise=40, max_raise=600,
                valid_actions=valid, action_history=[],
            )
            action = bot.decide(state)
            assert action.action in valid
            if action.action == "raise":
                assert 40 <= action.amount <= 600


def test_engine_no_timeouts_and_chip_conservation():
    for a, b in (("balanced", "maniac"), ("nit", "loose_aggressive"), ("adaptive", "pot_odds")):
        ba = make_bot(a, 0, 1)
        bb = make_bot(b, 0, 2)
        rng = random.Random(99)
        for hand in range(1, 101):
            result = play_hand([ba, bb], hand, rng)
            assert result["net"][0] + result["net"][1] == 0
            assert result["stacks"][0] + result["stacks"][1] == 2000
            assert not any(entry["is_timeout"] for entry in result["action_history"])


def test_pair_result_is_deterministic_and_zero_sum():
    r1 = _play_pair(0, 1)
    r2 = _play_pair(0, 1)
    assert r1 == r2
    assert r1[2] + r1[3] == 0
    assert r1[4] + r1[5] + r1[6] == 100


def test_adaptive_bot_tracks_opponent():
    params = StyleParams("adaptive", 0, 0.45, 0.55, 0.35, 0.50, 0.45,
                         0.07, 0.38, 0.55, 0.02, 0.02, 0.03, 0.50, 1.0)
    bot = make_bot("adaptive", 9, 3)
    bot.seat = 0
    history = [
        {"seat": 0, "action": "raise", "amount": 20, "phase": "preflop", "is_timeout": False},
        {"seat": 1, "action": "call", "amount": 10, "phase": "preflop", "is_timeout": False},
        {"seat": 1, "action": "raise", "amount": 60, "phase": "flop", "is_timeout": False},
    ]
    bot.on_hand_result({"action_history": history})
    assert bot._hands == 1
    assert bot._opp_vol == 1
    assert bot._opp_agg == 1
    assert params.adapt == 1.0


def test_chipzen_adapter_converts_state_and_action():
    class FakeAction:
        @staticmethod
        def raise_to(amount):
            return ("chipzen_raise", amount)

        @staticmethod
        def check():
            return ("chipzen_check",)

        @staticmethod
        def call():
            return ("chipzen_call",)

        @staticmethod
        def fold():
            return ("chipzen_fold",)

    class FakeModule:
        Action = FakeAction

    class FakeCard:
        def __init__(self, rank, suit):
            self.rank = rank
            self.suit = suit

    class FakeState:
        hand_number = 1
        phase = "preflop"
        hole_cards = [FakeCard("A", "s"), FakeCard("A", "h")]
        board = []
        pot = 15
        your_stack = 995
        opponent_stacks = [990]
        your_seat = 0
        dealer_seat = 0
        to_call = 5
        min_raise = 20
        max_raise = 1000
        valid_actions = ["fold", "call", "raise"]
        action_history = []

    adapter = make_chipzen_bot("nit", 0, 0, FakeModule)
    result = adapter.decide(FakeState())
    assert result[0] in ("chipzen_raise", "chipzen_call", "chipzen_fold", "chipzen_check")
    assert adapter.name == "nit_00"


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in tests:
        fn()
        print("PASS:", fn.__name__)
    print("All arena bot tests passed!")


if __name__ == "__main__":
    main()
