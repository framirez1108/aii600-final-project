"""Build the MagicHands defense from retained, matched Forge outcomes."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import isclose, sqrt
import os
from pathlib import Path
import shutil
from statistics import mean, stdev
import subprocess
import tempfile

from scipy.stats import norm, t


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
SIMULATIONS = ROOT.parent.parent / "MagicHands" / "simulations"
RUN = SIMULATIONS / "elesh-norn-garnet-session-holdout-30x30-v1"
UNIFORM_RUN = "elesh-norn-garnet-session-holdout-uniform-30x30-v1"
PILOT = SIMULATIONS / "elesh-norn-garnet-fixed-heldout-600-v1" / "report.json"
SNAPSHOT = DATA / "holdout-games.json"
CHECKSUM = DATA / "holdout-games.sha256"
MANIFEST_SHA256 = "8441c8bc5300f23a5005b893d9e7ae701705d84a7a13b0b3dff1215cd4b0dd82"
UNIFORM_SHA256 = "73df6517713fa90e21bfd286713fc23a78b731c4e7802ac754c48f60cc8cf91f"
PILOT_SHA256 = "a9d2e6bbb3adf530f85a7f82c09d8e857f8b38e9cef29b71d8365f49e9035d2a"
ARMS = ("intact", "0.03", "0.06")
LABELS = {"intact": "Intact deck", "0.03": "Frozen 0.03", "0.06": "Frozen 0.06"}
SESSIONS = GAMES = 30
SEED = 6002026


def read_json(path):
    return json.loads(path.read_bytes())


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def pilot_results():
    source = PILOT if PILOT.is_file() else DATA / "pilot-report.json"
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != PILOT_SHA256:
        raise ValueError("The earlier pilot report checksum has changed.")
    return json.loads(raw)


def write_pilot_baseline():
    from matplotlib.figure import Figure

    pilot = pilot_results()
    total = pilot["complete_matched_seeds"]
    counts = [pilot["standings"][arm]["wins_matched"] for arm in ("initial", "intact")]
    rates = [100 * wins / total for wins in counts]

    fig = Figure(figsize=(9.2, 2.15), layout="constrained")
    ax = fig.subplots()
    bars = ax.barh(["Untrained policy", "Intact"], rates, height=0.52, color=["#206590", "#64747b"])
    ax.invert_yaxis()
    ax.bar_label(bars, labels=[f"{wins}/{total}  ({rate:.1f}%)" for wins, rate in zip(counts, rates, strict=True)],
                 padding=7, fontsize=12, fontweight="semibold")
    ax.set(xlim=(0, 43), xlabel="Win rate (%)")
    ax.set_xticks([0, 10, 20, 30, 40])
    ax.set_title(f"Earlier pilot · {total} matched games per arm", loc="left", fontsize=15, pad=9)
    ax.tick_params(axis="both", labelsize=11, length=0)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="x", alpha=0.22)
    ax.set_axisbelow(True)
    fig.savefig(ROOT / "fig" / "initial-baseline.png", dpi=165)


def read_completed_run(source, expected_manifest):
    status = read_json(source / "status.json")
    if status["status"] != "complete":
        raise ValueError(
            f"Holdout is {status['status']}: {status['completed_games']}/{status['scheduled_games']} "
            "games recorded. Use --preview for the pilot defense."
        )

    manifest_bytes = (source / "holdout.json").read_bytes()
    manifest_digest = sha256(manifest_bytes).hexdigest()
    if manifest_digest != expected_manifest:
        raise ValueError(f"The schedule in {source.name} differs from the pinned manifest.")
    manifest = json.loads(manifest_bytes)
    report_bytes = (source / "report.json").read_bytes()
    report = json.loads(report_bytes)
    if any(item["holdout_id"] != manifest["id"] for item in (status, report)):
        raise ValueError("Run status, report, and schedule refer to different experiments.")

    outcomes_digest = sha256()
    rows = []
    for number, game in enumerate(manifest["games"], start=1):
        outcome_bytes = (source / "outcomes" / f"{number:04}.json").read_bytes()
        outcomes_digest.update(sha256(outcome_bytes).digest())
        outcome = json.loads(outcome_bytes)
        if (outcome["holdout_id"], outcome["game_number"], outcome["game"]) != (
            manifest["id"], number, game
        ):
            raise ValueError(f"Outcome {number} differs from the frozen schedule.")
        schedule = game["schedule"]
        seat = schedule["seat"]
        rows.append({
            "session": game["session"], "arm": game["arm"], "seed": schedule["seed"],
            "seat": seat, "deck": schedule["deck_ids"][seat],
            "opponent": schedule["deck_ids"][1 - seat], "win": outcome["win"],
            "cutoffs": len(outcome["clock_cutoff_attempts"]),
        })

    evidence = {
        "holdout_id": manifest["id"], "manifest_sha256": manifest_digest,
        "outcome_hash_chain": outcomes_digest.hexdigest(),
        "report_sha256": sha256(report_bytes).hexdigest(),
        "checkpoints": manifest["checkpoint_update"],
        "completed_at": status["updated_at"], "forge_version": "2.0.15", "games": rows,
    }
    return evidence, manifest, report


def check_report(result, report, reference):
    if report["complete_matched_seeds"] != result["matched"]:
        raise ValueError("Matched seed count differs from the simulator report.")
    for arm in result["rates"]:
        expected = report["standings"][arm]
        if expected["scored_games"] != result["scored"][arm] or not isclose(
            expected["mean"], result["rates"][arm]["mean"], abs_tol=1e-12
        ):
            raise ValueError(f"Rebuilt results for {arm} differ from the simulator report.")
    for arm, effect in result["effects"].items():
        expected = report["paired_comparisons"][f"{arm}_minus_{reference}"]
        if not all(isclose(a, b, abs_tol=1e-12) for a, b in zip(
            effect["interval"], expected["approximate_95_percent_interval"], strict=True
        )):
            raise ValueError(f"Rebuilt interval for {arm} differs from the simulator report.")


def collect_games(source):
    """Verify the primary holdout and a completed uniform extension when present."""
    payload, manifest, report = read_completed_run(source, MANIFEST_SHA256)
    payload["policy_hashes"] = {a: manifest["frozen_policies"][a]["policy_sha256"] for a in ARMS[1:]}
    check_report(summarize(payload), report, "intact")

    uniform_source = source.with_name(UNIFORM_RUN)
    uniform_status = uniform_source / "status.json"
    if uniform_status.is_file() and read_json(uniform_status)["status"] == "complete":
        uniform, uniform_manifest, uniform_report = read_completed_run(uniform_source, UNIFORM_SHA256)
        if any(item["parent_holdout_id"] != payload["holdout_id"] for item in (uniform_manifest, uniform_report)):
            raise ValueError("The uniform control must extend this primary holdout.")
        check_report(summarize(payload, uniform["games"]), uniform_report, "uniform")
        payload["uniform"] = uniform
    return payload


def load_snapshot():
    raw = SNAPSHOT.read_bytes()
    if sha256(raw).hexdigest() != CHECKSUM.read_text(encoding="ascii").split()[0]:
        raise ValueError("The outcome snapshot checksum has changed.")
    return json.loads(raw)


def estimate(values):
    center = mean(values)
    spread = stdev(values)
    df = len(values) - 1
    error = spread / sqrt(len(values))
    half_width = t.ppf(0.975, df) * error
    return {
        "mean": center, "sd": spread, "se": error,
        "interval": (center - half_width, center + half_width),
        "normal": (center - 1.96 * error, center + 1.96 * error),
    }


def summarize(payload, uniform_games=()):
    """Use equally weighted sessions, with all arms scored on the same seeds."""
    rows = [*payload["games"], *uniform_games]
    arm_names = (*ARMS, "uniform") if uniform_games else ARMS
    baseline = "uniform" if uniform_games else "intact"
    expected_arms = set(arm_names)
    blocks = defaultdict(dict)
    seed_positions = {}
    decks = {}
    scored = Counter()
    unscored = Counter()
    cutoffs = Counter()
    if len({row["opponent"] for row in rows}) != 1:
        raise ValueError("Expected one fixed opponent.")
    for row in rows:
        session, seed, seat, arm, win = (row[k] for k in ("session", "seed", "seat", "arm", "win"))
        if arm not in expected_arms or seat not in (0, 1) or win not in (0, 1, None):
            raise ValueError("Invalid arm, seat, or score.")
        if seed_positions.setdefault(seed, (session, seat)) != (session, seat):
            raise ValueError("A seed belongs to more than one session or seat.")
        arms = blocks[session].setdefault(seed, {})
        if arm in arms or decks.setdefault((session, arm), row["deck"]) != row["deck"]:
            raise ValueError("Duplicate outcome or more than one deck per arm in a session.")
        arms[arm] = win
        scored[arm] += win is not None
        unscored[arm] += win is None
        cutoffs[arm] += row["cutoffs"]

    if set(blocks) != set(range(1, SESSIONS + 1)):
        raise ValueError(f"Expected {SESSIONS} scheduled sessions.")

    sessions = []
    observations = []
    for session, seeds in sorted(blocks.items()):
        seats = Counter(seed_positions[seed][1] for seed in seeds)
        if seats != {0: GAMES // 2, 1: GAMES // 2} or any(set(arms) != expected_arms for arms in seeds.values()):
            raise ValueError("Every session needs the full seat-balanced schedule for every arm.")
        matched = {seed: arms for seed, arms in seeds.items() if None not in arms.values()}
        if not matched:
            raise ValueError(f"Session {session} has no jointly scored seeds.")
        wins = {arm: sum(scores[arm] for scores in matched.values()) for arm in arm_names}
        sessions.append({
            "session": session, "n": len(matched), "wins": wins,
            "rates": {arm: wins[arm] / len(matched) for arm in arm_names},
        })
        observations.extend(
            (session, seed_positions[seed][1], arm, win)
            for seed, scores in matched.items() for arm, win in scores.items()
        )

    rates = {arm: estimate([s["rates"][arm] for s in sessions]) for arm in arm_names}
    effects = {}
    family_critical = t.ppf(1 - 0.05 / (2 * (len(ARMS) - 1)), SESSIONS - 1)
    for arm in ARMS[1:]:
        values = [s["rates"][arm] - s["rates"][baseline] for s in sessions]
        effect = estimate(values)
        effect["values"] = values
        bound = family_critical * effect["se"]
        effect["family_interval"] = (effect["mean"] - bound, effect["mean"] + bound)
        effects[arm] = effect
    return {
        "sessions": sessions, "observations": observations, "rates": rates, "effects": effects,
        "scored": scored, "unscored": unscored, "cutoffs": cutoffs,
        "matched": sum(s["n"] for s in sessions),
    }


def calibration(observations):
    """Predict each session's games with arm/seat frequencies from other sessions."""
    by_group = defaultdict(list)
    for session, seat, arm, win in observations:
        by_group[arm, seat].append((session, win))

    predictions = []
    for (arm, seat), games in sorted(by_group.items()):
        counts = Counter(session for session, _ in games)
        wins = Counter()
        for session, win in games:
            wins[session] += win
        count, total = len(games), sum(wins.values())
        for session, win in games:
            # Jeffreys smoothing also keeps the forecast defined at extreme training rates.
            forecast = (total - wins[session] + 0.5) / (count - counts[session] + 1)
            predictions.append((session, seat, arm, forecast, win))
    return predictions


