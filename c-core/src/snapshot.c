#include "hwdiscover.h"

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint64_t fnv1a_update(uint64_t hash, const void *data, size_t len) {
    const unsigned char *bytes = (const unsigned char *)data;
    for (size_t i = 0; i < len; i++) {
        hash ^= (uint64_t)bytes[i];
        hash *= 1099511628211ULL;
    }
    return hash;
}

void hw_snapshot_fingerprint(hw_snapshot *snapshot) {
    if (snapshot == NULL) {
        return;
    }

    uint64_t hash = 1469598103934665603ULL;
    hash = fnv1a_update(hash, snapshot->architecture, strlen(snapshot->architecture));
    hash = fnv1a_update(hash, snapshot->model, strlen(snapshot->model));
    hash = fnv1a_update(hash, &snapshot->logical_cores, sizeof(snapshot->logical_cores));
    hash = fnv1a_update(hash, &snapshot->mem_total_kb, sizeof(snapshot->mem_total_kb));

    snprintf(snapshot->fingerprint, sizeof(snapshot->fingerprint), "%016llx", (unsigned long long)hash);
}

static int hw_buffer_append(hw_buffer *buffer, const char *text) {
    size_t text_len = strlen(text);
    if (buffer->length + text_len + 1 > buffer->capacity) {
        return -1;
    }

    memcpy(buffer->data + buffer->length, text, text_len);
    buffer->length += text_len;
    buffer->data[buffer->length] = '\0';
    return 0;
}

int hw_snapshot_to_json(const hw_snapshot *snapshot, hw_buffer *buffer) {
    if (snapshot == NULL || buffer == NULL) {
        return -1;
    }

    buffer->capacity = HWDISCOVER_JSON_CAPACITY;
    buffer->length = 0;
    buffer->data = (char *)calloc(buffer->capacity, sizeof(char));
    if (buffer->data == NULL) {
        return -1;
    }

    char temp[2048];
    int n = snprintf(
        temp,
        sizeof(temp),
        "{\n"
        "  \"fingerprint\": \"%s\",\n"
        "  \"collected_at\": \"%s\",\n"
        "  \"system\": {\n"
        "    \"hostname\": \"%s\",\n"
        "    \"kernel\": \"%s\",\n"
        "    \"architecture\": \"%s\"\n"
        "  },\n"
        "  \"inventory\": {\n"
        "    \"cpu\": {\n"
        "      \"model\": \"%s\",\n"
        "      \"logical_cores\": %d\n"
        "    },\n"
        "    \"memory\": {\n"
        "      \"total_kb\": %ld,\n"
        "      \"available_kb\": %ld\n"
        "    }\n"
        "  }\n"
        "}\n",
        snapshot->fingerprint,
        snapshot->collected_at,
        snapshot->hostname,
        snapshot->kernel,
        snapshot->architecture,
        snapshot->model,
        snapshot->logical_cores,
        snapshot->mem_total_kb,
        snapshot->mem_available_kb
    );

    if (n <= 0 || (size_t)n >= sizeof(temp) || hw_buffer_append(buffer, temp) != 0) {
        hw_buffer_free(buffer);
        return -1;
    }

    return 0;
}

void hw_buffer_free(hw_buffer *buffer) {
    if (buffer == NULL) {
        return;
    }
    free(buffer->data);
    buffer->data = NULL;
    buffer->length = 0;
    buffer->capacity = 0;
}
