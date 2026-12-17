# Poker Bot Contract

Heads-up Texas Hold'em poker bot. Python 3, standard library only. The user plays against an adaptive bot in a terminal.

## Files

- `poker/cards.py`: Card and Deck.
- `poker/evaluator.py`: hand evaluator and self-test.
- `poker/game.py`: heads-up game engine.
- `bot/adaptive.py`: adaptive bot strategy.
- `main.py`: CLI table entrypoint.
- `tests/`: plain-assert scripts, no framework.

## Card model

- `Card` has `.rank` (str in `23456789TJQKA`) and `.suit` (str in `shdc`).
- `str(card)` returns strings like `"As"`, `"Kh"`, `"Td"`, `"9c"`.
- `Deck` has `shuffle()`, `deal(n)`, and `reset()`.

## Hand evaluator

- `evaluate(cards) -> (category, tiebreakers)` for exactly 5 cards; higher is better.
- `category`: 0 high card through 9 royal flush.
- `hand_name(cards) -> str` returns names like `"Pair of Kings"`.
- `evaluate_best(cards)` picks the best 5 of 5-7 cards; returns `None` for fewer than 5.

## Game engine

- `Player`: `.name`, `.stack`, `.hole`, `.folded`, `.current_bet`, `.acted`.
- `HeadsUpGame(bot)`:
  - `blind = 10`, `big_blind = 20`, `starting_stack = 1000`, `ACTIONS`.
  - `new_hand()` shuffles, alternates the dealer, deals 2 cards each, posts blinds.
  - `play_hand()` advances until the human must act or the hand finishes; returns an obs with `is_yours` on the human's turn, otherwise `{winner, amount, board, your_stack, bot_stack, pot}`.
  - `act(action, bet_amount=0)` applies the human action after `play_hand()` returns an obs.
  - `state()` returns a snapshot with board, pot, current_player, to_call, min_raise, your_hand, your_stack, bot_stack, phase, your_bet, bot_bet.
  - The bot obs adds `bot_hole` and `is_button`.
- Betting: heads-up no-limit; button/SB acts first preflop and postflop; unmatched all-in excess is returned to its owner.

## Adaptive bot

- `AdaptiveBot(name="Bot", stack=1000)`.
- `decide(obs) -> (action, bet_amount)` with action in fold/check/call/raise.
- `observe(hand_result)` expects `human_entered` and `human_aggressive`; updates counters and style after 3 hands.
- `style` and `personality` describe the current read. Strategy is counters and fixed rules, no ML.

## CLI

- `python main.py` runs the table against `AdaptiveBot`.
- Prompts for fold/check/call/raise; prints board, cards, pot, stacks, result, and bot read. Handles invalid input, `quit`, Ctrl+C, EOF.

## Checks

- Code runs with `python main.py`.
- Tests are plain scripts with asserts; run them directly.