def per100(value):
    return f"{100 * value:.1f}"


def signed(value):
    return f"{100 * value:+.1f}".replace("-", "−")


def write_checkpoint_comparison(result):
    from matplotlib.figure import Figure
    from numpy import linspace

    rates = result["rates"]
    means = {arm: 100 * rates[arm]["mean"] for arm in ARMS[1:]}
    errors = {arm: 100 * rates[arm]["se"] for arm in ARMS[1:]}
    x = linspace(min(means[arm] - 4 * errors[arm] for arm in means),
                 max(means[arm] + 4 * errors[arm] for arm in means), 450)
    reference = means["0.03"]
    z = (reference - means["0.06"]) / errors["0.06"]
    density_at_reference = norm.pdf(reference, means["0.06"], errors["0.06"])
    left_tail = linspace(x[0], reference, 150)

    fig = Figure(figsize=(8.7, 2.25), layout="constrained")
    ax = fig.subplots()
    for arm, color in zip(ARMS[1:], ("#69518f", "#206590"), strict=True):
        ax.plot(x, norm.pdf(x, means[arm], errors[arm]), color=color, linewidth=2.4, label=arm)
    ax.fill_between(left_tail, norm.pdf(left_tail, means["0.06"], errors["0.06"]), color="#206590", alpha=0.42)
    ax.axvline(reference, color="#69518f", linestyle=":", linewidth=1.5)
    ax.scatter([reference], [density_at_reference], color="#206590", s=35, zorder=3)
    ax.annotate(
        f"{norm.cdf(z):.2%} left tail", xy=(reference - 0.13, density_at_reference / 2),
        xytext=(0.10, 0.36), textcoords="axes fraction", color="#206590", fontsize=12,
        arrowprops={"arrowstyle": "->", "color": "#206590"},
    )
    ax.set_title(f"0.03 mean on the 0.06 curve · z = {z:.2f}".replace("-", "−"), loc="left", fontsize=14)
    ax.set(xlabel="Mean win rate across 30 sessions (%)", ylabel="Density", yticks=[])
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper right", ncols=2)
    fig.savefig(ROOT / "fig" / "checkpoint-mean-curves.png", dpi=165)


