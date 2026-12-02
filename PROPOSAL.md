# MagicHands proposal

## Hypothesis

Does reinforcement learning produce Elesh Norn deck completions that win more often than the starting deck against a fixed revised Garnet opponent? The target is the **difference in expected wins per 100 future Forge games** for the November 30 checkpoints under the same sampling, opponent, and seating conditions.

MagicHands uses a genetic algorithm to generate candidate decks, selects the best performers, and trains against the fixed opponent. Elesh Norn and Garnet are the decks' commanders, fixed cards the players can access from the start. The generated Elesh Norn starting list stays fixed as **Intact**. In a copy, 20 cards are removed and combined with 100 other valid cards. The policy learns from game feedback as it chooses 20 of these 120 candidates for the 80-card core.

## Data

MagicHands ran **3,600 held-out games**, with **900 per arm** across four arms. The arms were the Intact baseline, Frozen 0.03, Frozen 0.06, and uniform random completion. Each of the 30 sessions used 30 fresh seeds with both seats balanced. All four arms faced the same revised Garnet opponent on the same seeds and in the same seats. The three completion arms drew one deck each per session, and Intact used the same starting list every time.

Each game record contains the arm, deck, session, seed, seat, and a win, non-win, or unscored result. The primary comparison with Intact uses 885 seeds scored by Intact and both frozen policies. The comparison with random completion uses 878 seeds scored by all four arms. Both analyses give sessions equal weight. The earlier untrained policy provides context from a separate pilot.

Forge 2.0.15 provides simulated game results under a fixed pilot. They measure performance in this matchup and can reflect simulator card or play behavior. The project uses locally retained game records. See the [data notes](data/README.md) for provenance and reproducibility.

## Decision affected by the model

The MagicHands maintainer uses the win-rate estimates to prioritize which checkpoint to try for this matchup. An arm with expected win probability `p` has an expected loss of `100 × (1 − p)` non-wins per 100 games. Lower expected loss favors the checkpoint with the higher expected win rate, with the paired intervals showing uncertainty in that ranking.

The frozen 0.06 checkpoint is the current lead. It gained **7.1 wins per 100** over Intact (simultaneous 95% interval **+2.8 to +11.4**). Its lead over 0.03 was **3.8 wins per 100** (paired 95% interval **−1.2 to +8.9**). Testing later checkpoints at equal training lengths on fresh matched seeds would show whether the gain grows and whether the order changes.
