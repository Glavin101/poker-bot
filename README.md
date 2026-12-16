# Heads-Up Poker Bot

A small terminal poker game where you play heads-up No-Limit Texas Hold'em against a bot that watches how you play and changes its own style to match.

## What it does

You and the bot each get two cards and play a real hand: blinds, the flop, turn, and river, betting on every street, showdown if it goes all the way. The bot doesn't play a fixed strategy. It keeps a running read on your tendencies and adjusts:

- Play loose and passive (call too much, rarely raise) and it gets more aggressive. It'll steal your blinds, raise with weaker hands, and bluff more.
- Play tight and aggressive (fold a lot, fire raises) and it tightens up, waits for strong hands, and tries to trap you.

No neural net or anything fancy, just a handful of counters (how often you enter pots, how often you bet or raise) feeding a simple set of rules. It's enough to make the bot feel like it's adapting to you.

## Getting started

Requires Python 3.10+. No dependencies.

```bash
python main.py
```

That's it. Type your action at each prompt:

```
fold            muck your cards
check           pass when no one has bet
call            match the current bet
raise 60        put in a raise of 60
help            show these hints
quit            leave the table
```

Blinds are 10/20 and you each start with 1000 chips. Play until you or the bot are out of chips, or just leave whenever.

## Project layout

```
main.py             the terminal table and game loop
poker/cards.py      Card and Deck
poker/evaluator.py  hand-ranking logic (with a self-test)
poker/game.py       the heads-up engine: betting rounds, blinds, showdown
bot/adaptive.py     the bot, including its read on you
tests/              plain-python smoke tests (no framework)
```

The engine and the bot are split apart on purpose, so you could swap in your own strategy without touching the rules, or use the engine headlessly to run bots against each other.

## Running the tests

```bash
python poker/evaluator.py      # hand-evaluator self-check
python tests/test_game.py      # engine tests
python tests/test_step_through.py
python tests/test_cli_smoke.py
```

## Notes

- Standard heads-up rule: the button posts the small blind and acts first preflop, then first postflop.
- A short all-in is handled without losing chips. The pot is always fully accounted for (the tests assert this).
- This is a learning toy, not a serious poker engine. Bet sizing is simplistic and there's no rake or hand-history file. Contributions welcome.
