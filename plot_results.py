import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"
FIGURES.mkdir(exist_ok=True)

groups = defaultdict(list)
raw_times = defaultdict(list)

with (RESULTS / "summary.csv").open(newline="") as file:
    for row in csv.DictReader(file):
        key = (
            row["algorithm"],
            int(row["passwords"]),
            int(row["iterations"]),
        )
        groups[key].append({
            "threads": int(row["actual_threads"]),
            "sequential": float(row["median_sequential_seconds"]),
            "parallel": float(row["median_parallel_seconds"]),
            "speedup": float(row["speedup"]),
            "efficiency": float(row["efficiency_percent"]),
            "throughput": float(row["parallel_hashes_per_second"]),
        })

with (RESULTS / "raw.csv").open(newline="") as file:
    for row in csv.DictReader(file):
        key = (
            row["algorithm"],
            int(row["passwords"]),
            int(row["iterations"]),
            int(row["actual_threads"]),
        )
        raw_times[key].append(float(row["parallel_seconds"]))

plots = [
    ("runtime", "Runtime (seconds)"),
    ("speedup", "Speedup"),
    ("efficiency", "Efficiency (%)"),
    ("throughput", "Throughput (hashes/second)"),
]

plt.rcParams.update({
    "font.size": 10,
    "axes.titlesize": 11,
    "figure.dpi": 150,
})

for metric, ylabel in plots:
    fig, axes = plt.subplots(
        2, 3, figsize=(15, 8), constrained_layout=True
    )

    for ax, (key, rows) in zip(axes.flat, sorted(groups.items())):
        algorithm, passwords, iterations = key
        rows.sort(key=lambda row: row["threads"])
        threads = [row["threads"] for row in rows]

        title = (
            f"{'SHA-256' if algorithm == 'sha256' else 'PBKDF2'}"
            f"\nN = {passwords:,}"
        )
        if algorithm == "pbkdf2":
            title += f", iterations = {iterations:,}"

        if metric == "runtime":
            medians = [row["parallel"] for row in rows]
            lower = []
            upper = []

            for row in rows:
                samples = raw_times[key + (row["threads"],)]
                lower.append(row["parallel"] - min(samples))
                upper.append(max(samples) - row["parallel"])

            ax.errorbar(
                threads, medians, yerr=[lower, upper],
                marker="o", capsize=3,
                label="OpenMP median; min–max",
            )
            ax.plot(
                threads,
                [row["sequential"] for row in rows],
                "--", color="tab:orange",
                label="Sequential median",
            )
        else:
            ax.plot(
                threads, [row[metric] for row in rows],
                "o-", label="Measured",
            )

            if metric == "speedup":
                ax.plot(
                    threads, threads, "--",
                    color="gray", label="Ideal",
                )
            elif metric == "efficiency":
                ax.axhline(
                    100, linestyle="--",
                    color="gray", label="100%",
                )

        ax.set_title(title)
        ax.set_xlabel("OpenMP threads")
        ax.set_ylabel(ylabel)
        ax.set_xticks(threads)
        ax.set_ylim(bottom=0)
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize=8)

    if metric == "runtime":
        caption = "Runtime: three repetitions per configuration"
    else:
        caption = (
            f"{ylabel}: calculated from median runtimes "
            "(three repetitions)"
        )

    fig.suptitle(caption, fontsize=14)

    for extension in ("png", "pdf"):
        destination = FIGURES / f"{metric}.{extension}"
        fig.savefig(destination)
        print(f"Saved: {destination}")

    plt.close(fig)