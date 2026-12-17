"""Heads-up no-limit Hold'em game engine."""

from poker.cards import Deck, Card
from poker.evaluator import evaluate_best

ACTIONS = {"fold", "check", "call", "raise"}


class Player:
    """A single player at the table."""

    def __init__(self, name: str, stack: int):
        self.name = name
        self.stack = stack
        self.hole: list[Card] = []
        self.folded = False
        self.current_bet = 0
        self.acted = False  # has acted this betting round


class HeadsUpGame:
    """Heads-up no-limit Hold'em engine.

    The bot is always players[1]; the human is players[0].
    """

    blind = 10  # small blind
    big_blind = 20
    starting_stack = 1000
    ACTIONS = ACTIONS

    def __init__(self, bot):
        self.bot = bot
        self.deck = Deck()
        bot_name = getattr(bot, "name", "Bot")
        self.human = Player("You", self.starting_stack)
        self.bot_player = Player(bot_name, self.starting_stack)
        self.players = [self.human, self.bot_player]

        self.board: list[Card] = []
        self.pot = 0
        self.current_idx = 0
        self.dealer_idx = 1
        self.phase = "preflop"
        self.to_call = 0
        self.min_raise = self.big_blind
        self._last_was_raise = False

    def new_hand(self):
        """Shuffle, alternate dealer/blind positions, deal two cards each."""
        self.dealer_idx = 1 - self.dealer_idx
        sb_player = self.players[self.dealer_idx]
        bb_player = self.players[1 - self.dealer_idx]

        self.deck.reset()
        self.deck.shuffle()

        for p in self.players:
            p.hole = []
            p.folded = False
            p.current_bet = 0
            p.acted = False

        self.human.hole = self.deck.deal(2)
        self.bot_player.hole = self.deck.deal(2)

        self.board = []
        self.pot = 0
        self.phase = "preflop"
        self.min_raise = self.big_blind
        self._last_was_raise = False

        sb_amt = min(self.blind, sb_player.stack)
        bb_amt = min(self.big_blind, bb_player.stack)
        sb_player.stack -= sb_amt
        sb_player.current_bet = sb_amt
        bb_player.stack -= bb_amt
        bb_player.current_bet = bb_amt
        self.pot = sb_amt + bb_amt
        # BB's bet is "in" preflop; they only need to act if the SB raises.
        bb_player.acted = True

        # Heads-up: SB (the button) acts first preflop.
        self.current_idx = self.dealer_idx
        self.to_call = bb_player.current_bet - sb_player.current_bet

    def state(self) -> dict:
        """Return a snapshot of the current game state for the human."""
        return {
            "board": [str(c) for c in self.board],
            "pot": self.pot,
            "current_player": self.players[self.current_idx].name,
            "to_call": self.to_call,
            "min_raise": self.min_raise,
            "your_hand": [str(c) for c in self.human.hole],
            "your_stack": self.human.stack,
            "bot_stack": self.bot_player.stack,
            "phase": self.phase,
            "your_bet": self.human.current_bet,
            "bot_bet": self.bot_player.current_bet,
        }

    def play_hand(self) -> dict:
        """Run a full hand through all betting rounds. Returns result dict.

        If it is the human's turn, returns an obs dict with 'is_yours'=True
        instead of a final result. The caller should then invoke act(action, amount)
        and call play_hand() again.
        """
        while True:
            active = [p for p in self.players if not p.folded]
            if len(active) == 1:
                return self._finish_hand()

            while not self._betting_round_done():
                player = self.players[self.current_idx]

                if player.folded or player.stack == 0:
                    self._last_was_raise = False
                    self.current_idx = 1 - self.current_idx
                    continue

                obs = self.state()
                obs["is_yours"] = (self.current_idx == 0)
                # Give the bot visibility of its own cards and position.
                obs["bot_hole"] = [str(c) for c in self.bot_player.hole]
                obs["is_button"] = (self.current_idx == self.dealer_idx)

                if self.current_idx == 1:
                    action, bet_amount = self.bot.decide(obs)
                    self._do_action(player, action, bet_amount)
                else:
                    return obs

            if self.phase == "river":
                return self._finish_hand()

            self._advance_phase()

    def act(self, action: str, bet_amount: int = 0):
        """Inject a human action. Call after play_hand() returns an obs dict."""
        player = self.players[self.current_idx]
        self._do_action(player, action, bet_amount)

    def _betting_round_done(self) -> bool:
        """True when all active players have matched bets and acted."""
        active = [p for p in self.players if not p.folded]
        if len(active) <= 1:
            return True
        # Both all-in, or one all-in with bets already matched.
        if all(p.stack == 0 for p in active):
            return True
        if (self.human.stack == 0 or self.bot_player.stack == 0) and \
                self.human.current_bet == self.bot_player.current_bet:
            return True
        # Every player who still has chips must have acted.
        if any(p.stack > 0 and not p.acted for p in active):
            return False
        # If bets differ, the player with chips left must still match or fold.
        if self.human.current_bet != self.bot_player.current_bet:
            low = min(active, key=lambda p: p.current_bet)
            return low.stack == 0
        if self._last_was_raise:
            return False
        return True

    def _return_uncalled(self):
        """Return the unmatched part of a bet to its owner."""
        if self.human.current_bet == self.bot_player.current_bet:
            return
        if self.human.current_bet > self.bot_player.current_bet:
            high, low = self.human, self.bot_player
        else:
            high, low = self.bot_player, self.human
        excess = high.current_bet - low.current_bet
        high.stack += excess
        high.current_bet = low.current_bet
        self.pot -= excess

    def _advance_phase(self):
        """Move to the next betting phase and deal board cards."""
        self._return_uncalled()
        if self.phase == "preflop":
            self.board.extend(self.deck.deal(3))
            self.phase = "flop"
        elif self.phase == "flop":
            self.board.append(self.deck.deal(1)[0])
            self.phase = "turn"
        elif self.phase == "turn":
            self.board.append(self.deck.deal(1)[0])
            self.phase = "river"

        # Reset per-round bet tracking (pot already has all chips from _do_action).
        for p in self.players:
            p.current_bet = 0
            p.acted = False

        self.to_call = 0
        self.min_raise = self.big_blind
        self._last_was_raise = False

        # Postflop: button (SB) acts first.
        self.current_idx = self.dealer_idx

    def _do_action(self, player, action, bet_amount):
        """Apply an action and advance the turn."""
        opponent = self.players[1 - self.players.index(player)]
        self._last_was_raise = False
        player.acted = True

        if action == "fold":
            player.folded = True
            self.current_idx = 1 - self.current_idx

        elif action == "check":
            self.current_idx = 1 - self.current_idx

        elif action == "call":
            call_amt = min(self.to_call, player.stack)
            player.stack -= call_amt
            player.current_bet += call_amt
            self.pot += call_amt
            self.to_call = 0
            self.current_idx = 1 - self.current_idx

        elif action == "raise":
            # bet_amount is the total amount player wants to put in this round.
            raise_to = max(bet_amount, player.current_bet + self.min_raise)
            raise_to = min(raise_to, player.stack + player.current_bet)
            actual = raise_to - player.current_bet
            player.stack -= actual
            player.current_bet = raise_to
            self.pot += actual
            self.to_call = max(raise_to - opponent.current_bet, 0)
            self.min_raise = max(self.big_blind, raise_to - opponent.current_bet)
            self._last_was_raise = True
            # The opponent now needs to respond to the raise.
            if not opponent.folded:
                opponent.acted = False
            self.current_idx = 1 - self.current_idx

    def _finish_hand(self) -> dict:
        """Determine winner and award pot."""
        self._return_uncalled()
        active = [p for p in self.players if not p.folded]

        if len(active) == 1:
            winner = active[0]
        else:
            # Showdown: ensure full board is dealt.
            while self.phase != "river":
                self._advance_phase()
            scores = {}
            for p in active:
                all_cards = p.hole + self.board
                scores[p.name] = evaluate_best(all_cards)
            best = max(scores.values())
            winner_name = next(n for n, s in scores.items() if s == best)
            winner = next(p for p in active if p.name == winner_name)

        winner.stack += self.pot

        return {
            "winner": winner.name,
            "amount": self.pot,
            "board": [str(c) for c in self.board],
            "your_stack": self.human.stack,
            "bot_stack": self.bot_player.stack,
            "pot": self.pot,
        }
