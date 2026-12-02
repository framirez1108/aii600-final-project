# MagicHands proposal

## Hypothesis

Does reinforcement learning produce Elesh Norn deck completions that win more often than the starting deck against revised Garnet? The target is the **difference in expected wins per 100 future Forge games** for the November 30 checkpoints under the same sampling, opponent, and seating conditions.

MagicHands uses a genetic algorithm to generate candidate decks, selects the best performers, and trains a card-selection policy against the same opponent. Elesh Norn and Garnet are the decks' commanders, fixed cards the players can access from the start. We keep the starting Elesh Norn deck unchanged as the **Intact** baseline. We remove 20 cards from a copy and combine them with 100 other legal cards. The policy uses game feedback to learn which 20 of these 120 cards to add to the 80-card core.

## Data

MagicHands scheduled **3,600 held-out games**, with **900 per arm** across four arms. The arms were the Intact baseline, Frozen 0.03, Frozen 0.06, and uniform random completion. Each of the 30 sessions used 30 fresh seeds with both seats balanced. All four arms faced revised Garnet on the same seeds and in the same seats. Each completion arm used one sampled deck per session. Intact used the original deck throughout.

Each game record contains the arm, deck, session, seed, seat, and a win, non-win, or unscored result. The primary comparison with Intact uses 885 seeds scored by Intact and both frozen policies. The comparison with random completion uses 878 seeds scored by all four arms. Both analyses give sessions equal weight. The earlier untrained policy provides context from a separate pilot.

Forge 2.0.15 simulated the games. The results reflect how Forge handles cards and plays this matchup. See the [data notes](data/README.md) for game records and reproduction steps.

## Decision affected by the model

The MagicHands maintainer uses the results to decide which checkpoint to test next in this matchup. For a win probability of `p`, the expected loss is `100 × (1 − p)` non-wins per 100 games. The checkpoint with the highest estimated win rate has the lowest estimated loss. The paired interval shows how uncertain the difference between checkpoints is.

Frozen 0.06 had the highest estimated win rate. It gained **7.1 wins per 100** over Intact (simultaneous 95% interval **+2.8 to +11.4**). It averaged **3.8 more wins per 100** than Frozen 0.03 (paired 95% interval **−1.2 to +8.9**). Testing later checkpoints at the same epoch on fresh matched seeds would help us see whether the gain grows or 0.03 catches up.
