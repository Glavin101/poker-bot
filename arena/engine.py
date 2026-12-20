"""Local headless simulator implementing Chipzen heads-up NLHE rules.

Fixed blinds (5/10), 1000-chip stack reset each hand, dealer rotates each
hand, button/SB acts first preflop, BB acts first postflop. Each hand is an
independent 1000-chip deal so every pair can play exactly 100 hands.
"""

from __future__ import annotations

from arena.protocol import ALL_CARDS, Action, GameState
from arena.evaluator_fast import evaluate, category

STARTING_STACK = 1000
SMALL_BLIND = 5
BIG_BLIND = 10

_RANK_NAMES = {
    0: "High Card", 1: "Pair", 2: "Two Pair", 3: "Three of a Kind",
    4: "Straight", 5: "Flush", 6: "Full House", 7: "Four of a Kind",
    8: "Straight Flush", 9: "Straight Flush",
}


def _round_done(folded, stacks, acted, street_bet, current_bet) -> bool:
    active = [s for s in (0, 1) if not folded[s]]
    if len(active) == 1:
        return True
    for s in active:
        if stacks[s] > 0 and not (acted[s] and street_bet[s] >= current_bet):
            return False
    return True


def _split_pot(pot: int, winners: list[int], dealer: int) -> dict[int, int]:
    n = len(winners)
    base = pot // n
    rem = pot % n
    order = sorted(winners, key=lambda s: (s - dealer - 1) % 2)
    payout = {s: base for s in winners}
    for i in range(rem):
        payout[order[i]] += 1
    return payout


