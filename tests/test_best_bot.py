"""Load best_bot/bot.py with a stub chipzen SDK and verify its decisions."""

import importlib.util
import random
import sys
import types

sys.path.insert(0, sys.path[0] + "/..")

from arena.engine import play_hand
from arena.protocol import Action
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


def main():
    test_best_bot_legal_in_local_engine()
    print("PASS: test_best_bot_legal_in_local_engine")
    print("All best_bot tests passed!")


if __name__ == "__main__":
    main()
