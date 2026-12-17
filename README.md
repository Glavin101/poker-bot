# Heads-Up Poker Bot

A terminal heads-up No-Limit Hold'em game. You play against a bot that tracks how often you enter pots and raise, then adjusts its own aggression and raise thresholds.

## Run

Requires Python 3.10 or newer and no third-party packages.

```bash
python main.py
```

At each prompt type `fold`, `check`, `call`, `raise <amount>` (or a bare number), `help`, or `quit`. Blinds are 10/20 and both players start with 1000 chips. Hands repeat until you quit or interrupt the program with Ctrl+C; stacks reaching zero do not end the session.

## How the bot adapts

The bot counts how often you enter a pot and how often you raise. After at least three hands it classifies your play as passive or aggressive, tight or loose, and applies an aggression modifier that changes its raise and fold thresholds. The strategy is a few counters and fixed rules, not machine learning.

## Project layout

```
main.py             terminal table and game loop
poker/cards.py      Card and Deck
poker/evaluator.py  hand ranking and self-test
poker/game.py       heads-up engine
bot/adaptive.py     adaptive bot
tests/              plain-assert scripts
```

The engine and bot are separate modules, so you can replace `bot/adaptive.py` without changing the rules.

## Tests

Run each check directly with Python from the repo root:

```bash
python poker/evaluator.py
python tests/test_game.py
python tests/test_step_through.py
python tests/test_cli_smoke.py
```

They use plain asserts and no test framework.

## Limits

- Bet sizing is fixed fractions of the pot and capped at the remaining stack.
- There is no rake, hand history, or split-pot rule: a tied showdown awards the pot to You.
- Preflop hand strength is not evaluated; the bot treats every two-card hand as weak until the board appears.
