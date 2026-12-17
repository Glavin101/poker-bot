"""CLI heads-up poker table — play against an adaptive bot."""

from poker.game import HeadsUpGame
from bot.adaptive import AdaptiveBot

HELP = ("fold / check / call / raise <amount> (or just a number to raise). "
        "Type 'quit' to stop.")


def format_hand_result(result):
    """Print the outcome of a finished hand."""
    print(f"\n{'=' * 44}")
    if result["winner"] == "You":
        print(f"  You win the pot of {result['amount']} chips.")
    else:
        print(f"  Bot wins the pot of {result['amount']} chips.")
    print(f"{'=' * 44}\n")


def prompt_action(state, to_call):
    """Ask the human what to do. Returns (action, amount)."""
    while True:
        print(f"\nPot: {state['pot']}  |  You: {state['your_stack']} chips  |  "
              f"Bot: {state['bot_stack']} chips")
        print(f"Your cards: {' '.join(state['your_hand'])}")
        if state['board']:
            print(f"Board: {' '.join(state['board'])}   [{state['phase']}]")
        else:
            print(f"Board: (empty)   [{state['phase']}]")

        if to_call > 0:
            print(f"To call: {to_call}")
        raw = input(f"> (fold/check/call/raise<amt>) [help for hints]: ").strip().lower()

        if raw in ("quit", "q"):
            return ("quit", 0)
        if raw in ("help", "h", "?"):
            print(HELP)
            continue
        if raw == "check":
            if to_call > 0:
                print(f"Can't check — need to call {to_call}.")
                continue
            return ("check", 0)
        if raw == "fold":
            return ("fold", 0)
        if raw == "call":
            return ("call", to_call)
        if raw.startswith("raise"):
            parts = raw.split()
            try:
                amount = int(parts[1]) if len(parts) > 1 else state["min_raise"]
            except (IndexError, ValueError):
                print(f"Bad raise. Use 'raise <amount>' (min {state['min_raise']}).")
                continue
            return ("raise", amount)
        # A bare number means raise.
        try:
            amount = int(raw)
            return ("raise", amount)
        except ValueError:
            print(f"Unrecognized '{raw}'. Try fold/check/call/raise<amount> or 'help'.")


def main():
    bot = AdaptiveBot(name="Bot")
    game = HeadsUpGame(bot)

    print("Heads-up No-Limit Hold'em")
    print(f"Blinds: {game.blind}/{game.big_blind}   Starting stack: {game.starting_stack}")
    print(HELP)

    try:
        while True:
            game.new_hand()
            dealer = "You" if game.dealer_idx == 0 else "Bot"
            print(f"\n{'─' * 44}")
            print(f"New hand — dealer: {dealer}")

            human_entered = False
            human_raised = False
            result = None

            while True:
                result = game.play_hand()
                # If the hand is over, play_hand() returns a final result.
                if "is_yours" not in result:
                    break
                action, amount = prompt_action(result, result["to_call"])
                if action == "quit":
                    print("\nYou quit. Thanks for playing!")
                    return
                if action == "raise":
                    human_raised = True
                    human_entered = True
                elif action == "call" and amount > 0:
                    human_entered = True
                game.act(action, amount)

            hand_result = {
                "winner": result["winner"],
                "amount": result["amount"],
                "board": result["board"],
                "your_stack": result["your_stack"],
                "bot_stack": result["bot_stack"],
                "pot": result["pot"],
                "your_hand": result.get("your_hand", []),
                "human_entered": human_entered,
                "human_aggressive": human_raised,
                "human_won": result["winner"] == "You",
                "went_to_showdown": False,
            }
            bot.observe(hand_result)
            format_hand_result(hand_result)
            print(f"Bot's read: {bot.personality}")
    except (KeyboardInterrupt, EOFError):
        print("\n\nGame over. Thanks for playing!")


if __name__ == "__main__":
    main()
