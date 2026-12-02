# MagicHands | AII 600 final project

**Defense** · Wednesday, December 2, 2026

MagicHands uses a genetic algorithm to generate candidate decks, selects the best performers, and trains a card-selection policy against fixed revised Garnet. The Forge evaluation ran 3,600 games, 900 per arm across Intact, Frozen 0.03, Frozen 0.06, and uniform random completion. The results show which checkpoint currently leads and how uncertain that lead is.

## Who

Fidel Ramirez Jr · solo project · [@framirez1108](https://github.com/framirez1108).

AI disclosure: I used ChatGPT/Codex to review the course rubric, develop the analysis and slides, and check calculations and reproducibility.

## Run locally

Use Python 3.13.3 and [Quarto](https://quarto.org/docs/download/). Download the measured results and their checksum as described in the [data notes](data/README.md). The saved notebook outputs and slides can be viewed directly.

```powershell
python -m pip install -r requirements.txt
python project_analysis.py --snapshot
```

The snapshot build verifies the data checksum, reruns the notebook and plots, and renders `presentation.html`. Set `QUARTO_PATH` if Quarto is outside PATH. See the [data notes](data/README.md) for the original Forge run and the pilot.

## Edit the slides

- Edit the Action, Reason, and Value slides, title, headings, and speaker notes in [presentation.qmd](presentation.qmd).
- Edit the Risk wording in `slide_content()` in [project_analysis.py](project_analysis.py). The rebuild fills in the results and writes the Risk slide fragment in `data/`.

From this folder, rebuild the deck from the verified results snapshot, then refresh the browser.

```powershell
python project_analysis.py --snapshot
```

## Defense

- [Proposal](PROPOSAL.md) states the hypothesis and decision.
- [Analysis](analysis.ipynb) connects binary outcomes, paired experiments, the Central Limit Theorem, Student's t, and expected non-wins per 100 games.
- [Presentation](presentation.html) opens in a browser. Use the S key in Reveal.js for speaker notes.
- [Decision log](decisions.md) records the choices and what would change them.
- [Checklist](CHECKLIST.md) tracks assignment completion.
