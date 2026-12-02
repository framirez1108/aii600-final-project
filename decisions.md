# Decisions

See the December 1 defense alignment entry for the current interpretation. The earlier switching scenario is retained as a superseded draft.

## 2026-11-30 · Policy and benchmark

- **Decision.** Compare the two frozen November 30 completion policies with intact Elesh Norn against fixed revised Garnet in Forge.
- **Why.** The matched design holds the seed, opponent, and seat fixed and lets us estimate expected performance over new samples of deck completions.
- **Alternative.** The 600-update pilot uses earlier weights and a new sampled deck on each seed. It still supports a provisional defense of those earlier weights.
- **Revisit.** Add a frozen initial-weights arm on the same schedule to measure improvement from the start. Use matched training budgets to isolate a learning-rate effect.

## 2026-11-30 · Session estimand and uncertainty

- **Decision.** Retain jointly scored seeds, give sessions equal weight, and use paired session differences with Student's t intervals. Compute a 1.96 normal interval for comparison. Use the frozen manifest as the held-out allocation.
- **Why.** A policy samples one deck per session. Repeated games refine that deck's measured win rate, and the session differences capture variation across decks and games.
- **Alternative.** Treat each game as independent and pool per-game win rates. That obscures within-deck dependence and makes the target shift if more seeds are missing in some sessions.
- **Revisit.** Report the full-schedule missing-outcome bounds, paired results by seat, and session dispersion. Simulation uses seed `6002026`. The pinned source manifest and checksums are in [the data notes](data/README.md).

<details>
<summary>Superseded planning notes</summary>

## 2026-11-30 · Draft loss and switching rule

- **Decision.** Use non-wins per 100 games and a planning burden of five win equivalents per 100 for switching. Keep intact unless a policy's lower two-sided 95% simultaneous confidence bound exceeds five extra wins. Compare two policy effects with Bonferroni adjustment. If both clear the margin, prefer the larger estimated gain.
- **Why.** A five-win gain corresponds to one extra win every 20 games. The assumed switching burden captures the risk of replacing the intact list based on a single simulated matchup. We recorded the rule during the run after progress counts were visible.
- **Alternative.** Promote the strongest point estimate immediately. This would use a different tolerance for uncertainty and selection within this comparison.
- **Revisit.** Show the rule at margins of zero, five, and ten wins. Reconsider if the owner assigns a different switching burden or the completed estimates favor an update. Value of information uses an illustrative two-state planning model with equal prior probabilities and true gains of zero or ten per 100.

## 2026-12-01 · Draft holdout recommendation

- **Decision.** Keep intact Elesh Norn under the proposed five-win margin. Report the frozen 0.06 checkpoint as the strongest candidate for this matchup.
- **Why.** The 0.06 checkpoint gained 7.1 wins per 100 against intact across 30 sessions and 885 matched seeds. Its simultaneous 95% interval was +2.8 to +11.4. The lower bound clears zero. The five-win gate still calls for keeping intact.
- **Alternative.** With a zero switching margin, the same decision rule would select the 0.06 checkpoint.
- **Revisit.** A more precise estimate can resolve whether the gain exceeds five. A different opponent would address transfer. The uniform extension adds evidence about the value of learned card selection. On 878 four-way matches, 0.06 gained 9.2 wins per 100 versus uniform (individual paired 95% interval +4.7 to +13.8). This exploratory comparison uses random legal completions as its baseline.

</details>

## 2026-12-01 · Defense alignment

- **Decision.** The defense describes the workflow used in MagicHands. Generate candidate decks with a genetic algorithm, select the best performers, and train against fixed revised Garnet. Keep the generated Elesh Norn starting list fixed as Intact for comparison. Use expected non-wins per 100 games to express performance.
- **Why.** The frozen 0.06 checkpoint gained 7.1 wins per 100 over Intact across 30 paired sessions and 885 matched seeds (simultaneous 95% interval +2.8 to +11.4). In the four-arm extension it gained 9.2 over uniform completions (individual paired 95% interval +4.7 to +13.8). The earlier untrained policy won 28 of 99 games versus Intact's 29 on that pilot's matched seeds.
- **Alternative.** The previous switching margin and two-state illustration were draft assumptions. The experiment ranks the tested checkpoints by their observed performance and reports uncertainty. The 0.06 checkpoint leads 0.03 by 3.8 wins per 100 (paired 95% interval −1.2 to +8.9, p = 0.13).
- **Revisit.** Compare later checkpoints after the same number of epochs on fresh matched games. The ranking could change if 0.03 catches up. Use a different opponent to study whether the gains transfer.

## 2026-12-02 · Full evaluation count

The completed evaluation ran 3,600 games, 900 each for Intact, Frozen 0.03, Frozen 0.06, and uniform random completion. Report the full game count and the eligible seed count for each comparison. The primary Intact comparison uses 885 seeds scored across its three arms, and the comparisons with uniform random use 878 seeds scored across all four arms.
