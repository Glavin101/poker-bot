"""Round-robin tournament: 100 bots, every unordered pair plays 100 hands."""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from arena.engine import play_hand
from arena.styles import ARCHETYPES, VARIANTS_PER_ARCHETYPE, make_bot

HANDS_PER_PAIR = 100
BASE_SEED = 20261220
OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")


def bot_index(archetype: str, variant: int) -> int:
    return ARCHETYPES.index(archetype) * VARIANTS_PER_ARCHETYPE + variant


def bot_id(index: int) -> tuple[str, int]:
    return ARCHETYPES[index // VARIANTS_PER_ARCHETYPE], index % VARIANTS_PER_ARCHETYPE


def _pair_from_id(pair_id: int, n: int) -> tuple[int, int]:
    # Triangular index: pairs ordered (0,1),(0,2)...(0,n-1),(1,2)...
    idx = pair_id
    for i in range(n - 1):
        row = n - 1 - i
        if idx < row:
            return i, i + 1 + idx
        idx -= row
    raise IndexError(pair_id)


def _play_pair(i: int, j: int) -> tuple:
    n = len(ARCHETYPES) * VARIANTS_PER_ARCHETYPE
    seed = BASE_SEED + i * n + j
    a_arch, a_var = bot_id(i)
    b_arch, b_var = bot_id(j)
    bot_a = make_bot(a_arch, a_var, seed + 1)
    bot_b = make_bot(b_arch, b_var, seed + 2)
    rng = random.Random(seed)
    net_a = net_b = wins_a = wins_b = ties = showdowns = 0
    for hand_number in range(1, HANDS_PER_PAIR + 1):
        result = play_hand([bot_a, bot_b], hand_number, rng)
        net_a += result["net"][0]
        net_b += result["net"][1]
        if result["net"][0] > 0:
            wins_a += 1
        elif result["net"][0] < 0:
            wins_b += 1
        else:
            ties += 1
        if result["showdown"]:
            showdowns += 1
    return (i, j, net_a, net_b, wins_a, wins_b, ties, showdowns)


def _worker(pair_id: int) -> tuple:
    n = len(ARCHETYPES) * VARIANTS_PER_ARCHETYPE
    i, j = _pair_from_id(pair_id, n)
    return _play_pair(i, j)


def run_tournament(workers: int = 0) -> dict:
    n = len(ARCHETYPES) * VARIANTS_PER_ARCHETYPE
    total_pairs = n * (n - 1) // 2
    if workers <= 0:
        workers = os.cpu_count() or 1
    workers = min(workers, total_pairs)

    nets = [0] * n
    wins = [0] * n
    ties = [0] * n
    hands = [0] * n
    pair_results = []

    start = time.time()
    if workers == 1:
        iterator = map(_worker, range(total_pairs))
        pool = None
    else:
        pool = mp.Pool(processes=workers)
        iterator = pool.imap_unordered(_worker, range(total_pairs), chunksize=16)

    for i, j, net_a, net_b, wins_a, wins_b, tie_count, showdowns in iterator:
        nets[i] += net_a
        nets[j] += net_b
        wins[i] += wins_a
        wins[j] += wins_b
        ties[i] += tie_count
        ties[j] += tie_count
        hands[i] += HANDS_PER_PAIR
        hands[j] += HANDS_PER_PAIR
        pair_results.append((i, j, net_a))

    if pool is not None:
        pool.close()
        pool.join()
    elapsed = time.time() - start

    bot_stats = []
    for idx in range(n):
        arch, var = bot_id(idx)
        h = hands[idx]
        bot_stats.append({
            "index": idx,
            "name": f"{arch}_{var:02d}",
            "archetype": arch,
            "variant": var,
            "hands": h,
            "net_chips": nets[idx],
            "mean_chips_per_hand": round(nets[idx] / h, 4),
            "win_rate": round(wins[idx] / h, 4),
            "tie_rate": round(ties[idx] / h, 4),
        })

    archetype_stats = []
    for arch in ARCHETYPES:
        members = [b for b in bot_stats if b["archetype"] == arch]
        total_hands = sum(b["hands"] for b in members)
        total_net = sum(b["net_chips"] for b in members)
        total_wins = sum(b["win_rate"] * b["hands"] for b in members)
        total_ties = sum(b["tie_rate"] * b["hands"] for b in members)
        archetype_stats.append({
            "archetype": arch,
            "bots": len(members),
            "hands": total_hands,
            "net_chips": total_net,
            "mean_chips_per_hand": round(total_net / total_hands, 4),
            "win_rate": round(total_wins / total_hands, 4),
            "tie_rate": round(total_ties / total_hands, 4),
            "best_bot": max(members, key=lambda b: b["mean_chips_per_hand"])["name"],
        })

    archetype_stats.sort(key=lambda a: a["mean_chips_per_hand"], reverse=True)
    bot_stats.sort(key=lambda b: b["mean_chips_per_hand"], reverse=True)

    return {
        "meta": {
            "rules": "Chipzen heads-up NLHE protocol, fixed 5/10 blinds, 1000-chip stack reset each hand",
            "hands_per_pair": HANDS_PER_PAIR,
            "bots": n,
            "pairs": total_pairs,
            "total_hands": total_pairs * HANDS_PER_PAIR,
            "seed": BASE_SEED,
            "workers": workers,
            "elapsed_seconds": round(elapsed, 2),
        },
        "archetypes": archetype_stats,
        "bots": bot_stats,
        "pairs": pair_results,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--out", default=OUT_PATH)
    args = parser.parse_args()
    result = run_tournament(args.workers)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print(f"Wrote {args.out}")
    print(f"Total hands: {result['meta']['total_hands']} in {result['meta']['elapsed_seconds']}s")
    print("Top archetypes by mean chips/hand:")
    for a in result["archetypes"]:
        print(f"  {a['archetype']:18s} {a['mean_chips_per_hand']:+.4f} chips/hand  win {a['win_rate']:.4f}")
    print("Top 10 bots:")
    for b in result["bots"][:10]:
        print(f"  {b['name']:20s} {b['mean_chips_per_hand']:+.4f} chips/hand  win {b['win_rate']:.4f}")


if __name__ == "__main__":
    main()
