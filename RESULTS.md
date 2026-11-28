# Results discussion for the final report

## Experimental design and correctness

The completed study contains 36 configurations and three repetitions per configuration, for 108 recorded jobs. Each job computes all outputs through both a sequential loop and an OpenMP loop. All 108 validation labels are PASS; the program compares every byte of every derived output. This establishes agreement between the execution modes for the tested data. It does not independently establish cryptographic correctness for every input, since both modes call the same OpenSSL routines. Initial Python hashlib cross-checks matched the first synthetic input for both algorithms.

## Fastest observed configurations

| Algorithm | Passwords | Iterations | Fastest observed threads | Parallel median (s) | Speedup | Efficiency |
|---|---:|---:|---:|---:|---:|---:|
| pbkdf2 | 250 | 1000 | 6 | 0.027001 | 3.284x | 54.74% |
| pbkdf2 | 250 | 10000 | 12 | 0.178457 | 5.039x | 41.99% |
| pbkdf2 | 1,000 | 1000 | 8 | 0.083768 | 4.949x | 61.87% |
| pbkdf2 | 1,000 | 10000 | 12 | 0.580667 | 6.168x | 51.40% |
| sha256 | 100,000 | - | 4 | 0.042455 | 1.291x | 32.27% |
| sha256 | 1,000,000 | - | 2 | 0.470722 | 1.216x | 60.79% |

The table selects the smallest parallel median per workload. Speedup uses that configuration's own sequential median. These are observed choices among six thread counts, not statistically proven optimal settings.

## PBKDF2 scaling

The largest tested PBKDF2 workload (1,000 inputs and 10,000 iterations) improved from a sequential median of 3.581537 s to a parallel median of 0.580667 s at 12 threads. The resulting speedup is 6.167971x, efficiency 51.399755%, and throughput 1,722.157450 hashes/s. Its three parallel runs ranged from 0.570445 to 0.583733 s, with a sample coefficient of variation of approximately 1.2%. This result is substantially more stable than the small SHA-256 differences discussed below.

For 250 inputs and 1,000 iterations, the smallest parallel median occurred at six threads (0.027001 s). Raising the count to 12 threads increased time to 0.044015 s. For 1,000 inputs and 1,000 iterations, eight threads were fastest (0.083768 s), while 12 threads took 0.096479 s. Both 10,000-iteration workloads had their smallest parallel medians at 12 threads. Thus greater per-input work was associated with a larger useful thread count in these measurements. This is an observed trend; the study does not isolate scheduler, frequency, synchronization, or library costs as individual causes.

Increasing the PBKDF2 iteration count from 1,000 to 10,000 for 1,000 inputs at 12 threads increased the parallel median from 0.096479 to 0.580667 s, approximately 6.02x. The corresponding sequential medians increased from 0.369102 to 3.581537 s, approximately 9.70x. Parallel runtime therefore did not increase in exact proportion to the iteration count; fixed overhead and environment-dependent behavior may contribute, but neither was separately profiled.

## SHA-256 scaling

For 100,000 inputs, four threads produced the smallest parallel median, 0.042455 s, compared with a sequential median of 0.054802 s (1.290826x speedup). For 1,000,000 inputs, two threads produced the smallest parallel median, 0.470722 s, compared with a sequential median of 0.572279 s (1.215747x speedup). Twelve threads took 0.759013 s for the larger batch, corresponding to 0.797084x speedup and 6.642365% efficiency.

SHA-256's high-thread slowdown persists at one million inputs, so describing it solely as a tiny-batch startup artifact would overstate the evidence. Potential mechanisms include OpenSSL call overhead, synchronization or shared-library costs, and virtualized scheduling, but the experiment contains no profile that attributes the slowdown to a specific mechanism. Allocation and input generation are excluded from timing, while per-input OpenSSL calls and output writes are included.

For one million SHA-256 inputs, the two-thread times ranged from 0.464722 to 0.480625 s (CV approximately 1.7%), and four-thread times ranged from 0.475559 to 0.573384 s (CV approximately 10.8%). The median difference is only 0.009406 s, with overlapping observed ranges. Two threads should therefore be described as the fastest observed setting, without asserting a conclusive performance distinction from four threads. Min-max ranges from three runs are not confidence intervals.

## Methodological limits

Each configuration's speedup divides its sequential median by its parallel median. The sequential baseline is remeasured for each thread setting and varies across settings. As a result, the configuration with the largest speedup need not always be the configuration with the lowest parallel time. The fastest table intentionally selects by parallel time. One-thread efficiency above 100% reflects differences between sequential and OpenMP timings, not extra parallel resources.

The experiment always runs the sequential loop before the parallel loop within a process. A single hash warmup runs on the main thread; parallel workers are not warmed separately. Team creation, synchronization, and error reduction are included in parallel time. Output pages are not explicitly prefaulted. Only three samples were collected, thread binding was disabled, and no CPU frequency or host activity trace was recorded. WSL exposes 12 logical CPUs; its virtual topology is not used as a verified inventory of the processor's physical cores.

## Conclusions and future work

For this C/OpenMP implementation, PBKDF2 provides a much more favorable parallel workload than short-input SHA-256. The largest tested PBKDF2 batch achieved 6.17x speedup at 12 threads with exact sequential/parallel agreement. SHA-256 showed modest low-thread gains and degraded at higher thread counts. Parallel execution is therefore workload dependent, even when the inputs can be processed independently.

Future work should profile SHA-256 library overhead before selecting an optimization, compare explicit digest fetching and per-thread context reuse, alternate execution order, warm workers explicitly, and collect more repetitions. Affinity experiments, native-Linux comparison, and additional KDFs could test whether the observed limits arise from the implementation or environment. GPU and weak-scaling experiments remain unmeasured extensions.

## Suggested figure placement

Use results/figures/runtime.pdf for execution times and observed min-max ranges; speedup.pdf for scaling against the ideal line; efficiency.pdf for resource utilization; and throughput.pdf for hashes per second. All panels summarize the same three-repetition dataset. Retain the PNG equivalents for Word insertion. The final report should include Introduction, Methods, Results, Conclusions, and numbered References following the supplied course template; its abstract must be at most 150 words.