def write_four_arm_value(result):
    from matplotlib.figure import Figure
    from matplotlib.ticker import MaxNLocator, PercentFormatter
    from numpy import linspace

    arms = (
        ("intact", "Intact", "#3b6b65"),
        ("0.03", "Frozen 0.03", "#19589d"),
        ("0.06", "Frozen 0.06", "#a34318"),
        ("uniform", "Uniform random", "#6956a0"),
    )
    baseline = result["rates"]["intact"]
    sessions = result["sessions"]
    offsets = linspace(-0.17, 0.17, len(sessions))
    fig = Figure(figsize=(5.8, 3.65))
    ax = fig.subplots()
    fig.subplots_adjust(left=0.235, right=0.735, bottom=0.185, top=0.76)
    fig.text(0.025, 0.96, "Four-arm holdout", fontsize=15, weight="bold", va="top")
    fig.text(0.025, 0.875, f"{len(sessions)} sessions · {result['matched']} matched seeds",
             fontsize=10, color="#475c6b", va="top")
    ax.axvline(baseline["mean"], color=arms[0][2], linestyle="--", linewidth=1.3)
    for row, (arm, _, color) in enumerate(arms):
        rates = [session["rates"][arm] for session in sessions]
        center = result["rates"][arm]["mean"]
        ax.scatter(rates, row + offsets, s=14, color=color, alpha=0.42, linewidths=0)
        ax.scatter(center, row, s=64, marker="D", color=color, edgecolor="white",
                   linewidth=1.0, zorder=3)
        z = (center - baseline["mean"]) / baseline["se"] if baseline["se"] else None
        z_label = "—" if z is None else f"{z:+.2f}".replace("+0.00", "0.00").replace("-", "−")
        ax.text(1.13, row, f"{center:.2%}", transform=ax.get_yaxis_transform(),
                ha="center", va="center", fontsize=11)
        ax.text(1.365, row, z_label, transform=ax.get_yaxis_transform(),
                ha="center", va="center", fontsize=11, weight="bold", color=color)
    for x, label in ((1.13, "Mean"), (1.365, "z vs Intact")):
        ax.text(x, 1.02, label, transform=ax.transAxes, ha="center", va="bottom",
                fontsize=10, color="#475c6b")
    ax.set(yticks=range(len(arms)), yticklabels=[label for _, label, _ in arms],
           ylim=(len(arms) - 0.5, -0.5), xlabel="Session win rate")
    ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.tick_params(axis="both", labelsize=10, length=0, pad=5)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="x", color="#e1e8ec")
    ax.set_axisbelow(True)
    fig.text(0.025, 0.025, "Dots show sessions. Diamonds show means.", fontsize=9,
             color="#475c6b")
    fig.savefig(ROOT / "fig" / "value-four-arm.png", dpi=185)


