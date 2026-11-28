import csv
import itertools
import os
import random
import re
import statistics
import subprocess
from pathlib import Path

THREADS = [1, 2, 4, 6, 8, 12]
REPEATS = 3

# Algorithm, password count, PBKDF2 iterations.
WORKLOADS = [
    ("sha256", 100_000, 10_000),
    ("sha256", 1_000_000, 10_000),
    ("pbkdf2", 250, 1_000),
    ("pbkdf2", 1_000, 1_000),
    ("pbkdf2", 250, 10_000),
    ("pbkdf2", 1_000, 10_000),
]

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)

FIELDS = [
    "algorithm", "passwords", "iterations",
    "requested_threads", "actual_threads", "repeat",
    "sequential_seconds", "parallel_seconds",
    "speedup", "efficiency_percent",
    "parallel_hashes_per_second", "validation",
]


def extract(output, label):
    match = re.search(
        rf"^{re.escape(label)}:\s+([0-9.eE+-]+)",
        output,
        re.MULTILINE,
    )
    if match is None:
        raise RuntimeError(f"Missing output field: {label}\n{output}")
    return float(match.group(1))


def main():
    jobs = list(itertools.product(
        WORKLOADS, THREADS, range(1, REPEATS + 1)
    ))

    # Reproducible shuffled order reduces dependence on test order.
    random.Random(42).shuffle(jobs)

    rows = []

    with (RESULTS / "raw.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()

        for index, (workload, threads, repeat) in enumerate(jobs, 1):
            algorithm, passwords, iterations = workload

            env = os.environ.copy()
            env["OMP_NUM_THREADS"] = str(threads)
            env["OMP_DYNAMIC"] = "FALSE"
            env["OMP_PROC_BIND"] = "FALSE"

            command = [
                str(ROOT / "parallel"),
                algorithm,
                str(passwords),
                str(iterations),
            ]

            result = subprocess.run(
                command,
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            output = result.stdout

            if "Validation: PASS (0 mismatches)" not in output:
                raise RuntimeError(f"Validation failed:\n{output}")

            sequential = extract(output, "Sequential runtime")
            parallel = extract(output, "Parallel runtime")
            actual_threads = int(extract(output, "Threads"))

            if sequential <= 0 or parallel <= 0:
                raise RuntimeError("Measured runtime must be positive.")

            speedup = sequential / parallel

            row = {
                "algorithm": algorithm,
                "passwords": passwords,
                "iterations": iterations if algorithm == "pbkdf2" else 0,
                "requested_threads": threads,
                "actual_threads": actual_threads,
                "repeat": repeat,
                "sequential_seconds": sequential,
                "parallel_seconds": parallel,
                "speedup": speedup,
                "efficiency_percent": 100 * speedup / actual_threads,
                "parallel_hashes_per_second": passwords / parallel,
                "validation": "PASS",
            }

            writer.writerow(row)
            file.flush()
            rows.append(row)

            print(
                f"[{index}/{len(jobs)}] "
                f"{algorithm} N={passwords} "
                f"iterations={row['iterations']} "
                f"threads={actual_threads} repeat={repeat}: "
                f"{speedup:.2f}x PASS",
                flush=True,
            )

    keys = [
        "algorithm", "passwords", "iterations",
        "requested_threads", "actual_threads",
    ]

    groups = {}
    for row in rows:
        key = tuple(row[name] for name in keys)
        groups.setdefault(key, []).append(row)

    summary_fields = keys + [
        "repeats", "median_sequential_seconds",
        "median_parallel_seconds", "speedup",
        "efficiency_percent", "parallel_hashes_per_second",
    ]

    with (RESULTS / "summary.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=summary_fields)
        writer.writeheader()

        for key, samples in sorted(groups.items()):
            sequential = statistics.median(
                row["sequential_seconds"] for row in samples
            )
            parallel = statistics.median(
                row["parallel_seconds"] for row in samples
            )

            summary = dict(zip(keys, key))
            speedup = sequential / parallel

            summary.update({
                "repeats": len(samples),
                "median_sequential_seconds": sequential,
                "median_parallel_seconds": parallel,
                "speedup": speedup,
                "efficiency_percent":
                    100 * speedup / summary["actual_threads"],
                "parallel_hashes_per_second":
                    summary["passwords"] / parallel,
            })

            writer.writerow(summary)

    print("\nFinished. Results saved in:")
    print(RESULTS / "raw.csv")
    print(RESULTS / "summary.csv")


if __name__ == "__main__":
    main()