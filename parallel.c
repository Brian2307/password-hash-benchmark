#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
#include <openssl/evp.h>
#include <errno.h>
#include <limits.h>

#define PASSWORD_SIZE 32
#define HASH_SIZE 32

static int num_passwords = 1000;
static int iterations = 10000;

static const unsigned char salt[] = "HPC-test-salt-01";

static int parse_positive_int(const char *text, int *value)
{
    char *end;
    errno = 0;
    long parsed = strtol(text, &end, 10);

    if (errno != 0 || end == text || *end != '\0' ||
        parsed < 1 || parsed > INT_MAX) {
        return 0;
    }

    *value = (int)parsed;
    return 1;
}

/* Each call writes to its own output buffer. */
static int hash_password(const char *password,
                         unsigned char *output,
                         int method,
                         const EVP_MD *digest)
{
    if (method == 0) {
        unsigned int length = 0;

        return EVP_Digest(
            password, strlen(password),
            output, &length, digest, NULL
        ) == 1 && length == HASH_SIZE;
    }

    return PKCS5_PBKDF2_HMAC(
        password, (int)strlen(password),
        salt, (int)sizeof(salt) - 1,
        iterations, digest, HASH_SIZE, output
    ) == 1;
}

int main(int argc, char *argv[])
{
    if (argc != 4 ||
        (strcmp(argv[1], "sha256") != 0 &&
         strcmp(argv[1], "pbkdf2") != 0) ||
        !parse_positive_int(argv[2], &num_passwords) ||
        !parse_positive_int(argv[3], &iterations)) {
        fprintf(stderr,
                "Usage: %s sha256|pbkdf2 passwords iterations\n",
                argv[0]);
        return EXIT_FAILURE;
    }

    if (num_passwords > 10000000) {
        fprintf(stderr, "Maximum password count: 10000000\n");
        return EXIT_FAILURE;
    }

    int method = strcmp(argv[1], "sha256") == 0 ? 0 : 1;

    char (*passwords)[PASSWORD_SIZE] =
        malloc((size_t)num_passwords * sizeof(*passwords));

    unsigned char (*sequential)[HASH_SIZE] =
        malloc((size_t)num_passwords * sizeof(*sequential));

    unsigned char (*parallel)[HASH_SIZE] =
        malloc((size_t)num_passwords * sizeof(*parallel));

    if (!passwords || !sequential || !parallel) {
        fprintf(stderr, "Memory allocation failed.\n");
        free(passwords);
        free(sequential);
        free(parallel);
        return EXIT_FAILURE;
    }

    for (int i = 0; i < num_passwords; i++) {
        snprintf(passwords[i], PASSWORD_SIZE,
                 "synthetic_%08d", i);
    }

    omp_set_dynamic(0);

    const EVP_MD *digest = EVP_sha256();
    unsigned char warmup[HASH_SIZE];

    if (!hash_password(passwords[0], warmup, method, digest)) {
        fprintf(stderr, "Warmup failed.\n");
        free(passwords);
        free(sequential);
        free(parallel);
        return EXIT_FAILURE;
    }

    /* Sequential baseline. */
    int sequential_errors = 0;
    double start = omp_get_wtime();

    for (int i = 0; i < num_passwords; i++) {
        sequential_errors += !hash_password(
            passwords[i], sequential[i], method, digest);
    }

    double sequential_time = omp_get_wtime() - start;

    /* OpenMP implementation. */
    int parallel_errors = 0;
    int actual_threads = 1;
    start = omp_get_wtime();

    #pragma omp parallel reduction(+:parallel_errors)
    {
        #pragma omp single
        actual_threads = omp_get_num_threads();

        #pragma omp for schedule(static)
        for (int i = 0; i < num_passwords; i++) {
            parallel_errors += !hash_password(
                passwords[i], parallel[i], method, digest);
        }
    }

    double parallel_time = omp_get_wtime() - start;

    if (sequential_errors || parallel_errors) {
        fprintf(stderr,
                "Hash failures: sequential=%d, parallel=%d\n",
                sequential_errors, parallel_errors);
        free(passwords);
        free(sequential);
        free(parallel);
        return EXIT_FAILURE;
    }

    /* Validate every output outside the timed regions. */
    int mismatches = 0;

    for (int i = 0; i < num_passwords; i++) {
        if (memcmp(sequential[i], parallel[i], HASH_SIZE) != 0) {
            mismatches++;
        }
    }

    double speedup = sequential_time / parallel_time;
    double efficiency = speedup / actual_threads;

    printf("\nAlgorithm: %s\n",
           method == 0 ? "SHA-256" : "PBKDF2-HMAC-SHA256");
    printf("Passwords: %d\n", num_passwords);
    printf("Threads: %d\n", actual_threads);

    if (method == 1) {
        printf("Iterations: %d\n", iterations);
    }

    printf("Sequential runtime: %.6f seconds\n", sequential_time);
    printf("Parallel runtime: %.6f seconds\n", parallel_time);
    printf("Sequential throughput: %.2f hashes/second\n",
           num_passwords / sequential_time);
    printf("Parallel throughput: %.2f hashes/second\n",
           num_passwords / parallel_time);
    printf("Speedup: %.3fx\n", speedup);
    printf("Efficiency: %.2f%%\n", efficiency * 100.0);
    printf("Validation: %s (%d mismatches)\n",
           mismatches == 0 ? "PASS" : "FAIL", mismatches);

    free(passwords);
    free(sequential);
    free(parallel);

    return mismatches == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}