def slide_content(result=None):
    if result is None:
        return {
            "risk": "**Risk of picking a learning rate too early.**\n\n"
                    "The paired comparison for the latest checkpoints is pending.",
        }

    sessions = result["sessions"]
    paired = estimate([s["rates"]["0.06"] - s["rates"]["0.03"] for s in sessions])
    p_value = 2 * t.sf(abs(paired["mean"] / paired["se"]), len(sessions) - 1)
    lower, upper = paired["interval"]
    rows = ["| Frozen policy | Mean win rate | Session SD (percentage points) |", "|:--|--:|--:|"]
    for arm in ARMS[1:]:
        rate = result["rates"][arm]
        rows.append(f"| {arm} | {100 * rate['mean']:.2f}% | {100 * rate['sd']:.2f} |")
    risk = (
        "**Risk of picking 0.06 too early**\n\n"
        + "\n".join(rows)
        + '\n\n![](fig/checkpoint-mean-curves.png){width=740 .nostretch fig-alt="Normal approximations of the two mean win rates. The shaded left tail of the 0.06 curve ends at the 0.03 mean."}\n\n'
        f"The paired gap (0.06 minus 0.03) was **{signed(paired['mean'])} wins per 100** "
        f"(95% interval {signed(lower)} to {signed(upper)}, p = {p_value:.2f}). "
        "0.03 could catch up with more training."
    )
    return {
        "risk": risk,
    }


