"""Rule tests for the local Chipzen heads-up engine."""

import sys

sys.path.insert(0, sys.path[0] + "/..")

from arena.engine import play_hand, _split_pot
from arena.protocol import Action, Bot, Card


class ScriptedBot(Bot):
    def __init__(self, actions):
        self.actions = list(actions)
        self.seen = []
        self.name = "Scripted"

    def decide(self, state):
        self.seen.append((state.your_seat, state.phase, state.to_call,
                          state.min_raise, state.max_raise, list(state.valid_actions)))
        if not self.actions:
            return Action.check() if state.to_call == 0 else Action.fold()
        item = self.actions.pop(0)
        if isinstance(item, Action):
            return item
        return Action(*item)

    def on_hand_start(self, hand_number, hole_cards):
        pass

    def on_hand_result(self, result):
        pass


class FixedRng:
    def __init__(self, cards):
        self.cards = [Card.from_str(c) for c in cards]

    def sample(self, population, k):
        return self.cards[:k]


def test_blinds_and_preflop_order():
    sb = ScriptedBot([Action.fold()])
    bb = ScriptedBot([])
    rng = FixedRng(["2c", "3c", "4c", "5c", "6c", "7c", "8c", "9c", "Tc"])
    result = play_hand([sb, bb], 1, rng)
    assert sb.seen[0][0] == 0  # dealer/seat 0 acts first preflop
    assert sb.seen[0][2] == 5  # to_call = BB 10 - SB 5
    assert sb.seen[0][3] == 20  # min raise
    assert result["winner_seats"] == [1]
    assert result["pot"] == 10
    assert result["uncalled"] == 5
    assert result["stacks"] == [995, 1005]
    assert result["net"] == [-5, 5]
    assert [a["action"] for a in result["action_history"][:2]] == ["post_small_blind", "post_big_blind"]


def test_postflop_order_and_dealer_rotation():
    # Hand 1: SB calls, BB checks; flop BB (seat 1) acts first and bets.
    sb = ScriptedBot([Action.call(), Action.fold()])
    bb = ScriptedBot([Action.check(), Action.raise_to(20)])
    rng = FixedRng(["2c", "3c", "4c", "5c", "6c", "7c", "8c", "9c", "Tc"])
    result = play_hand([sb, bb], 1, rng)
    assert sb.seen[0][0] == 0
    assert bb.seen[0][0] == 1 and bb.seen[0][1] == "preflop"
    assert bb.seen[1][0] == 1 and bb.seen[1][1] == "flop"
    assert sb.seen[1][0] == 0 and sb.seen[1][1] == "flop"
    assert result["winner_seats"] == [1]  # SB folded on flop
    # Hand 2 dealer rotates to seat 1.
    sb2 = ScriptedBot([Action.fold()])
    bb2 = ScriptedBot([])
    rng2 = FixedRng(["2c", "3c", "4c", "5c", "6c", "7c", "8c", "9c", "Tc"])
    play_hand([bb2, sb2], 2, rng2)
    assert sb2.seen[0][0] == 1
    assert sb2.seen[0][2] == 5


def test_raise_semantics_and_min_raise():
    sb = ScriptedBot([Action.raise_to(30), Action.call(), Action.check(), Action.check()])
    bb = ScriptedBot([Action.raise_to(50), Action.check(), Action.check(), Action.check()])
    rng = FixedRng(["2c", "3c", "4c", "5c", "6c", "7c", "8c", "9c", "Tc"])
    result = play_hand([sb, bb], 1, rng)
    # SB raise to 30: BB sees to_call 20, min_raise 50, max_raise 1000.
    assert bb.seen[0][2] == 20
    assert bb.seen[0][3] == 50
    # BB re-raises to 50: SB sees to_call 20, min_raise 70.
    assert sb.seen[1][2] == 20
    assert sb.seen[1][3] == 70
    assert result["pot"] == 100


def test_raise_amount_clamped_by_server():
    sb = ScriptedBot([Action.raise_to(1)])
    bb = ScriptedBot([])
    rng = FixedRng(["2c", "3c", "4c", "5c", "6c", "7c", "8c", "9c", "Tc"])
    result = play_hand([sb, bb], 1, rng)
    raises = [a for a in result["action_history"] if a["action"] == "raise"]
    assert raises[0]["amount"] == 20  # clamped up to min_raise
    # BB faces 10 to call; default fold.
    assert result["winner_seats"] == [0]


def test_invalid_action_timeout_default():
    sb = ScriptedBot([Action("all_in", 0)])
    bb = ScriptedBot([])
    rng = FixedRng(["2c", "3c", "4c", "5c", "6c", "7c", "8c", "9c", "Tc"])
    result = play_hand([sb, bb], 1, rng)
    # all_in resolves to shove; BB defaults to fold.
    assert result["winner_seats"] == [0]
    assert result["uncalled"] == 990
    assert result["net"] == [10, -10]

    sb2 = ScriptedBot([Action("bogus", 0)])
    bb2 = ScriptedBot([])
    rng2 = FixedRng(["2c", "3c", "4c", "5c", "6c", "7c", "8c", "9c", "Tc"])
    result2 = play_hand([sb2, bb2], 1, rng2)
    assert result2["action_history"][2]["action"] == "fold"
    assert result2["action_history"][2]["is_timeout"] is True
    assert result2["winner_seats"] == [1]


def test_all_in_showdown_and_tie_split():
    sb = ScriptedBot([Action.raise_to(1000)])
    bb = ScriptedBot([Action.call()])
    # Board royal flush -> both tie.
    rng = FixedRng(["2c", "3c", "4c", "5c", "Ts", "Js", "Qs", "Ks", "As"])
    result = play_hand([sb, bb], 1, rng)
    assert result["showdown"] and len(result["showdown"]) == 2
    assert sorted(result["winner_seats"]) == [0, 1]
    assert result["pot"] == 2000
    assert result["net"] == [0, 0]
    assert result["stacks"] == [1000, 1000]


def test_uncalled_excess_returned_on_fold():
    sb = ScriptedBot([Action.raise_to(100), Action.fold()])
    bb = ScriptedBot([Action.raise_to(1000)])
    rng = FixedRng(["2c", "3c", "4c", "5c", "6c", "7c", "8c", "9c", "Tc"])
    result = play_hand([sb, bb], 1, rng)
    assert result["winner_seats"] == [1]
    assert result["uncalled"] == 900
    assert result["pot"] == 200
    assert result["net"] == [-100, 100]


def test_odd_chip_split_order():
    # HU: non-dealer is first seat left of button.
    assert _split_pot(15, [0, 1], dealer=0) == {0: 7, 1: 8}
    assert _split_pot(15, [0, 1], dealer=1) == {0: 8, 1: 7}
    assert _split_pot(20, [0, 1], dealer=0) == {0: 10, 1: 10}


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in tests:
        fn()
        print("PASS:", fn.__name__)
    print("All arena engine tests passed!")


if __name__ == "__main__":
    main()
