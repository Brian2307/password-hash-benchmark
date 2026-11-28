# Parallel Password-Hash Benchmarking in a Controlled Environment

C/OpenMP experiment comparing SHA-256 with PBKDF2-HMAC-SHA256 on reproducible synthetic inputs. The measured program contains both a sequential reference loop and a parallel loop using the same hash implementation. Every generated 32-byte output is compared byte-for-byte.

## Recorded environment

- Windows host with Ubuntu under WSL2; kernel 6.6.87.2-microsoft-standard-WSL2.
- Intel Core i5-1235U; 12 logical CPUs exposed to the guest. Guest topology is not a verified physical-core inventory.
- GCC 13.3.0, OpenSSL 3.0.13, Python 3.12.3.
- OpenMP dynamic teams disabled; binding disabled in the experiment driver.
- Full captured environment output is in results/*_info.txt.

## Build and execute (Ubuntu / WSL)

Install dependencies if missing:

```bash
sudo apt update
sudo apt install build-essential pkg-config libssl-dev python3 python3-venv
python3 -m venv .venv
source .venv/bin/activate
python -m pip install matplotlib
gcc -O3 -Wall -Wextra -std=c11 -fopenmp parallel.c -o parallel $(pkg-config --cflags --libs openssl)
OMP_NUM_THREADS=12 ./parallel sha256 1000000 10000
OMP_NUM_THREADS=12 ./parallel pbkdf2 1000 10000
```

Arguments are algorithm (`sha256` or `pbkdf2`), positive password count (maximum 10,000,000), and positive iteration count. SHA-256 ignores the iteration value, but the argument is required. Counts and iterations must fit a C int.

Optional original fixed-size prototype:

```bash
gcc -O3 -Wall -Wextra -std=c11 sequential.c -o sequential $(pkg-config --cflags --libs openssl)
./sequential
```

`sequential.c` is the original 1,000-password prototype. Formal experiment baselines come from the sequential loop inside `parallel.c`, not this separate prototype.

## Reproduce the experiment

Preserve the supplied results before rerunning: benchmark.py overwrites results/raw.csv and results/summary.csv, and plotting overwrites the named figures.

```bash
python benchmark.py
python verify_results.py
python plot_results.py
```

The driver executes 6 workloads x 6 thread counts x 3 repetitions = 108 jobs. Thread counts: 1, 2, 4, 6, 8, 12. SHA-256 counts: 100,000 and 1,000,000. PBKDF2 counts: 250 and 1,000, crossed with 1,000 and 10,000 iterations. Jobs are shuffled with Python random seed 42; the actual job order is retained in raw.csv. No external dataset is required.

Inputs follow `synthetic_%08d`, starting at index zero. PBKDF2 uses the literal bytes `HPC-test-salt-01` (without the C terminator), HMAC-SHA256, and 32 output bytes. These choices define a synthetic performance experiment.

## Measurements

Allocation, input generation, one main-thread hash warmup, validation, printing, and freeing are outside the timed loops. Hashing includes string-length computation, OpenSSL call overhead, and output writes. The parallel timer also includes team startup, synchronization, the single-thread team-size query, and reduction overhead. Output memory is not explicitly prefaulted; worker threads are not separately warmed.

Each process runs the sequential loop before the parallel loop. The benchmark is not an end-to-end application timer and does not claim isolated hashing-kernel cost. Timing uses omp_get_wtime on the main thread. Printed runtime precision is six decimal places; the CSV stores values parsed from those strings.

For each workload/thread configuration:

- Ts = median sequential runtime across three repetitions.
- Tp = median parallel runtime across three repetitions.
- Speedup = Ts / Tp (ratio of medians, not median of individual speedups).
- Efficiency (%) = 100 * speedup / actual OpenMP threads.
- Throughput = password count / Tp.

The sequential median is recomputed for each workload/thread configuration. It is not a single fixed baseline across an entire scaling curve. Runtime figure error bars are observed min-max ranges, not confidence intervals. Efficiency slightly above 100% in one-thread measurements reflects timing differences.

## Correctness and recorded outcomes

All 108 recorded runs report PASS, with zero mismatching outputs. The driver aborts on a nonzero program exit or missing PASS. `verify_results.py` checks the saved factorial design, validation labels, and summary calculations; it does not rerun the C hashes.

An initial check through Python hashlib matched the first synthetic input for both algorithms:

- SHA-256: `72cf66eafafded0752355bd193aa7059604a7cda4ddb1e0dc7fd97e1497d0172`
- PBKDF2 (10,000 iterations): `c99dbe06fa7b33ad9a624b40cb4fccb58bcd79d1f7281bcb11b9d3b2a0ab4f7f`

Python hashlib may use OpenSSL too; this cross-check verifies interface/parameter agreement for one input rather than providing an independent cryptographic implementation or a reference check of the full dataset.

See RESULTS.md for the analysis and all 36 summary configurations in results/summary.csv. Figures are available as PNG and PDF under results/figures.

## Scope and limitations

This is a CPU shared-memory strong-scaling study at fixed batch sizes, with separate workload-size and iteration sweeps. It does not measure GPU occupancy, distributed execution, weak scaling, memory hardness, or credential recovery. PBKDF2 provides a tunable computational workload; this experiment does not assess production password-storage settings. SHA-256 is the fast general-purpose comparison, not a purpose-built password KDF.

There are only three repetitions; no CPU affinity, scheduler trace, frequency log, or profiler capture was collected. The benchmark always executes the sequential loop first. The cause of SHA-256's high-thread slowdown has not been established. Keep results tied to this implementation and environment.

## Files

- parallel.c: configurable sequential/OpenMP experiment and complete output comparison.
- sequential.c: original fixed-size sequential prototype.
- benchmark.py: randomized experiment order, raw CSV, and median summary generation.
- verify_results.py: consistency checks for saved experiment data.
- plot_results.py: four six-panel scientific figures in PNG and PDF.
- results/: original measurements, environment records, and figures.
- RESULTS.md: evidence-based results discussion for the final report.
- checksums.sha256: SHA-256 file inventory for this package.

## References

1. OpenSSL, PKCS5_PBKDF2_HMAC, OpenSSL 3.0 documentation. https://docs.openssl.org/3.0/man3/PKCS5_PBKDF2_HMAC/
2. OpenSSL, EVP_DigestInit and related digest APIs, OpenSSL 3.0 documentation. https://docs.openssl.org/3.0/man3/EVP_DigestInit/
3. OpenMP Architecture Review Board, OpenMP API Specification 5.2. https://www.openmp.org/spec-html/5.2/openmp.html

Repository publication and the final formatted report are separate submission steps. No repository URL is supplied by this package.
