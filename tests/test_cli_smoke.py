import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from poker.game import HeadsUpGame
from bot.adaptive import AdaptiveBot

bot = AdaptiveBot(name="Bot")
game = HeadsUpGame(bot)

for hand_num in range(5):
    game.new_hand()
    print(f"\n=== Hand {hand_num+1} ===")
    print(f"Human: {[str(c) for c in game.human.hole]}")

    while True:
        result = game.play_hand()
        if "is_yours" not in result or not result.get("is_yours"):
            # Hand finished — has 'winner' key (no 'phase')
            print(f"HAND COMPLETE: winner={result['winner']}, pot={result['amount']}")
            print(f"Board: {result['board']}")
            print(f"Stacks — You: {result['your_stack']}, Bot: {result['bot_stack']}")
            break
        # Human turn (obs dict has 'phase' and 'is_yours')
        tc = result["to_call"]
        phase = result["phase"]
        pot = result["pot"]
        print(f"  Human turn: to_call={tc}, pot={pot}, phase={phase}")
        if tc > 0:
            game.act("call", tc)
        else:
            game.act("check", 0)

    bot.observe({
        "human_entered": not game.human.folded,
        "human_aggressive": False,
    })

print("\nAll hands completed. Bot style:", bot.style)
