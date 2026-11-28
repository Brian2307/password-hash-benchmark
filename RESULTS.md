# Benchmark Results

The experiment compares sequential and OpenMP execution for SHA-256 and PBKDF2-HMAC-SHA256. It tests six workloads with 1, 2, 4, 6, 8, and 12 threads. Each configuration has three repetitions, giving 108 recorded runs.

## Correctness

All 108 runs passed. Every parallel output matched its sequential counterpart, with zero mismatches. The saved data contain all 36 expected configurations, and their summary calculations match the raw measurements.

An initial Python hashlib check also matched the first input for each algorithm. This is an additional interface check for one input. Python may use OpenSSL too, so it is not a separate cryptographic implementation.

## Fastest observed configurations

Each row selects the lowest parallel median for that workload. Speedup uses the sequential median recorded for the same configuration.

| Algorithm | Inputs | PBKDF2 iterations | Threads | Parallel median (s) | Speedup |
|---|---:|---:|---:|---:|---:|
| SHA-256 | 100,000 | — | 4 | 0.042455 | 1.29× |
| SHA-256 | 1,000,000 | — | 2 | 0.470722 | 1.22× |
| PBKDF2 | 250 | 1,000 | 6 | 0.027001 | 3.28× |
| PBKDF2 | 1,000 | 1,000 | 8 | 0.083768 | 4.95× |
| PBKDF2 | 250 | 10,000 | 12 | 0.178457 | 5.04× |
| PBKDF2 | 1,000 | 10,000 | 12 | 0.580667 | 6.17× |

These are the fastest settings observed among the tested thread counts, not proven optimal settings for every run or machine.

## Main findings

**PBKDF2 benefited more from parallel execution.** For 1,000 inputs and 10,000 iterations, 12 threads reduced the median runtime from 3.581537 s to 0.580667 s. This gave 6.17× speedup, 51.40% efficiency, and 1,722.16 hashes/s. More expensive PBKDF2 workloads benefited from higher thread counts in these tests.

**SHA-256 had smaller gains and slowed down at higher thread counts.** For one million inputs, two threads were fastest at 0.470722 s. Twelve threads took 0.759013 s, giving 0.80× speedup. The cause was not identified because thread, scheduling, and library costs were not measured separately.

**Nearby results need careful interpretation.** For one million SHA-256 inputs, the two-thread and four-thread medians were 0.470722 s and 0.480128 s. Their observed ranges overlap, so the measurements do not establish that two threads are always better.

## Measurement limits

- Only three repetitions were collected for each configuration.
- The sequential loop always ran before the parallel loop.
- Parallel timing includes thread startup and synchronization; workers were not warmed separately.
- Thread binding was disabled, and CPU frequency and host activity were not recorded.
- Figure error bars show observed minimum and maximum times, not confidence intervals.
- Tests ran in WSL2 on one machine. GPU performance and weak scaling were not measured.

## Data and figures

`results/raw.csv` contains individual runs. `results/summary.csv` contains medians, speedup, efficiency, and throughput. The four figures in `results/figures/` show runtime, speedup, efficiency, and throughput for all six workloads. Hardware and software details are stored in `results/*_info.txt`.

The main conclusion is that independent inputs do not guarantee good scaling. In this implementation, PBKDF2 used multiple threads more effectively than short-input SHA-256. Profiling and additional repetitions would help explain the remaining performance limits.
