"""Test the step-through CLI pattern using act()."""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from poker.game import HeadsUpGame


class PassBot:
    def __init__(self):
        self.name = "PassBot"

    def decide(self, obs):
        if obs["to_call"] == 0:
            return ("check", 0)
        return ("call", 0)


def test_step_through():
    bot = PassBot()
    game = HeadsUpGame(bot)
    game.new_hand()

    result = game.play_hand()
    steps = 0
    while "is_yours" in result:
        action = "check" if result["to_call"] == 0 else "call"
        game.act(action)
        result = game.play_hand()
        steps += 1
        if steps > 20:
            raise RuntimeError("Too many steps — possible infinite loop")

    total = result["your_stack"] + result["bot_stack"]
    assert total == 2000, f"Chips leaked: {total}"
    print(f"Step-through test PASSED (winner={result['winner']}, pot={result['amount']})")


if __name__ == "__main__":
    test_step_through()
