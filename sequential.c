#define _POSIX_C_SOURCE 200809L

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <openssl/evp.h>

#define NUM_PASSWORDS 1000
#define PASSWORD_SIZE 32
#define HASH_SIZE 32
#define ITERATIONS 10000

static double now_seconds(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec / 1e9;
}

int main(void)
{
    char (*passwords)[PASSWORD_SIZE] =
        malloc(NUM_PASSWORDS * sizeof(*passwords));

    unsigned char (*hashes)[HASH_SIZE] =
        malloc(NUM_PASSWORDS * sizeof(*hashes));

    /* Fixed synthetic salt makes these experiments reproducible. */
    const unsigned char salt[] = "HPC-test-salt-01";

    if (passwords == NULL || hashes == NULL) {
        fprintf(stderr, "Memory allocation failed.\n");
        free(passwords);
        free(hashes);
        return EXIT_FAILURE;
    }

    /* Generate identical inputs every time, outside the timed region. */
    for (int i = 0; i < NUM_PASSWORDS; i++) {
        snprintf(passwords[i], PASSWORD_SIZE, "synthetic_%08d", i);
    }

    const EVP_MD *digest = EVP_sha256();

    /* Warm up both library operations before measuring. */
    unsigned char warmup[HASH_SIZE];
    unsigned int length;

    if (EVP_Digest(passwords[0], strlen(passwords[0]),
                   warmup, &length, digest, NULL) != 1 ||
        PKCS5_PBKDF2_HMAC(passwords[0], (int)strlen(passwords[0]),
                         salt, (int)sizeof(salt) - 1,
                         ITERATIONS, digest, HASH_SIZE, warmup) != 1) {
        fprintf(stderr, "OpenSSL initialization failed.\n");
        free(passwords);
        free(hashes);
        return EXIT_FAILURE;
    }

    for (int method = 0; method < 2; method++) {
        double start = now_seconds();
        int success = 1;

        for (int i = 0; i < NUM_PASSWORDS; i++) {
            int result;

            if (method == 0) {
                result = EVP_Digest(
                    passwords[i], strlen(passwords[i]),
                    hashes[i], &length, digest, NULL);
            } else {
                result = PKCS5_PBKDF2_HMAC(
                    passwords[i], (int)strlen(passwords[i]),
                    salt, (int)sizeof(salt) - 1,
                    ITERATIONS, digest, HASH_SIZE, hashes[i]);
            }

            if (result != 1) {
                success = 0;
                break;
            }
        }

        double elapsed = now_seconds() - start;

        if (!success) {
            fprintf(stderr, "Hash computation failed.\n");
            free(passwords);
            free(hashes);
            return EXIT_FAILURE;
        }

        printf("\nAlgorithm: %s\n",
               method == 0 ? "SHA-256" : "PBKDF2-HMAC-SHA256");
        printf("Passwords: %d\n", NUM_PASSWORDS);

        if (method == 1) {
            printf("Iterations: %d\n", ITERATIONS);
        }

        printf("Runtime: %.6f seconds\n", elapsed);
        printf("Throughput: %.2f hashes/second\n",
               NUM_PASSWORDS / elapsed);

        printf("First hash: ");
        for (int j = 0; j < HASH_SIZE; j++) {
            printf("%02x", (unsigned int)hashes[0][j]);
        }
        printf("\n");
    }

    free(passwords);
    free(hashes);
    return EXIT_SUCCESS;
}