"""Adaptive poker bot that reads opponent tendencies and adjusts strategy."""

import random
from poker.cards import Card
from poker.evaluator import evaluate_best


def _to_cards(entries):
    """Turn 'As'/'Kh' style strings back into Card objects."""
    cards = []
    for e in entries:
        if isinstance(e, Card):
            cards.append(e)
        elif isinstance(e, str) and len(e) == 2:
            cards.append(Card(e[0], e[1]))
    return cards


class AdaptiveBot:
    """Heads-up bot that adapts to the human's play style over time."""

    def __init__(self, name="Bot", stack=1000):
        self.name = name
        self.stack = stack

        # Opponent tracking (updated via observe())
        self._hands_seen = 0
        self._entered_pots = 0
        self._raised_or_bet = 0
        self._checked_or_called = 0
        self._showdowns = 0
        self._wins_at_showdown = 0

        # Derived tendencies (recomputed on observe)
        self.vpip = 0.5           # how often opponent enters pots
        self.aggression = 0.3     # how often they bet/raise vs check/call
        self.passivity = 0.7      # inverse of aggression
        self.tightness = 0.5      # how selective they are

        self.personality = "Unknown — watching..."
        self.style = "neutral"

    def _update_reads(self):
        if self._hands_seen < 3:
            return
        self.vpip = self._entered_pots / self._hands_seen
        self.aggression = (self._raised_or_bet / max(1, self._entered_pots))
        self.passivity = 1.0 - self.aggression
        if self._showdowns > 0:
            self._wins_at_showdown_rate = self._wins_at_showdown / self._showdowns
        else:
            self._wins_at_showdown_rate = 0.5

        # Classify style
        if self.passivity > 0.6 and self.vpip < 0.4:
            self.style = "passive-tight"
            self.personality = f"Passive tight — enters {self.vpip:.0%} of pots, rarely raises."
        elif self.passivity > 0.6 and self.vpip >= 0.4:
            self.style = "passive-loose"
            self.personality = f"Passive loose — calls too much ({self.vpip:.0%} VPIP), avoids raising."
        elif self.aggression > 0.5 and self.vpip < 0.35:
            self.style = "aggressive-tight"
            self.personality = f"Aggressive tight — raises {self.aggression:.0%} when in pots, selective."
        elif self.aggression > 0.5 and self.vpip >= 0.35:
            self.style = "aggressive-loose"
            self.personality = f"Aggressive loose — raises {self.aggression:.0%}, plays wide ({self.vpip:.0%} VPIP)."
        else:
            self.style = "balanced"
            self.personality = f"Balanced — moderate aggression and selectivity."

    def observe(self, hand_result):
        """Update opponent model after a completed hand.

        Expects hand_result dict with keys like:
          - 'human_entered': bool (did they voluntarily enter the pot)
          - 'human_aggressive': bool (did they raise or bet at some point)
          - 'human_won': bool
          - 'went_to_showdown': bool
        Falls back to sensible defaults if keys are missing.
        """
        self._hands_seen += 1

        entered = hand_result.get("human_entered", True)
        aggressive = hand_result.get("human_aggressive", False)
        won = hand_result.get("human_won", False)
        showdown = hand_result.get("went_to_showdown", False)

        if entered:
            self._entered_pots += 1
        if aggressive:
            self._raised_or_bet += 1
        else:
            self._checked_or_called += 1
        if showdown:
            self._showdowns += 1
            if won:
                self._wins_at_showdown += 1

        self._update_reads()

    def _hand_strength(self, obs):
        """Evaluate bot's hand strength (0.0–1.0) using evaluate_best."""
        hole = obs.get("bot_hole") or obs.get("your_hand") or []
        board = obs.get("board") or []
        all_cards = _to_cards(list(hole) + list(board))
        if not all_cards:
            return 0.5

        score = evaluate_best(all_cards)
        category = score[0] if isinstance(score, tuple) else 0

        # Map category to 0–1 scale
        # 0=high card (weak), 1=pair, 2=two pair, 3=trips, 4=straight,
        # 5=flush, 6=full house, 7=quads, 8=straight flush, 9=royal
        if category <= 0:
            return 0.15
        elif category == 1:
            tiebreak = score[1][0] if len(score) > 1 and score[1] else 0
            # Pair strength depends on rank
            if isinstance(tiebreak, int):
                return 0.3 + min(0.2, tiebreak * 0.02)
            return 0.35
        elif category == 2:
            return 0.6
        elif category >= 3:
            return 0.75 + (category - 3) * 0.05

        return 0.4

    def decide(self, obs):
        """Decide bot's action given current game state.

        obs dict keys consumed:
          - 'to_call': int (amount needed to call)
          - 'min_raise': int (minimum raise amount)
          - 'pot': int
          - 'board': list[Card]
          - 'bot_hole' or 'your_hand': list[Card] (bot's hole cards)
          - 'bot_stack': int
          - 'is_button': bool (whether bot is in position)

        Returns (action, bet_amount) where action in fold/check/call/raise.
        """
        to_call = obs.get("to_call", 0)
        min_raise = obs.get("min_raise", 20)
        pot = obs.get("pot", 40)
        bot_stack = obs.get("bot_stack", self.stack)

        strength = self._hand_strength(obs)
        is_position = obs.get("is_button", False)

        # Adjust aggression based on opponent reads
        aggro_mod = 0.0
        if self.style.startswith("passive"):
            # Opponent is passive → bot can steal more aggressively
            aggro_mod = 0.15
        elif self.style.startswith("aggressive"):
            # Opponent is aggressive → tighten up, trap with strong hands
            aggro_mod = -0.1
        # Adjust for position
        if is_position:
            aggro_mod += 0.08

        effective_strength = strength + aggro_mod

        # Clamp raise to stack
        max_raise = bot_stack

        # Decision logic
        if to_call == 0:
            # Free to check or bet
            if effective_strength > 0.7:
                # Strong hand — bet for value
                raise_amt = min(max(min_raise, pot // 2), max_raise)
                return ("raise", raise_amt)
            elif effective_strength > 0.45 and self.style.startswith("passive"):
                # Opponent passive — semi-bluff or thin value
                if random.random() < 0.3:
                    raise_amt = min(max(min_raise, pot // 3), max_raise)
                    return ("raise", raise_amt)
            # Check
            return ("check", 0)

        else:
            # Facing a bet — need to fold, call, or raise
            if effective_strength < 0.2 and to_call > pot * 0.4:
                return ("fold", 0)
            elif effective_strength < 0.3:
                # Weak hand facing pressure — usually fold unless cheap
                if to_call <= pot * 0.15:
                    return ("call", to_call)
                return ("fold", 0)
            elif effective_strength > 0.75:
                # Very strong — raise for value
                raise_amt = min(max(min_raise, int(pot * 0.6)), max_raise)
                return ("raise", raise_amt)
            elif effective_strength > 0.55:
                # Decent hand — call or sometimes raise
                if random.random() < (0.3 + aggro_mod):
                    raise_amt = min(max(min_raise, int(pot * 0.5)), max_raise)
                    return ("raise", raise_amt)
                return ("call", to_call)
            else:
                # Marginal — call if cheap, fold otherwise
                if to_call <= pot * 0.25:
                    return ("call", to_call)
                return ("fold", 0)

    def __repr__(self):
        return f"AdaptiveBot({self.name!r}, style={self.style!r})"