def play_hand(bots, hand_number: int, rng) -> dict:
    """Play one heads-up hand. bots is [seat0_bot, seat1_bot]."""
    dealt = rng.sample(ALL_CARDS, 9)
    holes = (list(dealt[0:2]), list(dealt[2:4]))
    board_cards = list(dealt[4:9])

    stacks = [STARTING_STACK, STARTING_STACK]
    contrib = [0, 0]
    street_bet = [0, 0]
    folded = [False, False]
    acted = [False, False]

    dealer = (hand_number - 1) % 2
    sb_seat = dealer
    bb_seat = 1 - dealer

    history = []

    def post(seat, action, amount):
        stacks[seat] -= amount
        street_bet[seat] += amount
        contrib[seat] += amount
        history.append({"seat": seat, "action": action, "amount": amount,
                        "phase": "preflop", "is_timeout": False})

    sb_amt = min(SMALL_BLIND, stacks[sb_seat])
    post(sb_seat, "post_small_blind", sb_amt)
    bb_amt = min(BIG_BLIND, stacks[bb_seat])
    post(bb_seat, "post_big_blind", bb_amt)

    pot = sb_amt + bb_amt
    phase = "preflop"
    board: list = []
    current_bet = BIG_BLIND
    last_full_raise = BIG_BLIND
    next_to_act = sb_seat

    for seat, bot in enumerate(bots):
        if hasattr(bot, "seat"):
            bot.seat = seat
        bot.on_hand_start(hand_number, holes[seat])

    winner_seats: list[int] = []
    showdown: list[dict] = []
    hand_over = False

    while not hand_over:
        if _round_done(folded, stacks, acted, street_bet, current_bet):
            active = [s for s in (0, 1) if not folded[s]]
            if len(active) == 1:
                hand_over = True
                break
            if phase == "river":
                hand_over = True
                break
            if stacks[0] == 0 or stacks[1] == 0:
                # Someone is all-in and bets are matched: run out the board.
                board = list(board_cards)
                phase = "river"
                hand_over = True
                break
            # Advance to next street.
            if phase == "preflop":
                board = list(board_cards[:3])
                phase = "flop"
            elif phase == "flop":
                board = list(board_cards[:4])
                phase = "turn"
            else:
                board = list(board_cards[:5])
                phase = "river"
            street_bet = [0, 0]
            current_bet = 0
            last_full_raise = BIG_BLIND
            acted = [False, False]
            next_to_act = bb_seat
            continue

        actor = next_to_act
        while folded[actor] or stacks[actor] == 0:
            actor = 1 - actor
        opp = 1 - actor

        to_call = max(current_bet - street_bet[actor], 0)
        min_raise = current_bet + last_full_raise
        max_raise = street_bet[actor] + stacks[actor]
        can_raise = (not folded[opp]) and stacks[opp] > 0 and stacks[actor] > 0
        valid = ["check"] if to_call == 0 else ["fold", "call"]
        if can_raise:
            valid.append("raise")

        state = GameState(
            hand_number=hand_number,
            phase=phase,
            hole_cards=holes[actor],
            board=board,
            pot=pot,
            your_stack=stacks[actor],
            opponent_stacks=[stacks[opp]],
            your_seat=actor,
            dealer_seat=dealer,
            to_call=to_call,
            min_raise=min_raise,
            max_raise=max_raise,
            valid_actions=valid,
            action_history=history,
        )
        action = bots[actor].decide(state)
        act = action.action
        amount = action.amount
        is_timeout = False

        if act == "all_in":
            if "raise" in valid:
                act = "raise"
                amount = max_raise
            elif "call" in valid:
                act = "call"
            elif "check" in valid:
                act = "check"
            else:
                act = "fold"

        if act not in valid:
            is_timeout = True
            act = "check" if "check" in valid else "fold"
            amount = 0
        elif act == "raise":
            lo = min(min_raise, max_raise)
            amount = int(amount)
            if amount < lo:
                amount = lo
            elif amount > max_raise:
                amount = max_raise

        if act == "fold":
            folded[actor] = True
            history.append({"seat": actor, "action": "fold", "amount": 0,
                            "phase": phase, "is_timeout": is_timeout})
            hand_over = True
            break

        if act == "check":
            history.append({"seat": actor, "action": "check", "amount": 0,
                            "phase": phase, "is_timeout": is_timeout})
            acted[actor] = True
            next_to_act = opp
            continue

        if act == "call":
            call_amt = min(to_call, stacks[actor])
            stacks[actor] -= call_amt
            street_bet[actor] += call_amt
            contrib[actor] += call_amt
            pot += call_amt
            acted[actor] = True
            history.append({"seat": actor, "action": "call", "amount": call_amt,
                            "phase": phase, "is_timeout": is_timeout})
            next_to_act = opp
            continue

        # raise
        prev_bet = current_bet
        raise_to = amount
        actual = raise_to - street_bet[actor]
        stacks[actor] -= actual
        street_bet[actor] = raise_to
        contrib[actor] += actual
        pot += actual
        history.append({"seat": actor, "action": "raise", "amount": raise_to,
                        "phase": phase, "is_timeout": is_timeout})
        current_bet = max(current_bet, raise_to)
        inc = raise_to - prev_bet
        full_raise = raise_to > prev_bet and inc >= last_full_raise
        if full_raise:
            last_full_raise = inc
            acted[opp] = False
        acted[actor] = True
        next_to_act = opp

    active = [s for s in (0, 1) if not folded[s]]
    if len(active) == 1:
        winner_seats = active
    else:
        board = list(board_cards)
        phase = "river"
        scores = {s: evaluate(holes[s] + board) for s in active}
        best = max(scores.values())
        winner_seats = [s for s in active if scores[s] == best]
        for s in active:
            showdown.append({
                "seat": s,
                "hole_cards": [str(c) for c in holes[s]],
                "hand_rank": _RANK_NAMES[category(scores[s])],
            })

    # Return uncalled excess, settle the matched pot.
    matched = min(contrib)
    excess = max(contrib) - matched
    if excess > 0:
        payer = 0 if contrib[0] > contrib[1] else 1
        stacks[payer] += excess
    pot_final = contrib[0] + contrib[1] - excess

    payout = {0: 0, 1: 0}
    if len(winner_seats) == 1:
        payout[winner_seats[0]] = pot_final
    else:
        payout = _split_pot(pot_final, winner_seats, dealer)
    for s in (0, 1):
        stacks[s] += payout[s]

    result = {
        "hand_number": hand_number,
        "winner_seats": winner_seats,
        "pot": pot_final,
        "payouts": [{"seat": s, "amount": payout[s]} for s in (0, 1) if payout[s] > 0],
        "showdown": showdown,
        "action_history": history,
        "stacks": list(stacks),
        "net": [stacks[0] - STARTING_STACK, stacks[1] - STARTING_STACK],
        "board": [str(c) for c in board],
        "dealer_seat": dealer,
        "uncalled": excess,
    }
    for bot in bots:
        bot.on_hand_result(result)
    return result
