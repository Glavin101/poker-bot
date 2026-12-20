"""Load best_bot/bot.py with a stub chipzen SDK and verify its decisions."""

import importlib.util
import random
import sys
import types

sys.path.insert(0, sys.path[0] + "/..")

from arena.engine import play_hand
from arena.protocol import Action, Card, GameState
from arena.styles import make_bot


def _load_best_bot():
    class FakeAction:
        @staticmethod
        def fold():
            return Action.fold()

        @staticmethod
        def check():
            return Action.check()

        @staticmethod
        def call():
            return Action.call()

        @staticmethod
        def raise_to(amount):
            return Action.raise_to(amount)

    class FakeBot:
        def on_hand_start(self, hand_number, hole_cards):
            pass

        def on_hand_result(self, result):
            pass

    fake_chipzen = types.ModuleType("chipzen")
    fake_chipzen.Action = FakeAction
    fake_chipzen.Bot = FakeBot
    fake_chipzen.GameState = object
    fake_client = types.ModuleType("chipzen.client")
    fake_client.run_bot = lambda *args, **kwargs: None
    fake_chipzen.client = fake_client
    sys.modules["chipzen"] = fake_chipzen
    sys.modules["chipzen.client"] = fake_client

    spec = importlib.util.spec_from_file_location("best_bot_module", "best_bot/bot.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_best_bot_legal_in_local_engine():
    module = _load_best_bot()
    bot = module.BestBot()
    opponent = make_bot("balanced", 0, 1)
    rng = random.Random(123)
    for hand in range(1, 101):
        result = play_hand([bot, opponent], hand, rng)
        assert result["net"][0] + result["net"][1] == 0
        assert not any(entry["is_timeout"] for entry in result["action_history"])
    class FakeCard:
        def __init__(self, rank, suit):
            self.rank = rank
            self.suit = suit

    assert module.hand_strength(
        [FakeCard("A", "s"), FakeCard("A", "h")], [], "preflop"
    ) > 0.8


def _state(hole, board, phase, to_call, min_raise, max_raise, valid, seats=1):
    return GameState(
        hand_number=1,
        phase=phase,
        hole_cards=hole,
        board=board,
        pot=120,
        your_stack=500,
        opponent_stacks=[500] * seats,
        your_seat=0,
        dealer_seat=0,
        to_call=to_call,
        min_raise=min_raise,
        max_raise=max_raise,
        valid_actions=valid,
        action_history=[],
    )


def test_best_bot_returns_legal_actions_in_rule_edge_cases():
    module = _load_best_bot()
    bot = module.BestBot()
    hole = [Card("A", "s"), Card("K", "h")]
    board = [Card("A", "d"), Card("7", "c"), Card("2", "s")]
    cases = [
        # No raise offered facing a bet.
        _state(hole, [], "preflop", 10, 20, 500, ["fold", "call"]),
        # Short stack: min_raise exceeds max_raise; the only legal raise is max_raise.
        _state(hole, [], "preflop", 60, 600, 400, ["fold", "call", "raise"]),
        # Free check only.
        _state(hole, board, "flop", 0, 20, 500, ["check"]),
        # Raise only when checking is not offered.
        _state([Card("7", "s"), Card("2", "h")], [], "preflop", 0, 20, 500, ["raise"]),
        # 6-max state with multiple opponents.
        _state(hole, board, "turn", 20, 40, 500, ["fold", "call", "raise"], seats=5),
        # Escalating blinds and deep to_call.
        _state(hole, board, "river", 200, 400, 500, ["fold", "call", "raise"]),
    ]
    for state in cases:
        action = bot.decide(state)
        assert action.action in state.valid_actions
        assert action.action != "all_in"
        if action.action == "raise":
            lo = min(state.min_raise, state.max_raise)
            assert lo <= action.amount <= state.max_raise

    # A bad card must not crash decide(); fall back to the rule's automatic action.
    class BadCard:
        rank = "X"
        suit = "s"

    bad_state = _state([BadCard(), BadCard()], [], "preflop", 10, 20, 500, ["fold", "call"])
    assert bot.decide(bad_state).action == "fold"


def main():
    test_best_bot_legal_in_local_engine()
    print("PASS: test_best_bot_legal_in_local_engine")
    test_best_bot_returns_legal_actions_in_rule_edge_cases()
    print("PASS: test_best_bot_returns_legal_actions_in_rule_edge_cases")
    print("All best_bot tests passed!")


if __name__ == "__main__":
    main()
