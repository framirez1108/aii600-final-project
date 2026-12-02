# Data

## Source

MagicHands generated these games with Forge 2.0.15. Its retained workspace is
`MagicHands/simulations/elesh-norn-garnet-session-holdout-30x30-v1`. The study
freezes the November 30, 2026 checkpoints. The final execution timestamp comes
from the runner's completed status record.

The full evaluation has **3,600 scheduled Forge games**, 900 per arm across
Intact, Frozen 0.03, Frozen 0.06, and uniform random completion. The design has
30 sessions and 30 fresh seeds per session. Each of the three completion arms
samples one deck per session, and Intact uses the same starting list throughout.
All four arms face revised Garnet on the same seed in the same seat. The
schedule balances the two seats within each session.

The runner retains the original manifest, outcome records, timeouts and retries,
and the simulator report. An irrecoverable clock cutoff yields an unscored
result. Both analyses give each session equal weight. The primary comparison
uses 885 seeds scored by Intact and both frozen policies. A sensitivity check
bounds the difference when unscored seeds are assigned extreme outcomes.

## Uniform extension

`MagicHands/simulations/elesh-norn-garnet-session-holdout-uniform-30x30-v1`
stores the 900 games for the uniform random arm separately from the other
2,700 game records. The comparison with uniform random uses the 878 seeds
scored by all four arms.

## Reproduce the analysis

Download the two holdout files and the earlier pilot report from the
[data release](https://github.com/framirez1108/aii600-final-project/releases/tag/data).
From the repository root on Windows:

```powershell
$courseDataRelease = 'https://github.com/framirez1108/aii600-final-project/releases/download/data'
Invoke-WebRequest "$courseDataRelease/holdout-games.json" -OutFile 'data/holdout-games.json'
Invoke-WebRequest "$courseDataRelease/holdout-games.sha256" -OutFile 'data/holdout-games.sha256'
Invoke-WebRequest "$courseDataRelease/pilot-report.json" -OutFile 'data/pilot-report.json'
python project_analysis.py --snapshot
```

## Original local extraction

From the course repository:

```powershell
python project_analysis.py --source "..\..\MagicHands\simulations\elesh-norn-garnet-session-holdout-30x30-v1"
```

The final build writes `holdout-games.json` and `holdout-games.sha256` here.
The JSON records session, arm, seed, seat, deck and opponent IDs, win or unscored
status, and cutoff count for each game. It records the source checksums and
policy digests. The original record files and fitted weights stay in MagicHands.
The course extract is distributed as release assets. Git excludes the downloaded
data files.

- Source manifest `holdout.json` SHA-256
  `8441c8bc5300f23a5005b893d9e7ae701705d84a7a13b0b3dff1215cd4b0dd82`.
- Uniform extension manifest `holdout.json` SHA-256
  `73df6517713fa90e21bfd286713fc23a78b731c4e7802ac754c48f60cc8cf91f`.
- The source report hash and the SHA-256 of the ordered sequence of individual
  outcome digests are produced after the run is complete.
- Portable extract SHA-256 · `cc2d4231af94142b67fd8f5af592180d83885aa0ba6c3e30d7af6cdfe612f384`.
- The notebook verifies the portable extract against its SHA-256 sidecar.
  Copy both files to reproduce the final analysis elsewhere.

## Earlier pilot

The analysis uses `MagicHands/simulations/elesh-norn-garnet-fixed-heldout-600-v1/report.json`
for the earlier starting-weight reference.
Copy that file here as `pilot-report.json` when using preview on a machine with
only the course project. The pilot used one sampled deck per seed, 100 scheduled
seeds, and 99 with scores for all four arms. The untrained policy won 28 of
those 99 games (28.3%) and Intact won 29 (29.3%).
The pilot report SHA-256 is
`a9d2e6bbb3adf530f85a7f82c09d8e857f8b38e9cef29b71d8365f49e9035d2a`.
