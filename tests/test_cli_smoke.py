"""Smoke test for the adaptive bot playing hands through the engine."""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from poker.game import HeadsUpGame
from bot.adaptive import AdaptiveBot


def test_adaptive_hand_flow():
    bot = AdaptiveBot(name="Bot")
    game = HeadsUpGame(bot)

    for hand_num in range(5):
        game.new_hand()
        print(f"\n=== Hand {hand_num+1} ===")
        print(f"Human: {[str(c) for c in game.human.hole]}")

        while True:
            result = game.play_hand()
            if "is_yours" not in result:
                print(f"HAND COMPLETE: winner={result['winner']}, pot={result['amount']}")
                print(f"Board: {result['board']}")
                print(f"Stacks: You={result['your_stack']}, Bot={result['bot_stack']}")
                break
            tc = result["to_call"]
            print(f"  Human turn: to_call={tc}, pot={result['pot']}, phase={result['phase']}")
            if tc > 0:
                game.act("call", tc)
            else:
                game.act("check", 0)

        assert result["your_stack"] + result["bot_stack"] == 2000
        bot.observe({
            "human_entered": not game.human.folded,
            "human_aggressive": False,
        })

    assert bot.style == "passive-loose"


def test_bad_raise_input():
    import builtins
    import contextlib
    import io
    import main

    answers = iter(["raise60", "40"])

    def fake_input(_prompt):
        return next(answers)

    state = {
        "pot": 30,
        "your_stack": 990,
        "bot_stack": 980,
        "your_hand": ["As", "Kh"],
        "board": [],
        "phase": "preflop",
        "min_raise": 20,
    }
    original = builtins.input
    builtins.input = fake_input
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            action, amount = main.prompt_action(state, 10)
    finally:
        builtins.input = original
    assert action == "raise"
    assert amount == 40


if __name__ == "__main__":
    test_adaptive_hand_flow()
    test_bad_raise_input()
