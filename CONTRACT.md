# Poker Bot — Build Contract

Heads-up (2 player) Texas Hold'em poker bot. Python 3, **stdlib only** (no external deps).
The user plays against an adaptive bot at a terminal/CLI "table".

## Layout & file ownership
- `poker/__init__.py` — package marker (empty). **Agent A**
- `poker/cards.py` — Card, Deck. **Agent A**
- `poker/evaluator.py` — hand evaluator. **Agent A**
- `poker/game.py` — heads-up game engine. **Agent B**
- `bot/__init__.py` — package marker (empty). **Agent C**
- `bot/adaptive.py` — adaptive bot strategy. **Agent C**
- `main.py` — CLI heads-up table entrypoint. **Agent D**
- `tests/` — optional lightweight tests (no test framework; use plain asserts in `if __name__`).

## Card model (shared, Agent A defines, others consume)
- `Card` object with `.rank` (str in `23456789TJQKA`) and `.suit` (str in `shdc`).
- `str(card)` returns compact string like `"As"`, `"Kh"`, `"Td"`, `"9c"`.
- `Deck` with `shuffle()` and `deal(n) -> list[Card]`, `reset()`.

## Hand evaluator (Agent A, consumed by B and C)
- `evaluate(cards: list[Card]) -> tuple` returns a comparable score: `(category:int, tiebreakers:tuple)`.
  Higher is better. `category` 0=high card ... 8=straight flush, 9=royal flush.
- `hand_name(cards: list[Card]) -> str` returns human readable name e.g. `"Pair of Kings"`, `"Flush"`.
- `evaluate_best(cards) -> tuple` — picks best 5 of 5-7 cards (hole + board).
- Must handle exactly 5, 6, or 7 cards in `evaluate_best`.

## Game engine (Agent B, consumed by C and D)
- `class Player` — `.name`, `.stack`, `.hole` (list[Card]), `.folded`, `.current_bet`.
- `class HeadsUpGame`:
  - `__init__(self, bot)` — bot has `.decide(obs) -> (action, bet_amount)`.
  - `new_hand()` — shuffle, blind positions alternate, deal 2 to each.
  - `play_hand() -> dict` — runs a full hand (preflop, flop, turn, river, showdown), returns result `{winner, amount, board, ...}`.
  - `.state()` — dict snapshot: `{board, pot, current_player, to_call, min_raise, your_hand, your_stack, bot_stack, ...}`.
  - Public constants `ACTIONS = {"fold","check","call","raise"}` and `.blind`, `.starting_stack`.
  - Uses `evaluator.evaluate_best` to decide winner at showdown.
- Betting: heads-up. Small blind acts first preflop, then big blind. Postflop the button acts first. Standard no-limit. Keep it correct but not over-engineered.

## Adaptive bot (Agent C, consumed by D)
- `class AdaptiveBot`:
  - `__init__(self, name="Bot", stack=...)`.
  - `decide(obs: dict) -> (action:str, bet_amount:int)` — action in `fold/check/call/raise`.
  - **Adapts to opponent tendencies.** Tracks the human's observed play (VPIP / how often they enter, aggression / how often they bet/raise, passivity, tightness).
  - **Example behavior:** if the opponent is passive → bot plays more aggressive (steals blinds, raises weak hands); if opponent is aggressive → bot tightens up and traps with strong hands.
  - `observe(hand_result)` — called after each hand with what the human did, updates internal model.
  - `personality` / `style` attribute describing current read on opponent.
- Keep logic simple, readable heuristics — no ML.

## CLI table (Agent D, consumes B and C)
- `main.py` runnable via `python main.py`.
- Loop of hands: show board, your cards, pot, stacks. Prompt human for action (fold/check/call/raise + amount). Call `game.play_hand()` or step through. Print ASCII-ish table with `cards.py` card strings.
- Show hand results, winner, stack changes. Handle buy-in / chips. Graceful exit (Ctrl+C / `quit`).
- The human is always the same seat; bot is the opponent. Use `AdaptiveBot` as the bot.
- Keep it playable and clear, but the UI can be simple terminal text.

## Quality bar
- Code runs with `python main.py` (no errors, importable).
- Handles invalid input gracefully.
- Clear, plain code with minimal comments. Docstrings where helpful.
- No AI-slop prose in code comments.
