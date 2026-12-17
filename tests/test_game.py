"""Basic tests for poker/game.py."""

import sys
sys.path.insert(0, sys.path[0] + "/..")

from poker.cards import Card, Deck
from poker.game import Player, HeadsUpGame, ACTIONS


class FakeBot:
    """Simple bot that always checks/calls and folds to raises."""

    def __init__(self):
        self.name = "TestBot"

    def decide(self, obs):
        if obs["to_call"] == 0:
            return ("check", 0)
        # Call unless pot is huge relative to stack.
        if obs["to_call"] >= obs["your_stack"]:
            return ("call", 0)
        return ("call", 0)


class AggressiveBot:
    """Bot that always raises."""

    def __init__(self):
        self.name = "AggroBot"

    def decide(self, obs):
        if obs["to_call"] == 0:
            # Bet half the pot.
            bet = max(obs["pot"] // 2, obs["min_raise"])
            return ("raise", bet)
        # Call or raise.
        if obs["to_call"] >= obs["bot_stack"]:
            return ("call", 0)
        return ("call", 0)


def test_actions_const():
    assert ACTIONS == {"fold", "check", "call", "raise"}


def test_player_init():
    p = Player("Alice", 500)
    assert p.name == "Alice"
    assert p.stack == 500
    assert p.hole == []
    assert p.folded is False
    assert p.current_bet == 0


def test_new_hand_deals():
    bot = FakeBot()
    game = HeadsUpGame(bot)
    game.new_hand()
    assert len(game.human.hole) == 2
    assert len(game.bot_player.hole) == 2
    assert game.pot == game.blind + game.big_blind  # SB + BB
    assert game.phase == "preflop"


def test_blinds_posted():
    bot = FakeBot()
    game = HeadsUpGame(bot)
    game.new_hand()
    # SB + BB posted.
    total_invested = (game.starting_stack - game.human.stack) + \
                     (game.starting_stack - game.bot_player.stack)
    assert total_invested == game.blind + game.big_blind


def test_dealer_alternates():
    bot = FakeBot()
    game = HeadsUpGame(bot)
    game.new_hand()
    first_dealer = game.dealer_idx
    game.new_hand()
    second_dealer = game.dealer_idx
    assert first_dealer != second_dealer


def play_to_end(game):
    """Drive a hand to completion by having the human auto-check/call."""
    result = game.play_hand()
    steps = 0
    while "is_yours" in result:
        action = "check" if result["to_call"] == 0 else "call"
        game.act(action, result["to_call"] if result["to_call"] > 0 else 0)
        result = game.play_hand()
        steps += 1
        if steps > 40:
            raise RuntimeError("Too many steps — possible infinite loop")
    return result


def test_play_hand_completes():
    bot = FakeBot()
    game = HeadsUpGame(bot)
    game.new_hand()
    result = play_to_end(game)
    assert "winner" in result
    assert "amount" in result
    assert "board" in result
    # Total stacks should equal starting stacks * 2.
    total = result["your_stack"] + result["bot_stack"]
    assert total == 2000


def test_multiple_hands():
    bot = FakeBot()
    game = HeadsUpGame(bot)
    for _ in range(10):
        game.new_hand()
        result = play_to_end(game)
        total = result["your_stack"] + result["bot_stack"]
        assert total == 2000, f"Chips leaked: {total}"


def test_aggressive_bot_hands():
    bot = AggressiveBot()
    game = HeadsUpGame(bot)
    for _ in range(10):
        game.new_hand()
        result = play_to_end(game)
        total = result["your_stack"] + result["bot_stack"]
        assert total == 2000, f"Chips leaked: {total}"


def test_state_dict():
    bot = FakeBot()
    game = HeadsUpGame(bot)
    game.new_hand()
    s = game.state()
    assert "board" in s
    assert "pot" in s
    assert "current_player" in s
    assert "to_call" in s
    assert "min_raise" in s
    assert "your_hand" in s
    assert "your_stack" in s
    assert "bot_stack" in s


def test_fold_ends_hand():
    """If human folds, bot wins the pot."""

    class FoldBot:
        def __init__(self):
            self.name = "FoldBot"

        def decide(self, obs):
            return ("check", 0)

    bot = FoldBot()
    game = HeadsUpGame(bot)
    game.new_hand()

    # Manually fold the human.
    game.human.folded = True
    result = play_to_end(game)
    assert result["winner"] == "FoldBot"


def test_all_in():
    """Player with small stack goes all-in."""

    class CallBot:
        def __init__(self):
            self.name = "CallBot"

        def decide(self, obs):
            if obs["to_call"] == 0:
                return ("check", 0)
            return ("call", 0)

    bot = CallBot()
    game = HeadsUpGame(bot)
    game.human.stack = 15  # Less than the big blind
    initial_total = game.human.stack + game.bot_player.stack
    game.new_hand()
    result = play_to_end(game)
    total = result["your_stack"] + result["bot_stack"]
    assert total == initial_total, f"Chips leaked: {total} != {initial_total}"
    assert result["amount"] == 30


def test_bot_responds_to_all_in():
    """Bot gets a turn to call when the human shoves all-in."""

    class CallingBot:
        def __init__(self):
            self.name = "CallingBot"
            self.calls = []

        def decide(self, obs):
            self.calls.append(obs["to_call"])
            if obs["to_call"] == 0:
                return ("check", 0)
            return ("call", 0)

    bot = CallingBot()
    game = HeadsUpGame(bot)
    game.new_hand()
    result = game.play_hand()
    assert result["is_yours"]
    game.act("raise", 1000)
    result = play_to_end(game)
    assert bot.calls[0] == 980
    assert result["your_stack"] + result["bot_stack"] == 2000


if __name__ == "__main__":
    test_actions_const()
    print("PASS: test_actions_const")
    test_player_init()
    print("PASS: test_player_init")
    test_new_hand_deals()
    print("PASS: test_new_hand_deals")
    test_blinds_posted()
    print("PASS: test_blinds_posted")
    test_dealer_alternates()
    print("PASS: test_dealer_alternates")
    test_play_hand_completes()
    print("PASS: test_play_hand_completes")
    test_multiple_hands()
    print("PASS: test_multiple_hands")
    test_aggressive_bot_hands()
    print("PASS: test_aggressive_bot_hands")
    test_state_dict()
    print("PASS: test_state_dict")
    test_fold_ends_hand()
    print("PASS: test_fold_ends_hand")
    test_all_in()
    print("PASS: test_all_in")
    test_bot_responds_to_all_in()
    print("PASS: test_bot_responds_to_all_in")
    print("\nAll tests passed!")
