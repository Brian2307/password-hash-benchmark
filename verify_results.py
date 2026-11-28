import csv
import itertools
import math
import statistics
from collections import defaultdict
from pathlib import Path

root = Path(__file__).resolve().parent
with (root / "results/raw.csv").open(newline="") as f:
    raw = list(csv.DictReader(f))
with (root / "results/summary.csv").open(newline="") as f:
    summary = list(csv.DictReader(f))
workloads = [("sha256", 100000, 0), ("sha256", 1000000, 0),
             ("pbkdf2", 250, 1000), ("pbkdf2", 1000, 1000),
             ("pbkdf2", 250, 10000), ("pbkdf2", 1000, 10000)]
expected = set((a, n, k, t, r) for (a, n, k), t, r in
               itertools.product(workloads, [1, 2, 4, 6, 8, 12], [1, 2, 3]))
seen = set()
groups = defaultdict(list)
for row in raw:
    a, n, k = row["algorithm"], int(row["passwords"]), int(row["iterations"])
    t, actual, repeat = (int(row[x]) for x in
                         ("requested_threads", "actual_threads", "repeat"))
    identity = (a, n, k, t, repeat)
    assert identity not in seen, "Duplicate run"
    seen.add(identity)
    assert row["validation"] == "PASS" and actual == t
    assert float(row["sequential_seconds"]) > 0
    assert float(row["parallel_seconds"]) > 0
    groups[(a, n, k, t, actual)].append(row)
assert seen == expected, "Missing or unexpected runs"
seen_summary = set()
for row in summary:
    key = (row["algorithm"], *(int(row[x]) for x in
            ("passwords", "iterations", "requested_threads", "actual_threads")))
    assert key not in seen_summary, "Duplicate summary"
    seen_summary.add(key)
    samples = groups[key]
    ts = statistics.median(float(x["sequential_seconds"]) for x in samples)
    tp = statistics.median(float(x["parallel_seconds"]) for x in samples)
    assert int(row["repeats"]) == len(samples) == 3
    for field, expected_value in {
        "median_sequential_seconds": ts,
        "median_parallel_seconds": tp,
        "speedup": ts / tp,
        "efficiency_percent": 100 * ts / tp / key[4],
        "parallel_hashes_per_second": key[1] / tp,
    }.items():
        assert math.isclose(float(row[field]), expected_value, rel_tol=1e-10), field
assert seen_summary == set(groups), "Missing summary configurations"
print("PASS: 108 distinct runs, 36 configurations, all validation labels PASS.")
print("PASS: all median, speedup, efficiency and throughput summaries match raw data.")