def quarto_command():
    command = os.environ.get("QUARTO_PATH") or shutil.which("quarto")
    if command:
        return command
    temp = Path(tempfile.gettempdir())
    local = Path(os.environ.get("LOCALAPPDATA", temp))
    for portable in (
        local / "Programs" / "AII600" / "Quarto-1.11.9" / "bin" / "quarto.cmd",
        temp / "aii600-quarto-1.11.9" / "bin" / "quarto.cmd",
    ):
        if portable.is_file():
            return str(portable)
    raise FileNotFoundError("Quarto is required to render the deck. Set QUARTO_PATH if needed.")


def mark_final_checks(digest):
    checklist = ROOT / "CHECKLIST.md"
    marker = " Pending the completed holdout."
    lines = checklist.read_text(encoding="utf-8").splitlines()
    checklist.write_text("\n".join(
        line.removesuffix(marker).replace("- [ ]", "- [x]", 1) if line.endswith(marker) else line
        for line in lines
    ) + "\n", encoding="utf-8")
    notes = DATA / "README.md"
    lines = notes.read_text(encoding="utf-8").splitlines()
    notes.write_text("\n".join(
        f"- Portable extract SHA-256 · `{digest}`."
        if line.startswith("- Portable extract SHA-256") else line for line in lines
    ) + "\n", encoding="utf-8")


def main():
    from nbclient import NotebookClient
    import nbformat

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="Use the earlier pilot for a provisional defense.")
    parser.add_argument("--source", type=Path, default=RUN, help="Path to the completed MagicHands run.")
    parser.add_argument("--snapshot", action="store_true", help="Reuse the checksum-verified local data snapshot.")
    options = parser.parse_args()
    if options.preview and options.snapshot:
        parser.error("--preview and --snapshot are mutually exclusive")
    digest = None
    if options.preview:
        result = None
    else:
        try:
            payload = load_snapshot() if options.snapshot else collect_games(options.source)
        except (ValueError, OSError) as exc:
            parser.exit(1, f"{exc}\n")
        result = summarize(payload)
        if not options.snapshot:
            write_json(SNAPSHOT, payload)
            digest = sha256(SNAPSHOT.read_bytes()).hexdigest()
            CHECKSUM.write_text(f"{digest}  {SNAPSHOT.name}\n", encoding="ascii")
        else:
            digest = CHECKSUM.read_text(encoding="ascii").split()[0]

    quarto = quarto_command()
    if PILOT.is_file() or (DATA / "pilot-report.json").is_file():
        write_pilot_baseline()
    if result is not None:
        write_checkpoint_comparison(result)
        if "uniform" in payload:
            write_four_arm_value(summarize(payload, payload["uniform"]["games"]))
    for name, content in slide_content(result).items():
        (DATA / f"_defense-{name}.qmd").write_text(content + "\n", encoding="utf-8")
    os.environ["AII600_PREVIEW"] = "1" if options.preview else "0"
    path = ROOT / "analysis.ipynb"
    notebook = nbformat.read(path, as_version=4)
    NotebookClient(notebook, kernel_name="python3", timeout=120, resources={
        "metadata": {"path": str(ROOT)},
    }).execute()
    nbformat.write(notebook, path)
    subprocess.run([quarto, "render", "presentation.qmd"], cwd=ROOT, check=True)
    if digest is not None:
        mark_final_checks(digest)
    print(f"Rendered {'pilot preview' if options.preview else 'completed holdout'} in {ROOT}")


if __name__ == "__main__":
    main()
