# Parallel Password-Hash Benchmark

This project compares sequential and OpenMP execution for SHA-256 and PBKDF2-HMAC-SHA256. It measures runtime, speedup, efficiency, and hashes per second using synthetic password strings.

Each run computes the same inputs with both execution modes and compares every output. All 108 recorded runs passed with zero mismatches.

## Files

| File | Purpose |
|---|---|
| `parallel.c` | Configurable sequential and OpenMP benchmark |
| `sequential.c` | Original fixed-size sequential prototype |
| `benchmark.py` | Runs the experiment and saves measurements |
| `verify_results.py` | Checks saved runs and summary calculations |
| `plot_results.py` | Generates the performance figures |
| `results/raw.csv` | Individual measurements |
| `results/summary.csv` | Median results for each configuration |
| `results/figures/` | Figures in PNG and PDF formats |
| `results/*_info.txt` | Recorded hardware and software details |
| `RESULTS.md` | Main findings and limitations |

The formal experiment uses both loops inside `parallel.c`. The separate `sequential.c` prototype is not used to calculate the reported speedups.

## Build and run

Use Ubuntu or Ubuntu under WSL2. Install the tools if needed:

```bash
sudo apt update
sudo apt install build-essential pkg-config libssl-dev python3 python3-venv
python3 -m venv .venv
source .venv/bin/activate
python -m pip install matplotlib
```

Compile the benchmark:

```bash
gcc -O3 -Wall -Wextra -std=c11 -fopenmp parallel.c -o parallel $(pkg-config --cflags --libs openssl)
```

Run a selected workload:

```bash
OMP_NUM_THREADS=12 ./parallel sha256 1000000 10000
OMP_NUM_THREADS=12 ./parallel pbkdf2 1000 10000
```

Arguments are the algorithm, input count, and PBKDF2 iteration count. SHA-256 requires the last argument but ignores its value. Input count is limited to 10,000,000; both numeric arguments must be positive integers supported by the program.

## Reproduce the experiment

Run these commands from the project folder with the virtual environment active:

```bash
python benchmark.py
python verify_results.py
python plot_results.py
```

The benchmark runs six workloads with 1, 2, 4, 6, 8, and 12 threads. Each configuration is repeated three times: 108 runs in total. Workload settings are listed in `benchmark.py`, and job order is shuffled with seed 42.

**Save a copy of existing results before rerunning.** The scripts overwrite the CSV files and named figures. `verify_results.py` checks saved data; it does not run the C program again.

Inputs follow `synthetic_%08d`, starting at zero. PBKDF2 uses the test salt `HPC-test-salt-01` without a terminating null byte and produces 32 output bytes. No external dataset is needed.

## Measurements

- Speedup = median sequential time / median parallel time.
- Efficiency (%) = 100 × speedup / actual threads.
- Throughput = input count / median parallel time.

The sequential median is measured separately for each workload/thread configuration. Input generation and validation are outside timing. Parallel timing includes thread startup and synchronization. The sequential loop always runs first.

Recorded environment: Intel Core i5-1235U, 12 logical CPUs exposed through WSL2, GCC 13.3.0, OpenSSL 3.0.13, and Python 3.12.3. Dynamic teams and thread binding were disabled.

These are synthetic performance tests, not production password-storage recommendations. Only CPU execution was measured.

## Update file checksums

After changing documentation or other tracked project files, regenerate the checksum list from the project folder:

```bash
sha256sum README.md RESULTS.md parallel.c sequential.c benchmark.py \
  plot_results.py verify_results.py results/*.csv results/*_info.txt \
  results/figures/* > checksums.sha256
```

Check the listed files with `sha256sum -c checksums.sha256`.
